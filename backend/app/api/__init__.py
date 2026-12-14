from app.api.users import router as users_router
from app.api.recipes import router as recipes_router
from app.api.ai import router as ai_router
from app.api.health import router as health_router
from app.api.me import router as me_router
from app.api.meal_plan import router as meal_plan_router

__all__ = [
    "users_router",
    "recipes_router",
    "ai_router",
    "health_router",
    "me_router",
    "meal_plan_router"
]
