import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, Float, Index, Integer, String

from app.core.database import Base


class UserMealPlanEntry(Base):
    """One planned meal in the person's weekly plan: a recipe they analysed, on a
    day, at a meal, for a number of servings.

    A plan is intent, not a record: nothing is sent to Macros until the person
    logs it ("Ghi vào bữa ăn"), which creates a UserMealLog as usual. Whether a
    planned meal was eaten is worked out from those logs (same recipe, same day),
    so the two never disagree.

    Nutrition per serving is a snapshot taken when the entry is added, so the plan
    keeps its numbers if the analysis is deleted later. `recipe_id` /
    `history_id` are plain strings for the same reason as in UserMealLog.
    """

    __tablename__ = "user_meal_plan_entries"
    __table_args__ = (Index("ix_meal_plan_user_date", "macros_user_id", "plan_date"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    macros_user_id = Column(Integer, nullable=False, index=True)
    plan_date = Column(Date, nullable=False)
    meal_type = Column(String(20), nullable=False, default="lunch")

    recipe_key = Column(String(1100), nullable=False)
    recipe_id = Column(String(36), nullable=True)
    history_id = Column(String(36), nullable=True)
    recipe_name = Column(String(255), nullable=False)
    source_url = Column(String(1024), nullable=True)

    servings = Column(Float, nullable=False, default=1.0)
    # One serving of the recipe (recipe totals / recipe servings), as log-meal counts it.
    calories = Column(Float, nullable=False, default=0.0)
    protein = Column(Float, nullable=False, default=0.0)
    carbs = Column(Float, nullable=False, default=0.0)
    fat = Column(Float, nullable=False, default=0.0)
    score = Column(Float, nullable=True)

    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
