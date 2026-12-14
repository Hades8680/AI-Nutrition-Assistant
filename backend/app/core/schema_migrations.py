"""Startup schema fix-ups for databases created before user data moved to
Macros-Calculator.

`Base.metadata.create_all` creates missing tables but never alters existing
ones, so a `nutrition_assistant.db` from the old design needs its
`user_recipe_history` table converted by hand.
"""
import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine

from app.core.database import Base

logger = logging.getLogger(__name__)

HISTORY_TABLE = "user_recipe_history"
_OLD_TABLE = "user_recipe_history_old"

_COPY_COLUMNS = (
    "id, recipe_id, analyzed_at, servings_analyzed, compatibility_score, "
    "compatibility_tier, personalized_metrics, ai_explanation"
)


def migrate_history_to_macros_user_id(engine: Engine) -> bool:
    """Convert user_recipe_history from `user_id` (UUID, FK to a local users
    table) to `macros_user_id` (integer) + `legacy_user_id`.

    Existing rows keep their old UUID in `legacy_user_id` and get a NULL
    `macros_user_id`; scripts/migrate_to_macros.py fills it in by matching the
    legacy user's email to a Macros account. Until then those rows are simply
    not shown to anyone.

    Returns True if a conversion ran. SQLite only: it cannot drop a NOT NULL
    foreign-key column in place, so the table is rebuilt in one transaction. On
    other databases the call logs a warning and does nothing, since a fresh
    PostgreSQL database already gets the new schema from create_all.
    """
    inspector = inspect(engine)
    if HISTORY_TABLE not in inspector.get_table_names():
        return False
    columns = {col["name"] for col in inspector.get_columns(HISTORY_TABLE)}
    if "macros_user_id" in columns or "user_id" not in columns:
        return False

    if engine.dialect.name != "sqlite":
        logger.warning(
            "%s still has the legacy user_id column and this is not SQLite; "
            "convert it manually (add macros_user_id, legacy_user_id).",
            HISTORY_TABLE,
        )
        return False

    import app.models  # noqa: F401  registers the tables on Base.metadata, whoever calls us

    table = Base.metadata.tables[HISTORY_TABLE]
    with engine.begin() as conn:
        conn.execute(text(f"ALTER TABLE {HISTORY_TABLE} RENAME TO {_OLD_TABLE}"))
        # The old table's indexes follow the rename; drop them so the new
        # table can reuse their names.
        for row in conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name=:t AND sql IS NOT NULL"),
            {"t": _OLD_TABLE},
        ).fetchall():
            conn.execute(text(f'DROP INDEX IF EXISTS "{row[0]}"'))
        table.create(conn)
        conn.execute(text(
            f"INSERT INTO {HISTORY_TABLE} (macros_user_id, legacy_user_id, {_COPY_COLUMNS}) "
            f"SELECT NULL, user_id, {_COPY_COLUMNS} FROM {_OLD_TABLE}"
        ))
        conn.execute(text(f"DROP TABLE {_OLD_TABLE}"))
    logger.info("Converted %s to macros_user_id.", HISTORY_TABLE)
    return True


def ensure_indexes(engine: Engine) -> None:
    """Create indexes that `create_all` will not add to a table that already exists."""
    inspector = inspect(engine)
    if HISTORY_TABLE not in inspector.get_table_names():
        return
    columns = {col["name"] for col in inspector.get_columns(HISTORY_TABLE)}
    if not {"macros_user_id", "analyzed_at"} <= columns:
        return  # legacy layout; migrate_history_to_macros_user_id handles it first
    with engine.begin() as conn:
        conn.execute(text(
            f"CREATE INDEX IF NOT EXISTS ix_history_user_analyzed ON {HISTORY_TABLE} (macros_user_id, analyzed_at)"
        ))
