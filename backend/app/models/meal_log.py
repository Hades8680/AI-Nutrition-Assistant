import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, Float, Index, Integer, String

from app.core.database import Base


class UserMealLog(Base):
    """A recipe the person accepted and ate: one row per "Ghi vào bữa ăn" sent to Macros.

    Analysing (scanning) a page only creates a UserRecipeHistory row. That says
    "I looked at this", not "I ate this". This table is the second half: what was
    actually sent to Macros-Calculator as a meal, so the person can follow what
    they ate apart from everything they scanned.

    Each row is a snapshot of what was sent (name, servings, nutrition), not a
    reference: deleting the analysis later must not erase the fact that the meal
    was eaten. `history_id` / `recipe_id` are plain strings, not foreign keys,
    for the same reason; they may point at rows that no longer exist.
    """

    __tablename__ = "user_meal_logs"
    __table_args__ = (Index("ix_meal_log_user_date", "macros_user_id", "meal_date"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    macros_user_id = Column(Integer, nullable=False, index=True)
    history_id = Column(String(36), nullable=True, index=True)
    recipe_id = Column(String(36), nullable=True)
    recipe_key = Column(String(1100), nullable=False)
    recipe_name = Column(String(255), nullable=False)
    source_url = Column(String(1024), nullable=True)

    meal_date = Column(Date, nullable=False)
    meal_type = Column(String(20), nullable=False, default="lunch")
    servings = Column(Float, nullable=False, default=1.0)
    # Exactly what Macros received for this meal.
    calories = Column(Float, nullable=False, default=0.0)
    protein = Column(Float, nullable=False, default=0.0)
    carbs = Column(Float, nullable=False, default=0.0)
    fat = Column(Float, nullable=False, default=0.0)
    # The id of the meal Macros created, so deleting one side can find the other.
    macros_meal_id = Column(Integer, nullable=True, index=True)

    logged_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
