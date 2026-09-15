import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Recipe(Base):
    __tablename__ = "recipes"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    source_url = Column(String(1024), nullable=True)
    image_url = Column(String(1024), nullable=True)
    servings = Column(Integer, default=1, nullable=False)
    prep_time = Column(String(50), nullable=True)
    cook_time = Column(String(50), nullable=True)
    instructions = Column(JSON, default=list)  # list of strings
    
    # Aggregated Total Nutrition
    total_calories = Column(Float, default=0.0)
    total_protein = Column(Float, default=0.0)
    total_carbs = Column(Float, default=0.0)
    total_fat = Column(Float, default=0.0)
    
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relationships
    ingredients = relationship("RecipeIngredient", back_populates="recipe", cascade="all, delete-orphan")
    history_entries = relationship("UserRecipeHistory", back_populates="recipe", cascade="all, delete-orphan")

class RecipeIngredient(Base):
    __tablename__ = "recipe_ingredients"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    recipe_id = Column(String(36), ForeignKey("recipes.id"), nullable=False)
    raw_text = Column(String(512), nullable=False)
    normalized_name = Column(String(255), nullable=False)
    quantity = Column(Float, default=1.0)
    unit = Column(String(50), default="serving")
    
    # Nutrition per ingredient
    calories = Column(Float, default=0.0)
    protein = Column(Float, default=0.0)
    carbs = Column(Float, default=0.0)
    fat = Column(Float, default=0.0)
    
    recipe = relationship("Recipe", back_populates="ingredients")

class UserRecipeHistory(Base):
    __tablename__ = "user_recipe_history"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    recipe_id = Column(String(36), ForeignKey("recipes.id"), nullable=False)
    
    analyzed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    servings_analyzed = Column(Float, default=1.0)
    
    # Personalized Compatibility Evaluation
    compatibility_score = Column(Float, nullable=False)  # 0 to 100
    compatibility_tier = Column(String(50), nullable=False)  # Excellent Fit, Good Fit, etc.
    personalized_metrics = Column(JSON, default=dict)  # percentages vs daily budget
    ai_explanation = Column(Text, nullable=True)
    
    user = relationship("User", back_populates="recipe_history")
    recipe = relationship("Recipe", back_populates="history_entries")
