"""scripts/migrate_to_macros.py: one-time move of dietary data to Macros."""
import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
import migrate_to_macros as mig  # noqa: E402

LISTS = ("allergies", "food_restrictions", "dietary_preferences", "health_conditions", "disliked_foods")


@pytest.fixture
def dbs(tmp_path):
    ai = tmp_path / "ai.db"
    macros = tmp_path / "macros.db"

    c = sqlite3.connect(ai)
    c.executescript("""
        CREATE TABLE users (id VARCHAR(36) PRIMARY KEY, email VARCHAR(255), macros_password VARCHAR(255));
        CREATE TABLE user_profiles (user_id VARCHAR(36), allergies JSON, food_restrictions JSON,
                                    dietary_preferences JSON, disliked_foods JSON);
        CREATE TABLE nutrition_profiles (user_id VARCHAR(36));
        CREATE TABLE user_recipe_history (id VARCHAR(36) PRIMARY KEY, macros_user_id INTEGER,
                                          legacy_user_id VARCHAR(36));
        INSERT INTO users VALUES ('u-1', 'Match@Example.com', 'plain-secret');
        INSERT INTO users VALUES ('u-2', 'ai-only@example.com', 'plain-secret');
        INSERT INTO user_profiles VALUES ('u-1', '["Tôm", "đậu phộng"]', '["không cay"]', '["keto"]', '["hành"]');
        INSERT INTO user_profiles VALUES ('u-2', '["sữa"]', '[]', '[]', '[]');
        INSERT INTO user_recipe_history VALUES ('h-1', NULL, 'u-1');
        INSERT INTO user_recipe_history VALUES ('h-2', NULL, 'u-1');
        INSERT INTO user_recipe_history VALUES ('h-3', NULL, 'u-2');
    """)
    c.commit()
    c.close()

    m = sqlite3.connect(macros)
    m.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(255));
        CREATE TABLE settings (user_id INTEGER PRIMARY KEY,
            allergies_json TEXT NOT NULL DEFAULT '[]', food_restrictions_json TEXT NOT NULL DEFAULT '[]',
            dietary_preferences_json TEXT NOT NULL DEFAULT '[]', health_conditions_json TEXT NOT NULL DEFAULT '[]',
            disliked_foods_json TEXT NOT NULL DEFAULT '[]');
        INSERT INTO users VALUES (5, 'match@example.com');
        INSERT INTO settings (user_id, allergies_json, health_conditions_json)
            VALUES (5, '["tôm"]', '["gout"]');
    """)
    m.commit()
    m.close()
    return ai, macros


def _macros_row(path):
    c = sqlite3.connect(path)
    row = c.execute("SELECT " + ", ".join(f + "_json" for f in LISTS) + " FROM settings WHERE user_id = 5").fetchone()
    c.close()
    return {f: json.loads(v) for f, v in zip(LISTS, row)}


def test_dry_run_reports_and_writes_nothing(dbs):
    ai, macros = dbs
    report = mig.run(ai, macros, dry_run=True)
    assert report["matched"] == 1
    assert report["unmatched_emails"] == ["ai-only@example.com"]
    assert report["settings_updated"] == 1
    assert report["history_mapped"] == 2
    assert _macros_row(macros)["allergies"] == ["tôm"]
    c = sqlite3.connect(ai)
    assert c.execute("SELECT COUNT(*) FROM user_recipe_history WHERE macros_user_id IS NOT NULL").fetchone()[0] == 0
    c.close()


def test_lists_are_unioned_and_never_overwritten(dbs):
    ai, macros = dbs
    mig.run(ai, macros, dry_run=False, backup=False)
    row = _macros_row(macros)
    # "tôm" was already there; "Tôm" from the legacy profile is the same item.
    assert row["allergies"] == ["tôm", "đậu phộng"]
    assert row["food_restrictions"] == ["không cay"]
    assert row["dietary_preferences"] == ["keto"]
    assert row["disliked_foods"] == ["hành"]
    # Macros-only data is untouched.
    assert row["health_conditions"] == ["gout"]


def test_history_is_mapped_for_matched_users_only(dbs):
    ai, macros = dbs
    mig.run(ai, macros, dry_run=False, backup=False)
    c = sqlite3.connect(ai)
    rows = dict(c.execute("SELECT id, macros_user_id FROM user_recipe_history"))
    c.close()
    assert rows == {"h-1": 5, "h-2": 5, "h-3": None}


def test_running_twice_changes_nothing_more(dbs):
    ai, macros = dbs
    mig.run(ai, macros, dry_run=False, backup=False)
    first = _macros_row(macros)
    report = mig.run(ai, macros, dry_run=False, backup=False)
    assert _macros_row(macros) == first
    assert report["settings_updated"] == 0
    assert report["history_mapped"] == 0


def test_the_unmatched_user_is_not_given_an_account(dbs):
    ai, macros = dbs
    mig.run(ai, macros, dry_run=False, backup=False)
    c = sqlite3.connect(macros)
    assert c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    c.close()


def test_a_real_run_backs_both_files_up(dbs):
    ai, macros = dbs
    report = mig.run(ai, macros, dry_run=False)
    assert len(report["backups"]) == 2
    assert all(os.path.exists(p) for p in report["backups"])


def test_drop_legacy_refuses_while_history_is_unmapped(dbs):
    ai, macros = dbs
    with pytest.raises(SystemExit):
        mig.run(ai, macros, dry_run=False, backup=False, drop_legacy=True)
    c = sqlite3.connect(ai)
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    c.close()
    # Refusing must leave the legacy tables in place.
    assert {"users", "user_profiles", "nutrition_profiles"} <= tables


def test_drop_legacy_removes_the_old_tables_when_nothing_is_unmapped(dbs):
    ai, macros = dbs
    report = mig.run(ai, macros, dry_run=False, backup=False, drop_legacy=True, discard_unmapped=True)
    assert set(report["dropped_tables"]) == {"users", "user_profiles", "nutrition_profiles"}
    c = sqlite3.connect(ai)
    tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    remaining = c.execute("SELECT id FROM user_recipe_history ORDER BY id").fetchall()
    c.close()
    assert not tables & {"users", "user_profiles", "nutrition_profiles"}
    assert remaining == [("h-1",), ("h-2",)]


def test_it_refuses_a_macros_database_without_migration_0015(tmp_path, dbs):
    ai, _ = dbs
    old = tmp_path / "old_macros.db"
    c = sqlite3.connect(old)
    c.executescript("CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT); "
                    "CREATE TABLE settings (user_id INTEGER PRIMARY KEY);")
    c.commit()
    c.close()
    with pytest.raises(SystemExit, match="0015"):
        mig.run(ai, old, dry_run=True)


def test_overlong_and_excess_items_are_skipped_not_truncated():
    merged, skipped = mig._union([], ["x" * 61, "ok", "line\nbreak"])
    assert merged == ["ok"]
    assert skipped == 2
    merged, skipped = mig._union([f"i{n}" for n in range(30)], ["extra"])
    assert len(merged) == 30 and skipped == 1
