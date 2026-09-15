import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, JSON
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class FoodCache(Base):
    __tablename__ = "food_cache"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    food_name = Column(String(255), unique=True, index=True, nullable=False)
    aliases = Column(JSON, default=list)  # ["chicken breast", "ức gà", "boneless skinless chicken breast"]
    
    # Nutrition values per 100g
    calories_per_100g = Column(Float, nullable=False, default=0.0)
    protein_per_100g = Column(Float, nullable=False, default=0.0)
    carbs_per_100g = Column(Float, nullable=False, default=0.0)
    fat_per_100g = Column(Float, nullable=False, default=0.0)
    fiber_per_100g = Column(Float, nullable=False, default=0.0)
    
    source = Column(String(50), default="internal_db")  # usda, internal_db, manual
    confidence = Column(Float, default=1.0)
    cached_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
