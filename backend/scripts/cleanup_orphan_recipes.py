"""One-off sweep: delete recipes that no history row points at.

Before ownership existed, deleting a user's history left their recipes (and the
ingredient lines of what they ate) behind with no owner. The API now cleans up
after itself; this removes what accumulated earlier.

What counts as an orphan: a recipe with NO row in user_recipe_history. Recipes
whose history rows still exist are kept, including rows whose owner could not be
matched to a Macros account (macros_user_id is NULL) - those are a separate
decision, see KE_HOACH_MIGRATION_USER_VA_CANH_BAO_DI_UNG.md.

SAFE BY DEFAULT: without --apply nothing is written. With --apply the database
file is copied to <name>.bak-<timestamp> first.

Usage:
  python scripts/cleanup_orphan_recipes.py --db nutrition_assistant.db            # report only
  python scripts/cleanup_orphan_recipes.py --db nutrition_assistant.db --apply    # delete
Stop the backend first: SQLite is locked while it writes.
"""
import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

_CHUNK = 500


def _chunks(items: List[str]):
    for i in range(0, len(items), _CHUNK):
        yield items[i:i + _CHUNK]


def run(db_path: Path, apply: bool = False, backup: bool = True) -> Dict[str, Any]:
    if not db_path.exists():
        raise SystemExit(f"Database not found: {db_path}")

    conn = sqlite3.connect(db_path, timeout=10)
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = {"recipes", "recipe_ingredients", "user_recipe_history"} - tables
        if missing:
            raise SystemExit(f"Not an AI-Nutrition database (missing tables: {', '.join(sorted(missing))})")

        orphan_ids = [r[0] for r in conn.execute(
            "SELECT id FROM recipes WHERE id NOT IN (SELECT recipe_id FROM user_recipe_history)"
        )]
        ingredient_lines = 0
        for chunk in _chunks(orphan_ids):
            marks = ",".join("?" * len(chunk))
            ingredient_lines += conn.execute(
                f"SELECT COUNT(*) FROM recipe_ingredients WHERE recipe_id IN ({marks})", chunk
            ).fetchone()[0]

        report: Dict[str, Any] = {
            "applied": apply,
            "recipes_total": conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0],
            "orphan_recipes": len(orphan_ids),
            "orphan_ingredient_lines": ingredient_lines,
            # Informational: kept, because their history rows still exist.
            "history_without_owner_kept": (
                conn.execute("SELECT COUNT(*) FROM user_recipe_history WHERE macros_user_id IS NULL").fetchone()[0]
                if "macros_user_id" in {r[1] for r in conn.execute("PRAGMA table_info(user_recipe_history)")}
                else None
            ),
            "backup": None,
        }

        if apply and orphan_ids:
            if backup:
                target = db_path.with_name(f"{db_path.name}.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
                shutil.copy2(db_path, target)
                report["backup"] = str(target)
            for chunk in _chunks(orphan_ids):
                marks = ",".join("?" * len(chunk))
                conn.execute(f"DELETE FROM recipe_ingredients WHERE recipe_id IN ({marks})", chunk)
                conn.execute(f"DELETE FROM recipes WHERE id IN ({marks})", chunk)
            conn.commit()
        return report
    finally:
        conn.close()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="actually delete (default: report only)")
    args = parser.parse_args(argv)
    print(json.dumps(run(args.db, apply=args.apply), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
