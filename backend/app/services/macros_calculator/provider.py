import logging
from typing import Dict, Any, Optional
from app.services.nutrition_provider import BaseNutritionProvider, UNIT_TO_GRAMS, InternalDBNutritionProvider
from app.services.macros_calculator.client import macros_calculator_client, MacrosCalculatorClient

logger = logging.getLogger(__name__)

class MacrosCalculatorNutritionProvider(BaseNutritionProvider):
    """
    Nutrition provider that looks up ingredient nutrition from Macros-Calculator food database,
    with fallback to internal database when not found or when service is unavailable.
    """
    def __init__(self, client: Optional[MacrosCalculatorClient] = None):
        self.client = client or macros_calculator_client
        self.fallback = InternalDBNutritionProvider()

    async def get_ingredient_nutrition(self, name: str, quantity: float, unit: str) -> Dict[str, float]:
        clean_name = name.strip()
        try:
            foods = await self.client.search_foods(clean_name)
            if foods:
                # Get the first closest match
                food = foods[0]
                # Macros Calculator food schema:
                # calories, protein, carbs, fat (usually per serving or per 100g)
                # serving_size, serving_unit
                cal = float(food.get("calories") or 0.0)
                prot = float(food.get("protein") or 0.0)
                carb = float(food.get("carbs") or 0.0)
                fat = float(food.get("fat") or 0.0)
                serving_size = float(food.get("serving_size") or 100.0)
                
                # Convert input unit to grams
                clean_unit = unit.lower().strip().rstrip("s")
                gram_multiplier = UNIT_TO_GRAMS.get(clean_unit, 1.0)
                if clean_unit not in UNIT_TO_GRAMS and unit.lower().strip() in UNIT_TO_GRAMS:
                    gram_multiplier = UNIT_TO_GRAMS[unit.lower().strip()]
                
                total_grams = max(1.0, quantity * gram_multiplier)
                scale = total_grams / max(1.0, serving_size)
                
                return {
                    "calories": round(cal * scale, 2),
                    "protein": round(prot * scale, 2),
                    "carbs": round(carb * scale, 2),
                    "fat": round(fat * scale, 2),
                    "fiber": 0.0
                }
        except Exception as e:
            logger.debug(f"Macros Calculator food lookup skipped ({e}), using fallback.")
            
        return await self.fallback.get_ingredient_nutrition(name, quantity, unit)
