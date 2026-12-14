from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.schemas.nutrition import NutritionSummary, PersonalizedAnalysis

class IngredientItem(BaseModel):
    raw_text: Optional[str] = None
    name: str
    quantity: float = 1.0
    unit: str = "serving"
    calories: Optional[float] = 0.0
    protein: Optional[float] = 0.0
    carbs: Optional[float] = 0.0
    fat: Optional[float] = 0.0

class RecipeBase(BaseModel):
    name: str
    source_url: Optional[str] = None
    image_url: Optional[str] = None
    servings: int = Field(1, ge=1)
    prep_time: Optional[str] = None
    cook_time: Optional[str] = None
    ingredients: List[IngredientItem]
    instructions: List[str] = Field(default_factory=list)

class RecipeAnalyzeRequest(BaseModel):
    name: Optional[str] = None
    source_url: Optional[str] = None
    servings: Optional[int] = None
    ingredients: Optional[List[IngredientItem]] = None
    raw_ingredients_text: Optional[List[str]] = None
    raw_html: Optional[str] = None
    instructions: Optional[List[str]] = None
    selected_serving: Optional[float] = 1.0
    # The history entry this request re-analyses (another serving size, or the
    # recipe reopened from history). That entry is updated in place instead of
    # a new one being added, if it is the caller's and names the same recipe.
    update_history_id: Optional[str] = Field(default=None, max_length=36)

class RecipeNutritionBreakdown(BaseModel):
    total: NutritionSummary
    per_serving: NutritionSummary
    ingredients_detail: List[IngredientItem]

class RecipeAnalyzeResponse(BaseModel):
    recipe_id: str
    history_id: Optional[str] = None
    name: str
    source_url: Optional[str] = None
    servings: int
    selected_serving: float
    instructions: List[str]
    nutrition: RecipeNutritionBreakdown
    personalized_analysis: PersonalizedAnalysis
    analyzed_at: datetime

class RecipeHistoryItem(BaseModel):
    id: str
    recipe_id: str
    recipe_name: str
    source_url: Optional[str]
    servings_analyzed: float
    compatibility_score: float
    compatibility_tier: str
    calories_per_serving: float
    protein_per_serving: float
    analyzed_at: datetime
