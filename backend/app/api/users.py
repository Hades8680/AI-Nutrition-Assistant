from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import date
import logging
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.profile import UserProfile, NutritionProfile
from app.services.nutrition_calculator import NutritionCalculator, ACTIVITY_LEVELS, GOALS
from app.schemas.user import (
    UserResponse, UserProfileResponse, UserProfileUpdate, UserImportRequest,
    MacrosSyncRequest, ActivityLevelDetail, GoalDetail
)
from app.services.macros_calculator.client import macros_calculator_client
from app.schemas.nutrition import NutritionProfileResponse

logger = logging.getLogger(__name__)



router = APIRouter(prefix="/users", tags=["Users & Profiles"])

def _update_or_create_nutrition(user_id: str, profile: UserProfile, db: Session) -> NutritionProfile:
    targets = NutritionCalculator.calculate_daily_targets(
        weight_kg=profile.weight_kg,
        height_cm=profile.height_cm,
        age=profile.age,
        sex=profile.sex,
        activity_level=profile.activity_level,
        goal=profile.goal,
        weekly_weight_change_goal=profile.weekly_weight_change_goal
    )
    nut_prof = db.query(NutritionProfile).filter(NutritionProfile.user_id == user_id).first()
    if not nut_prof:
        nut_prof = NutritionProfile(user_id=user_id, **targets)
        db.add(nut_prof)
    else:
        nut_prof.bmr = targets["bmr"]
        nut_prof.tdee = targets["tdee"]
        nut_prof.daily_calories = targets["daily_calories"]
        nut_prof.protein_g = targets["protein_g"]
        nut_prof.carbs_g = targets["carbs_g"]
        nut_prof.fat_g = targets["fat_g"]
    return nut_prof

def _map_profile_to_response(user_id: str, profile: Optional[UserProfile]) -> UserProfileResponse:
    if not profile:
        return UserProfileResponse(
            user_id=user_id,
            age=25,
            sex="male",
            height_cm=170.0,
            weight_kg=65.0,
            activity_level="moderately_active",
            goal="maintenance",
            target_weight=None,
            weekly_weight_change_goal=None,
            meal_frequency=3,
            preferred_calorie_distribution={},
            dietary_preferences=[],
            allergies=[],
            food_restrictions=[],
            disliked_foods=[],
            preferred_foods=[],
            updated_at=None
        )
    return UserProfileResponse(
        user_id=user_id,
        age=profile.age,
        sex=profile.sex,
        height_cm=profile.height_cm,
        weight_kg=profile.weight_kg,
        activity_level=profile.activity_level,
        goal=profile.goal,
        target_weight=profile.target_weight,
        weekly_weight_change_goal=profile.weekly_weight_change_goal,
        meal_frequency=profile.meal_frequency or 3,
        preferred_calorie_distribution=profile.preferred_calorie_distribution or {},
        dietary_preferences=profile.dietary_preferences or [],
        allergies=profile.allergies or [],
        food_restrictions=profile.food_restrictions or [],
        disliked_foods=profile.disliked_foods or [],
        preferred_foods=profile.preferred_foods or [],
        updated_at=profile.updated_at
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
def get_current_user_info(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        created_at=current_user.created_at,
        profile=_map_profile_to_response(current_user.id, profile)
    )

@router.get("/me/profile", response_model=UserProfileResponse)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        _update_or_create_nutrition(current_user.id, profile, db)
        db.commit()
        db.refresh(profile)
    return _map_profile_to_response(current_user.id, profile)


@router.put("/me/profile", response_model=UserProfileResponse)
async def update_my_profile(req: UserProfileUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        
    profile.age = req.age
    profile.sex = req.sex
    profile.height_cm = req.height_cm
    profile.weight_kg = req.weight_kg
    profile.activity_level = req.activity_level
    profile.goal = req.goal
    
    # Extended optional fields
    profile.target_weight = req.target_weight
    profile.weekly_weight_change_goal = req.weekly_weight_change_goal
    profile.meal_frequency = req.meal_frequency
    profile.preferred_calorie_distribution = req.preferred_calorie_distribution
    
    profile.dietary_preferences = req.dietary_preferences
    profile.allergies = req.allergies
    profile.food_restrictions = req.food_restrictions
    profile.disliked_foods = req.disliked_foods
    profile.preferred_foods = req.preferred_foods
    
    nut_prof = _update_or_create_nutrition(current_user.id, profile, db)
    db.commit()
    db.refresh(profile)
    
    # Two-way push to Macros-Calculator (if server is running)
    try:
        auth_data = await macros_calculator_client.login_or_signup(current_user.email, "secretpassword123")
        if auth_data and auth_data.get("access_token"):
            token = auth_data.get("access_token")
            current_year = date.today().year
            birth_year = max(1920, current_year - int(profile.age))
            birth_date_str = f"{birth_year}-01-01"

            mc_act = "moderately_active"
            if profile.activity_level in ["sedentary", "lightly_active", "moderately_active", "very_active", "extra_active"]:
                mc_act = profile.activity_level

            goal_rate = 0.0
            if profile.goal in ["slow_weight_loss", "moderate_weight_loss", "aggressive_weight_loss"]:
                goal_rate = float(profile.weekly_weight_change_goal or -0.5)
            elif profile.goal in ["slow_weight_gain", "moderate_weight_gain", "muscle_gain"]:
                goal_rate = float(profile.weekly_weight_change_goal or 0.25)

            await macros_calculator_client.update_settings({
                "calorie_goal": float(nut_prof.daily_calories),
                "protein_goal": float(nut_prof.protein_g),
                "carbs_goal": float(nut_prof.carbs_g),
                "fat_goal": float(nut_prof.fat_g),
                "track_carbs": True,
                "track_fat": True,
                "weight_unit": "kg",
                "height_cm": float(profile.height_cm),
                "birth_date": birth_date_str,
                "sex": profile.sex,
                "activity_level": mc_act,
                "goal_rate_kg_per_week": goal_rate
            }, token=token)
    except Exception as e:
        logger.warning(f"Could not push profile to Macros-Calculator: {e}")
        
    return _map_profile_to_response(current_user.id, profile)

@router.get("/me/nutrition-profile", response_model=NutritionProfileResponse)
def get_my_nutrition_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    nut_prof = db.query(NutritionProfile).filter(NutritionProfile.user_id == current_user.id).first()
    if not nut_prof:
        profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy hồ sơ người dùng.")
        nut_prof = _update_or_create_nutrition(current_user.id, profile, db)
        db.commit()
        db.refresh(nut_prof)
        
    return NutritionProfileResponse(
        user_id=current_user.id,
        bmr=nut_prof.bmr,
        tdee=nut_prof.tdee,
        daily_calories=nut_prof.daily_calories,
        protein_g=nut_prof.protein_g,
        carbs_g=nut_prof.carbs_g,
        fat_g=nut_prof.fat_g
    )

@router.post("/import", response_model=UserProfileResponse)
async def import_user_profile(req: UserImportRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Import user profile data from external app or JSON (Phần 19)"""
    return await update_my_profile(req=UserProfileUpdate(**req.model_dump()), current_user=current_user, db=db)


@router.post("/sync-macros-calculator", response_model=UserProfileResponse)
async def sync_profile_from_macros_calculator(
    req: MacrosSyncRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Sync user profile and calorie/macro goals directly from Macros-Calculator API.
    """
    token = req.macros_token
    if not token and req.email and req.password:
        auth_data = await macros_calculator_client.login_or_signup(req.email, req.password)
        if auth_data:
            token = auth_data.get("access_token")

    if not token:
        # Auto-authenticate with current user credentials against Macros Calculator
        auth_data = await macros_calculator_client.login_or_signup(current_user.email, "secretpassword123")
        if auth_data:
            token = auth_data.get("access_token")

    settings_data = await macros_calculator_client.get_settings(token=token)
    if not settings_data:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Không thể kết nối tới nền tảng Macros-Calculator. Hãy chắc chắn server Macros-Calculator đang hoạt động."
        )



    # Map settings from Macros-Calculator to internal profile
    age = macros_calculator_client.calculate_age_from_birth_date(settings_data.get("birth_date"))
    height_cm = float(settings_data.get("height_cm") or 170.0)
    sex = "female" if str(settings_data.get("sex", "")).lower() in ["female", "f"] else "male"
    
    # Activity level mapping
    raw_activity = str(settings_data.get("activity_level") or "moderately_active").lower()
    activity_map = {
        "sedentary": "sedentary",
        "light": "lightly_active",
        "lightly_active": "lightly_active",
        "moderate": "moderately_active",
        "moderately_active": "moderately_active",
        "heavy": "very_active",
        "very_active": "very_active",
        "extra_active": "extra_active"
    }
    activity_level = activity_map.get(raw_activity, "moderately_active")
    
    goal_rate = settings_data.get("goal_rate_kg_per_week")
    goal = macros_calculator_client.map_goal_rate_to_internal_goal(goal_rate)

    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    profile.age = age
    profile.height_cm = height_cm
    profile.sex = sex
    profile.activity_level = activity_level
    profile.goal = goal
    profile.weekly_weight_change_goal = float(goal_rate) if goal_rate is not None else None

    # Use calorie targets directly from Macros Calculator if provided
    cal_goal = settings_data.get("calorie_goal")
    prot_goal = settings_data.get("protein_goal")
    carbs_goal = settings_data.get("carbs_goal")
    fat_goal = settings_data.get("fat_goal")

    nut_prof = db.query(NutritionProfile).filter(NutritionProfile.user_id == current_user.id).first()
    if cal_goal and prot_goal:
        if not nut_prof:
            nut_prof = NutritionProfile(
                user_id=current_user.id,
                bmr=round(10 * profile.weight_kg + 6.25 * profile.height_cm - 5 * profile.age + (5 if profile.sex == "male" else -161), 1),
                tdee=round(cal_goal, 1),
                daily_calories=round(cal_goal, 1),
                protein_g=round(prot_goal, 1),
                carbs_g=round(carbs_goal or 250.0, 1),
                fat_g=round(fat_goal or 65.0, 1)
            )
            db.add(nut_prof)
        else:
            nut_prof.daily_calories = round(cal_goal, 1)
            nut_prof.protein_g = round(prot_goal, 1)
            nut_prof.carbs_g = round(carbs_goal or 250.0, 1)
            nut_prof.fat_g = round(fat_goal or 65.0, 1)
    else:
        _update_or_create_nutrition(current_user.id, profile, db)

    db.commit()
    db.refresh(profile)
    return _map_profile_to_response(current_user.id, profile)


# Integration Endpoints (Phần 7)
@router.get("/{user_id}/nutrition-profile", response_model=NutritionProfileResponse)
def get_user_nutrition_profile_by_id(user_id: str, db: Session = Depends(get_db)):
    nut_prof = db.query(NutritionProfile).filter(NutritionProfile.user_id == user_id).first()
    if not nut_prof:
        profile = db.query(UserProfile).filter(UserProfile.user_id == user_id).first()
        if not profile:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy hồ sơ dinh dưỡng người dùng.")
        nut_prof = _update_or_create_nutrition(user_id, profile, db)
        db.commit()
        db.refresh(nut_prof)
        
    return NutritionProfileResponse(
        user_id=user_id,
        bmr=nut_prof.bmr,
        tdee=nut_prof.tdee,
        daily_calories=nut_prof.daily_calories,
        protein_g=nut_prof.protein_g,
        carbs_g=nut_prof.carbs_g,
        fat_g=nut_prof.fat_g
    )
