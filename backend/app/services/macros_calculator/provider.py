import logging
from typing import Dict, Any, Optional
from app.services.nutrition_provider import (
    BaseNutritionProvider,
    InternalDBNutritionProvider,
    UnitConversionService,
)
from app.services.macros_calculator.client import macros_calculator_client, MacrosCalculatorClient

logger = logging.getLogger(__name__)


class MacrosCalculatorNutritionProvider(BaseNutritionProvider):
    """
    Nutrition provider that looks up ingredient nutrition from Macros-Calculator food database,
    with fallback to extended internal database when not found or service unavailable.

    Unit conversion now uses UnitConversionService (MASS/VOLUME/COUNT),
    replacing the deprecated UNIT_TO_GRAMS flat dict.
    """

    def __init__(self, client: Optional[MacrosCalculatorClient] = None):
        self.client = client or macros_calculator_client
        self.fallback = InternalDBNutritionProvider()

    async def get_ingredient_nutrition(
        self, name: str, quantity: float, unit: str
    ) -> Dict[str, float]:
        clean_name = name.strip()
        try:
            foods = await self.client.search_foods(clean_name)
            if foods:
                food = foods[0]
                cal = float(food.get("calories") or 0.0)
                prot = float(food.get("protein") or 0.0)
                carb = float(food.get("carbs") or 0.0)
                fat = float(food.get("fat") or 0.0)
                # Macros-Calculator returns values per serving_size grams
                serving_size = float(food.get("serving_size") or 100.0)

                # Use new UnitConversionService instead of deprecated UNIT_TO_GRAMS
                grams, qty_status, _ = UnitConversionService.convert(
                    quantity=quantity,
                    unit=unit,
                    food_name=clean_name,
                )

                if grams is None or grams <= 0 or qty_status in ("vague", "unit_unknown"):
                    logger.debug(
                        f"[MacrosProvider] Could not determine grams for '{name}' "
                        f"(unit='{unit}', status={qty_status}). Returning zeros."
                    )
                    return {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}

                scale = grams / max(1.0, serving_size)
                return {
                    "calories": round(cal * scale, 2),
                    "protein":  round(prot * scale, 2),
                    "carbs":    round(carb * scale, 2),
                    "fat":      round(fat * scale, 2),
                    "fiber":    0.0,
                }
        except Exception as e:
            logger.debug(f"[MacrosProvider] food lookup skipped for '{name}' ({e}), using fallback.")

        return await self.fallback.get_ingredient_nutrition(name, quantity, unit)

