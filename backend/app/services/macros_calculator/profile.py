"""Turn Macros-Calculator's settings + targets payloads into the profile this
service works with.

Macros-Calculator owns the data. Nothing here is persisted: a UserContext is
built per request (and cached briefly in `app.core.macros_auth`) and thrown away.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.services.macros_calculator.client import MacrosCalculatorClient
from app.services.nutrition_calculator import NutritionCalculator

# Macros activity level -> this service's activity level. The names overlap but
# do not line up: Macros' "very_active" (x1.9) is our "extra_active" (x1.9),
# and Macros' "active" (x1.725) is our "very_active" (x1.725).
MACROS_TO_INTERNAL_ACTIVITY = {
    "sedentary": "sedentary",
    "light": "lightly_active",
    "moderate": "moderately_active",
    "active": "very_active",
    "very_active": "extra_active",
}
INTERNAL_TO_MACROS_ACTIVITY = {v: k for k, v in MACROS_TO_INTERNAL_ACTIVITY.items()}

DIET_FIELDS = (
    "allergies",
    "food_restrictions",
    "dietary_preferences",
    "health_conditions",
    "disliked_foods",
)

DEFAULT_WEIGHT_KG = 70.0


def _string_list(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


@dataclass(frozen=True)
class UserContext:
    """Everything the analysis needs to know about one user, read-only."""

    age: int
    sex: str
    height_cm: float
    weight_kg: float
    activity_level: str
    goal: str
    weekly_weight_change_goal: Optional[float]
    bmr: float
    tdee: float
    daily_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    allergies: List[str] = field(default_factory=list)
    food_restrictions: List[str] = field(default_factory=list)
    dietary_preferences: List[str] = field(default_factory=list)
    health_conditions: List[str] = field(default_factory=list)
    disliked_foods: List[str] = field(default_factory=list)
    # The raw Macros settings, kept so a profile update can PUT them back whole
    # (PUT /api/settings replaces the calorie goals and flags).
    raw_settings: Dict[str, Any] = field(default_factory=dict)


def build_context(settings_data: Dict[str, Any], targets: Optional[Dict[str, Any]] = None) -> UserContext:
    targets = targets or {}

    age = MacrosCalculatorClient.calculate_age_from_birth_date(settings_data.get("birth_date"))
    height_cm = float(settings_data.get("height_cm") or 170.0)
    sex = "female" if str(settings_data.get("sex") or "").lower() in ("female", "f") else "male"
    activity = MACROS_TO_INTERNAL_ACTIVITY.get(
        str(settings_data.get("activity_level") or "").lower(), "moderately_active"
    )
    goal_rate = settings_data.get("goal_rate_kg_per_week")
    goal = MacrosCalculatorClient.map_goal_rate_to_internal_goal(goal_rate)
    weight_kg = float(targets.get("weight_kg") or DEFAULT_WEIGHT_KG)

    bmr = targets.get("bmr")
    if bmr is None:
        bmr = NutritionCalculator.calculate_bmr(weight_kg, height_cm, age, sex)
    tdee = targets.get("tdee")
    if tdee is None:
        tdee = NutritionCalculator.calculate_tdee(bmr, activity)

    return UserContext(
        age=age,
        sex=sex,
        height_cm=height_cm,
        weight_kg=weight_kg,
        activity_level=activity,
        goal=goal,
        weekly_weight_change_goal=float(goal_rate) if goal_rate is not None else None,
        bmr=float(bmr),
        tdee=float(tdee),
        daily_calories=float(settings_data.get("calorie_goal") or 2000.0),
        protein_g=float(settings_data.get("protein_goal") or 120.0),
        carbs_g=float(settings_data.get("carbs_goal") or 250.0),
        fat_g=float(settings_data.get("fat_goal") or 65.0),
        raw_settings=dict(settings_data),
        **{name: _string_list(settings_data.get(name)) for name in DIET_FIELDS},
    )
