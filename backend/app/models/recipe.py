import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index, JSON, Text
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
    # Paging a person's history newest-first reads exactly this pair.
    __table_args__ = (Index("ix_history_user_analyzed", "macros_user_id", "analyzed_at"),)
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    # The Macros-Calculator user id. A plain integer, deliberately not a foreign
    # key: the account lives in another service's database.
    #
    # Nullable only for rows that predate the migration and could not be matched
    # to a Macros account yet. Those rows keep their old UUID in `legacy_user_id`
    # so scripts/migrate_to_macros.py can map them by email later. A NULL
    # macros_user_id never equals any caller's id, so such a row is invisible to
    # everyone rather than visible to the wrong person.
    macros_user_id = Column(Integer, nullable=True, index=True)
    legacy_user_id = Column(String(36), nullable=True)
    recipe_id = Column(String(36), ForeignKey("recipes.id"), nullable=False)
    
    analyzed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    servings_analyzed = Column(Float, default=1.0)
    
    # Personalized Compatibility Evaluation
    compatibility_score = Column(Float, nullable=False)  # 0 to 100
    compatibility_tier = Column(String(50), nullable=False)  # Excellent Fit, Good Fit, etc.
    personalized_metrics = Column(JSON, default=dict)  # percentages vs daily budget
    ai_explanation = Column(Text, nullable=True)
    
    recipe = relationship("Recipe", back_populates="history_entries")
