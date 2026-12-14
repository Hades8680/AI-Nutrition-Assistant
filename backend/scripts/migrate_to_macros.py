"""One-time migration of user data from AI-Nutrition-Assistant to Macros-Calculator.

What it does, in order:
  1. Backs up both database files (skipped with --dry-run, which writes nothing).
  2. Matches each legacy AI user to a Macros account by email.
  3. For matched users, UNIONS their allergies / food restrictions / dietary
     preferences / disliked foods into the Macros `settings` row. Existing
     Macros entries are never overwritten or removed.
  4. Fills `user_recipe_history.macros_user_id` for the matched users' history.
  5. With --drop-legacy, drops the old users / user_profiles / nutrition_profiles
     tables (which also removes the stored plaintext `macros_password` column)
     once nothing is left unmapped.

Users that exist only in AI-Nutrition-Assistant have no Macros account and are
NOT created here: doing so would mean reusing the plaintext password stored in
the old table. They are listed in the report; they sign up in Macros again and
re-run this script to pick their data up.

Safe to run repeatedly (the union is idempotent; history is only filled where
still empty).

Prerequisite: Macros-Calculator is on migration 0015 (`alembic upgrade head`)
and ideally stopped, so SQLite is not locked.

Usage:
  python scripts/migrate_to_macros.py --ai-db nutrition_assistant.db \\
      --macros-db ../../Macros-Calculator-main/macros.db --dry-run
"""
import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

LIST_FIELDS = ("allergies", "food_restrictions", "dietary_preferences", "disliked_foods")
MAX_ITEMS = 30        # mirrors Macros schemas.MAX_DIET_ITEMS
MAX_ITEM_CHARS = 60   # mirrors Macros schemas.MAX_DIET_ITEM_CHARS
LEGACY_TABLES = ("user_profiles", "nutrition_profiles", "users")  # drop order


def _loads_list(value: Any) -> List[str]:
    if isinstance(value, list):
        data = value
    else:
        try:
            data = json.loads(value or "[]")
        except (TypeError, ValueError):
            return []
    return [x for x in data if isinstance(x, str)] if isinstance(data, list) else []


def _clean(item: str) -> str:
    return " ".join(item.split())


def _has_control_chars(text: str) -> bool:
    """Same rule as Macros' DietItem pattern: no control characters (tab is
    allowed there), no C1 controls, no Unicode line separators."""
    return any(
        (ord(c) < 32 and c != "	") or 0x7F <= ord(c) <= 0x9F or c in "  "
        for c in text
    )


def _union(existing: List[str], incoming: List[str]) -> tuple[List[str], int]:
    """Existing first, then new items; case-insensitive; capped. Returns the
    merged list and how many incoming items were dropped (too long, over the
    cap, or containing control characters)."""
    merged = [_clean(x) for x in existing if _clean(x)]
    seen = {x.casefold() for x in merged}
    skipped = 0
    for raw in incoming:
        item = _clean(raw)
        if not item or item.casefold() in seen:
            continue
        # Judge the raw text: _clean would turn a newline into a space and hide it.
        if _has_control_chars(raw) or len(item) > MAX_ITEM_CHARS or len(merged) >= MAX_ITEMS:
            skipped += 1
            continue
        merged.append(item)
        seen.add(item.casefold())
    return merged, skipped


def _tables(conn: sqlite3.Connection) -> set[str]:
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def run(
    ai_db: Path,
    macros_db: Path,
    dry_run: bool = True,
    drop_legacy: bool = False,
    discard_unmapped: bool = False,
    backup: bool = True,
) -> Dict[str, Any]:
    for path in (ai_db, macros_db):
        if not path.exists():
            raise SystemExit(f"Database not found: {path}")

    ai = sqlite3.connect(ai_db, timeout=10)
    macros = sqlite3.connect(macros_db, timeout=10)
    try:
        missing = [f"{f}_json" for f in LIST_FIELDS if f"{f}_json" not in _columns(macros, "settings")]
        if missing:
            raise SystemExit(
                "Macros-Calculator is not on migration 0015 (missing columns: "
                f"{', '.join(missing)}). Run `alembic upgrade head` there first."
            )

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backups: List[str] = []
        if backup and not dry_run:
            for path in (ai_db, macros_db):
                target = path.with_name(f"{path.name}.bak-{stamp}")
                shutil.copy2(path, target)
                backups.append(str(target))

        report: Dict[str, Any] = {
            "dry_run": dry_run, "backups": backups,
            "legacy_users": 0, "matched": 0, "unmatched_emails": [],
            "settings_updated": 0, "items_skipped": 0,
            "history_mapped": 0, "history_unmapped": 0,
            "dropped_tables": [],
        }
        ai_tables = _tables(ai)

        macros_ids = {
            row[1].strip().lower(): row[0]
            for row in macros.execute("SELECT id, email FROM users")
        }

        legacy_to_macros: Dict[str, int] = {}
        if "users" in ai_tables:
            profile_cols = _columns(ai, "user_profiles") if "user_profiles" in ai_tables else set()
            wanted = [f for f in LIST_FIELDS if f in profile_cols]
            profiles: Dict[str, Dict[str, List[str]]] = {}
            if wanted:
                for row in ai.execute(f"SELECT user_id, {', '.join(wanted)} FROM user_profiles"):
                    profiles[row[0]] = {f: _loads_list(v) for f, v in zip(wanted, row[1:])}

            legacy_users = ai.execute("SELECT id, email FROM users").fetchall()
            report["legacy_users"] = len(legacy_users)
            for legacy_id, email in legacy_users:
                macros_id = macros_ids.get((email or "").strip().lower())
                if macros_id is None:
                    report["unmatched_emails"].append(email)
                    continue
                report["matched"] += 1
                legacy_to_macros[legacy_id] = macros_id

                incoming = profiles.get(legacy_id, {})
                row = macros.execute(
                    f"SELECT {', '.join(f + '_json' for f in LIST_FIELDS)} FROM settings WHERE user_id = ?",
                    (macros_id,),
                ).fetchone()
                if row is None:
                    # Macros creates settings lazily; skip rather than invent a
                    # row with guessed calorie goals.
                    continue
                updates: Dict[str, str] = {}
                for field, current_text in zip(LIST_FIELDS, row):
                    current = _loads_list(current_text)
                    merged, skipped = _union(current, incoming.get(field, []))
                    report["items_skipped"] += skipped
                    if merged != current:
                        updates[field + "_json"] = json.dumps(merged, ensure_ascii=False)
                if updates:
                    sets = ", ".join(f"{col} = ?" for col in updates)
                    macros.execute(
                        f"UPDATE settings SET {sets} WHERE user_id = ?",
                        (*updates.values(), macros_id),
                    )
                    report["settings_updated"] += 1

        if "user_recipe_history" in ai_tables and "legacy_user_id" in _columns(ai, "user_recipe_history"):
            for legacy_id, macros_id in legacy_to_macros.items():
                cur = ai.execute(
                    "UPDATE user_recipe_history SET macros_user_id = ? "
                    "WHERE legacy_user_id = ? AND macros_user_id IS NULL",
                    (macros_id, legacy_id),
                )
                report["history_mapped"] += cur.rowcount
            report["history_unmapped"] = ai.execute(
                "SELECT COUNT(*) FROM user_recipe_history WHERE macros_user_id IS NULL"
            ).fetchone()[0]

        if drop_legacy:
            if dry_run:
                report["dropped_tables"] = [t for t in LEGACY_TABLES if t in ai_tables]
            elif report["history_unmapped"] and not discard_unmapped:
                ai.rollback()
                macros.rollback()
                raise SystemExit(
                    f"{report['history_unmapped']} history rows are not mapped to a Macros account. "
                    "Create those accounts and re-run, or pass --discard-unmapped to drop them."
                )
            else:
                for table in LEGACY_TABLES:
                    if table in ai_tables:
                        ai.execute(f"DROP TABLE {table}")
                        report["dropped_tables"].append(table)
                if discard_unmapped and "user_recipe_history" in ai_tables:
                    ai.execute("DELETE FROM user_recipe_history WHERE macros_user_id IS NULL")

        if dry_run:
            ai.rollback()
            macros.rollback()
        else:
            macros.commit()
            ai.commit()
        return report
    finally:
        ai.close()
        macros.close()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ai-db", type=Path, required=True)
    parser.add_argument("--macros-db", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true", help="report only; write nothing")
    parser.add_argument("--drop-legacy", action="store_true")
    parser.add_argument("--discard-unmapped", action="store_true",
                        help="with --drop-legacy: also delete history rows that match no Macros account")
    parser.add_argument("--report-file", type=Path, help="write the full report (includes emails) here")
    args = parser.parse_args(argv)

    report = run(args.ai_db, args.macros_db, args.dry_run, args.drop_legacy, args.discard_unmapped)
    if args.report_file:
        args.report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    shown = {k: v for k, v in report.items() if k != "unmatched_emails"}
    shown["unmatched_users"] = len(report["unmatched_emails"])
    print(json.dumps(shown, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
