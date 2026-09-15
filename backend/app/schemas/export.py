from pydantic import BaseModel
from typing import Optional, List, Dict, Any

class ExportRecipeResponse(BaseModel):
    recipe_id: str
    name: str
    source_url: Optional[str] = None
    servings: int
    ingredients: List[Dict[str, Any]]
    instructions: List[str]
    nutrition_per_serving: Dict[str, float]
    total_nutrition: Dict[str, float]
    user_personalized_analysis: Dict[str, Any]
