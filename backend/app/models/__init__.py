from app.core.database import Base
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory
from app.models.food_cache import FoodCache
from app.models.substitution import SubstitutionCache, AgentUsage
from app.models.recipe_note import UserRecipeNote
from app.models.meal_log import UserMealLog
from app.models.meal_plan import UserMealPlanEntry

# No User / UserProfile / NutritionProfile: accounts, body profile, dietary
# profile and targets live in Macros-Calculator, the single source of truth.

__all__ = [
    "Base",
    "Recipe",
    "RecipeIngredient",
    "UserRecipeHistory",
    "FoodCache",
    "SubstitutionCache",
    "AgentUsage",
    "UserRecipeNote",
    "UserMealLog",
    "UserMealPlanEntry"
]
