import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    age = Column(Integer, nullable=False, default=25)
    sex = Column(String(10), nullable=False, default="male")  # male, female
    height_cm = Column(Float, nullable=False, default=170.0)
    weight_kg = Column(Float, nullable=False, default=65.0)
    activity_level = Column(String(30), nullable=False, default="moderately_active")  # sedentary, lightly_active, moderately_active, very_active, extra_active
    goal = Column(String(30), nullable=False, default="maintenance")  # slow_weight_loss, moderate_weight_loss, aggressive_weight_loss, maintenance, slow_weight_gain, moderate_weight_gain, muscle_gain
    
    # Extended Optional Nutrition Profile Fields
    target_weight: float = Column(Float, nullable=True)
    weekly_weight_change_goal: float = Column(Float, nullable=True)  # in kg (e.g., -0.5, 0.0, +0.25)
    meal_frequency = Column(Integer, default=3, nullable=True)  # number of meals per day
    preferred_calorie_distribution = Column(JSON, default=dict)  # {"breakfast": 0.25, "lunch": 0.35, "dinner": 0.30, "snacks": 0.10}
    
    # Dietary & Food preferences
    dietary_preferences = Column(JSON, default=list)  # ["vegetarian", "low_carb", "keto", etc.]
    allergies = Column(JSON, default=list)  # ["peanuts", "seafood", "dairy", etc.]
    food_restrictions = Column(JSON, default=list)  # ["gluten_free", "halal", "kosher", etc.]
    disliked_foods = Column(JSON, default=list)
    preferred_foods = Column(JSON, default=list)
    
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    user = relationship("User", back_populates="profile")

class NutritionProfile(Base):
    __tablename__ = "nutrition_profiles"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), unique=True, nullable=False)
    bmr = Column(Float, nullable=False)
    tdee = Column(Float, nullable=False)
    daily_calories = Column(Float, nullable=False)
    protein_g = Column(Float, nullable=False)
    carbs_g = Column(Float, nullable=False)
    fat_g = Column(Float, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    user = relationship("User", back_populates="nutrition_profile")
