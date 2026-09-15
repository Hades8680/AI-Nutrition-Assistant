from app.api.auth import router as auth_router
from app.api.users import router as users_router
from app.api.recipes import router as recipes_router
from app.api.ai import router as ai_router
from app.api.health import router as health_router

__all__ = [
    "auth_router",
    "users_router",
    "recipes_router",
    "ai_router",
    "health_router"
]
