from pydantic import BaseModel
from typing import Optional, Dict, Any

class MacroTarget(BaseModel):
    value: float
    unit: str = "g"
    daily_target: float
    percentage_of_daily_target: float

class CalorieTarget(BaseModel):
    value: float
    unit: str = "kcal"
    daily_target: float
    percentage_of_daily_target: float

class NutritionSummary(BaseModel):
    calories: float
    protein: float
    carbs: float
    fat: float
    fiber: Optional[float] = 0.0

class NutritionProfileResponse(BaseModel):
    user_id: str
    bmr: float
    tdee: float
    daily_calories: float
    protein_g: float
    carbs_g: float
    fat_g: float

class CompatibilityMetric(BaseModel):
    value: float
    daily_target: float
    percentage: float

class PersonalizedScore(BaseModel):
    score: float  # 0 to 100
    tier: str     # Poor Fit, Low Fit, Moderate Fit, Good Fit, Excellent Fit
    color: str    # Hex or semantic color
    breakdown: Dict[str, float]
    calorie_fit: str
    protein_fit: str
    macro_balance_fit: str

class PersonalizedAnalysis(BaseModel):
    servings: float
    calories: CompatibilityMetric
    protein: CompatibilityMetric
    carbs: CompatibilityMetric
    fat: CompatibilityMetric
    compatibility: PersonalizedScore
    ai_explanation: Optional[str] = None
    ai_recommendations: Optional[list[str]] = None
