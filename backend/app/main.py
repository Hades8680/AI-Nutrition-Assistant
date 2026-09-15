from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.models import User, UserProfile, NutritionProfile, Recipe, RecipeIngredient, UserRecipeHistory, FoodCache
from app.api import auth_router, users_router, recipes_router, ai_router, health_router
from app.services.nutrition_provider import DEFAULT_FOOD_DATABASE

# Create Database Tables
Base.metadata.create_all(bind=engine)

def auto_migrate_schema():
    """Ensure newly added columns exist in existing SQLite database files."""
    inspector = inspect(engine)
    with engine.connect() as conn:
        # Check user_profiles table columns
        if "user_profiles" in inspector.get_table_names():
            columns = [col["name"] for col in inspector.get_columns("user_profiles")]
            new_cols = {
                "target_weight": "FLOAT",
                "weekly_weight_change_goal": "FLOAT",
                "meal_frequency": "INTEGER DEFAULT 3",
                "preferred_calorie_distribution": "JSON DEFAULT '{}'",
                "food_restrictions": "JSON DEFAULT '[]'"
            }
            for col_name, col_type in new_cols.items():
                if col_name not in columns:
                    try:
                        conn.execute(text(f"ALTER TABLE user_profiles ADD COLUMN {col_name} {col_type}"))
                        conn.commit()
                    except Exception:
                        pass

auto_migrate_schema()

# Populate initial Food Cache
def init_food_cache():
    db = SessionLocal()
    try:
        if db.query(FoodCache).count() == 0:
            for food_name, nut in DEFAULT_FOOD_DATABASE.items():
                cache_item = FoodCache(
                    food_name=food_name,
                    aliases=[food_name],
                    calories_per_100g=nut["calories"],
                    protein_per_100g=nut["protein"],
                    carbs_per_100g=nut["carbs"],
                    fat_per_100g=nut["fat"],
                    fiber_per_100g=nut.get("fiber", 0.0),
                    source="internal_db"
                )
                db.add(cache_item)
            db.commit()
    finally:
        db.close()

init_food_cache()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Backend Integration & AI Middleware for AI Personalized Nutrition & Recipe Assistant",
    version="1.0.0"
)

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows browser extension and any frontend origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(health_router)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(users_router, prefix=settings.API_V1_STR)
app.include_router(recipes_router, prefix=settings.API_V1_STR)
app.include_router(ai_router, prefix=settings.API_V1_STR)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
