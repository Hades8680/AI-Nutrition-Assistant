from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, JSON, String, Text, UniqueConstraint

from app.core.database import Base


class UserRecipeNote(Base):
    """One person's own marks on a recipe: favourite, tags and a free-text note.

    Keyed by `recipe_key` (see app/services/recipe_groups.py), not by a Recipe id:
    every analysis creates a new Recipe row, so a note on an id would vanish the
    next time the same page is analysed, and on every export/import round trip.
    The key is derived from the recipe's source URL (or its name), so it is the
    same each time.

    A note only exists while it says something: clearing all three fields deletes
    the row, and deleting the last analysis of a recipe deletes its note.
    """

    __tablename__ = "user_recipe_notes"
    __table_args__ = (UniqueConstraint("macros_user_id", "recipe_key", name="uq_recipe_note_user_key"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    macros_user_id = Column(Integer, nullable=False, index=True)
    recipe_key = Column(String(1100), nullable=False)
    favorite = Column(Boolean, nullable=False, default=False)
    tags = Column(JSON, nullable=False, default=list)  # list of strings, deduplicated
    note = Column(Text, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
