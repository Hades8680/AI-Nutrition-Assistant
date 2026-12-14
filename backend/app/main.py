import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.core.schema_migrations import ensure_indexes, migrate_history_to_macros_user_id
from app.models import Recipe, RecipeIngredient, UserRecipeHistory, FoodCache, SubstitutionCache, AgentUsage
from app.api import meal_plan_router, me_router, users_router, recipes_router, ai_router, health_router
# Phase 1: Use extended food database (130+ foods, 14 categories)
from app.data.food_database_extended import FOOD_DATABASE_EXTENDED

logger = logging.getLogger(__name__)

# Create Database Tables
Base.metadata.create_all(bind=engine)

# Databases created before user data moved to Macros-Calculator still have the
# old user_recipe_history layout; convert it in place.
migrate_history_to_macros_user_id(engine)
ensure_indexes(engine)

# Populate initial Food Cache from extended database
def init_food_cache():
    db = SessionLocal()
    try:
        existing_names = {row[0] for row in db.query(FoodCache.food_name).all()}
        for food in FOOD_DATABASE_EXTENDED:
            if food["name"] not in existing_names:
                cache_item = FoodCache(
                    food_name=food["name"],
                    aliases=food.get("aliases", [food["name"]]),
                    calories_per_100g=food["calories_per_100g"],
                    protein_per_100g=food["protein_per_100g"],
                    carbs_per_100g=food["carbs_per_100g"],
                    fat_per_100g=food["fat_per_100g"],
                    fiber_per_100g=food.get("fiber_per_100g", 0.0),
                    source=food.get("source", "internal_db")
                )
                db.add(cache_item)
                existing_names.add(food["name"])
        db.commit()
    finally:
        db.close()

init_food_cache()

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Stateless nutrition engine: analyses recipes against the profile held by Macros-Calculator",
    version="2.0.0"
)

# CORS: explicit origins from settings. Authentication is a Bearer header, not a
# cookie, so credentials stay off.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# An uploaded backup is read in full before the endpoint runs, so its size is
# checked here, from the declared length, before the body is touched.
from app.schemas.data_management import MAX_IMPORT_BYTES


@app.middleware("http")
async def limit_import_size(request: Request, call_next):
    if request.method == "POST" and request.url.path.endswith("/me/data/import"):
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > MAX_IMPORT_BYTES:
            return JSONResponse(status_code=413, content={"detail": "Tệp quá lớn (tối đa 8 MB)."})
    return await call_next(request)


# Mount API Routers
app.include_router(health_router)
app.include_router(users_router, prefix=settings.API_V1_STR)
app.include_router(recipes_router, prefix=settings.API_V1_STR)
app.include_router(ai_router, prefix=settings.API_V1_STR)
app.include_router(me_router, prefix=settings.API_V1_STR)
app.include_router(meal_plan_router, prefix=settings.API_V1_STR)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
