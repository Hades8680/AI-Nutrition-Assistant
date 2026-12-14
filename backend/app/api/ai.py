from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from app.core.macros_auth import get_current_user, MacrosUser

from app.services.ai_service import ai_service

router = APIRouter(prefix="/ai", tags=["AI Services"])

class NormalizeIngredientRequest(BaseModel):
    raw_name: str

class NormalizeIngredientResponse(BaseModel):
    raw_name: str
    normalized_name: str

class ExplainAnalysisRequest(BaseModel):
    recipe_name: str
    user_goal: str
    daily_calories_target: float
    daily_protein_target: float
    meal_calories: float
    meal_protein: float
    calories_percentage: float
    protein_percentage: float
    compatibility_score: float
    compatibility_tier: str

@router.post("/normalize-ingredients", response_model=NormalizeIngredientResponse)
async def normalize_ingredient(req: NormalizeIngredientRequest, current_user: MacrosUser = Depends(get_current_user)):
    normalized = await ai_service.normalize_ingredient_name(req.raw_name)
    return NormalizeIngredientResponse(raw_name=req.raw_name, normalized_name=normalized)

@router.post("/explain-analysis")
async def explain_analysis(req: ExplainAnalysisRequest, current_user: MacrosUser = Depends(get_current_user)):
    result = await ai_service.generate_personalized_explanation(
        recipe_name=req.recipe_name,
        user_goal=req.user_goal,
        user_profile_summary={"daily_calories": req.daily_calories_target, "protein_g": req.daily_protein_target},
        calculated_nutrition={
            "calories": req.meal_calories,
            "protein": req.meal_protein,
            "calories_percentage": req.calories_percentage,
            "protein_percentage": req.protein_percentage
        },
        compatibility_score=req.compatibility_score,
        compatibility_tier=req.compatibility_tier
    )
    return result
