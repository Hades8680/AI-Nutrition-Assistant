"""Profile endpoints. The profile itself lives in Macros-Calculator; this module
reads it (and writes it back) on the caller's behalf using the caller's own
token. Nothing about the user is stored in this service."""
import logging
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.core import macros_auth
from app.core.macros_auth import MacrosUser, get_current_user, get_user_context
from app.schemas.nutrition import NutritionProfileResponse
from app.schemas.user import (
    ActivityLevelDetail, GoalDetail, UserImportRequest, UserProfileResponse,
    UserProfileUpdate, UserResponse,
)
from app.services.macros_calculator.client import MacrosUnavailable, macros_calculator_client
from app.services.macros_calculator.profile import (
    DIET_FIELDS, INTERNAL_TO_MACROS_ACTIVITY, UserContext, build_context,
)
from app.services.nutrition_calculator import NutritionCalculator

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["Users & Profiles"])

# kg/week sent to Macros for each named goal when the client gives no explicit
# rate. Each value falls inside the band that maps back to the same goal.
DEFAULT_GOAL_RATE = {
    "aggressive_weight_loss": -0.75,
    "moderate_weight_loss": -0.35,
    "slow_weight_loss": -0.1,
    "weight_loss": -0.35,
    "lose_weight": -0.35,
    "maintenance": 0.0,
    "maintain_weight": 0.0,
    "slow_weight_gain": 0.1,
    "moderate_weight_gain": 0.3,
    "weight_gain": 0.3,
    "gain_weight": 0.3,
    "muscle_gain": 0.5,
}


def _profile_response(user_id: int, ctx: UserContext) -> UserProfileResponse:
    return UserProfileResponse(
        user_id=str(user_id),
        age=ctx.age,
        sex=ctx.sex,
        height_cm=ctx.height_cm,
        weight_kg=ctx.weight_kg,
        activity_level=ctx.activity_level,
        goal=ctx.goal,
        target_weight=None,
        weekly_weight_change_goal=ctx.weekly_weight_change_goal,
        meal_frequency=3,
        preferred_calorie_distribution={},
        dietary_preferences=ctx.dietary_preferences,
        allergies=ctx.allergies,
        food_restrictions=ctx.food_restrictions,
        health_conditions=ctx.health_conditions,
        disliked_foods=ctx.disliked_foods,
        preferred_foods=[],
        updated_at=None,
    )


@router.get("/metadata/activity-levels", response_model=List[ActivityLevelDetail])
def get_activity_levels():
    """Return 5 detailed activity levels with multipliers, Vietnamese descriptions and examples (Phần 4)"""
    return NutritionCalculator.get_activity_metadata()


@router.get("/metadata/goals", response_model=List[GoalDetail])
def get_goals():
    """Return categorized goals with descriptions and Vietnamese explanations (Phần 5)"""
    return NutritionCalculator.get_goal_metadata()


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
):
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        created_at=None,
        profile=_profile_response(current_user.id, ctx),
    )


@router.get("/me/profile", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
):
    return _profile_response(current_user.id, ctx)


@router.put("/me/profile", response_model=UserProfileResponse)
async def update_my_profile(
    req: UserProfileUpdate,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
):
    """Save the profile to Macros-Calculator, the only place it is stored."""
    # Recompute the daily targets from the submitted profile, as this endpoint
    # always has, and send them with it.
    targets = NutritionCalculator.calculate_daily_targets(
        weight_kg=req.weight_kg,
        height_cm=req.height_cm,
        age=req.age,
        sex=req.sex,
        activity_level=req.activity_level,
        goal=req.goal,
        weekly_weight_change_goal=req.weekly_weight_change_goal,
    )

    # Keep the stored birth date when it already yields the submitted age:
    # the profile only carries an age, and rewriting the date to 1 January each
    # time would drift it by up to a year.
    existing_birth = ctx.raw_settings.get("birth_date")
    if existing_birth and ctx.age == req.age:
        birth_date = existing_birth
    else:
        birth_date = f"{max(1920, date.today().year - int(req.age))}-01-01"

    # Macros stores only a weekly rate, not a named goal, so the goal survives
    # the round trip only if the rate we send maps back to it (see
    # MacrosCalculatorClient.map_goal_rate_to_internal_goal). An explicit
    # weekly_weight_change_goal wins; otherwise use a representative rate.
    if req.weekly_weight_change_goal is not None:
        goal_rate = float(req.weekly_weight_change_goal)
    else:
        goal_rate = DEFAULT_GOAL_RATE.get(req.goal, 0.0)

    # PUT /api/settings replaces the calorie goals and tracking flags, so start
    # from what Macros holds now and change only what this request owns.
    payload = {
        key: ctx.raw_settings[key]
        for key in (
            "track_carbs", "track_fat", "weight_unit", "targets_auto", "water_goal_ml",
            "water_quick_adds", "steps_goal", "weigh_in_reminder_time", "weigh_in_reminder_days",
        )
        if key in ctx.raw_settings
    }
    payload.update({
        "calorie_goal": float(targets["daily_calories"]),
        "protein_goal": float(targets["protein_g"]),
        "carbs_goal": float(targets["carbs_g"]),
        "fat_goal": float(targets["fat_g"]),
        "height_cm": float(req.height_cm),
        "birth_date": birth_date,
        "sex": req.sex,
        "activity_level": INTERNAL_TO_MACROS_ACTIVITY.get(req.activity_level, "moderate"),
        "goal_rate_kg_per_week": goal_rate,
    })
    payload.setdefault("track_carbs", True)
    payload.setdefault("track_fat", True)
    payload.setdefault("weight_unit", "kg")
    # Only the dietary lists this request actually carried. An older client
    # does not know about health_conditions or disliked_foods, and leaving them
    # out of the PUT makes Macros keep what it holds; sending [] would erase an
    # allergy list the user set elsewhere.
    for name in DIET_FIELDS:
        if name in req.model_fields_set:
            payload[name] = getattr(req, name)

    try:
        saved = await macros_calculator_client.update_settings(payload, token=current_user.token)
        if saved is None:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Macros Calculator từ chối lưu hồ sơ. Vui lòng kiểm tra lại các giá trị.",
            )
        # Log a weigh-in only when the weight actually changed.
        if abs(float(req.weight_kg) - ctx.weight_kg) >= 0.05:
            await macros_calculator_client.save_weight(
                date.today().isoformat(), float(req.weight_kg), token=current_user.token
            )
    except MacrosUnavailable as e:
        logger.warning("Macros-Calculator unavailable while saving a profile: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không kết nối được tới Macros Calculator.",
        )
    finally:
        macros_auth.invalidate(current_user.token)

    # Re-read so the response shows what Macros actually stored (it may
    # recompute targets when targets_auto is on).
    fresh_settings = saved
    try:
        fresh_targets = await macros_calculator_client.get_targets(current_user.token)
    except MacrosUnavailable:
        fresh_targets = {"weight_kg": req.weight_kg}
    return _profile_response(current_user.id, build_context(fresh_settings, fresh_targets))


@router.get("/me/nutrition-profile", response_model=NutritionProfileResponse)
async def get_my_nutrition_profile(
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
):
    return NutritionProfileResponse(
        user_id=str(current_user.id),
        bmr=ctx.bmr,
        tdee=ctx.tdee,
        daily_calories=ctx.daily_calories,
        protein_g=ctx.protein_g,
        carbs_g=ctx.carbs_g,
        fat_g=ctx.fat_g,
    )


@router.post("/import", response_model=UserProfileResponse)
async def import_user_profile(
    req: UserImportRequest,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
):
    """Import user profile data from external app or JSON (Phần 19)"""
    return await update_my_profile(
        req=UserProfileUpdate(**req.model_dump()), current_user=current_user, ctx=ctx
    )
