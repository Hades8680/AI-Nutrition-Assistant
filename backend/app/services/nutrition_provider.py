from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
import httpx
import re
from app.core.config import settings

# Conversion factors to grams
UNIT_TO_GRAMS: Dict[str, float] = {
    "g": 1.0,
    "gram": 1.0,
    "grams": 1.0,
    "kg": 1000.0,
    "kilogram": 1000.0,
    "oz": 28.35,
    "ounce": 28.35,
    "ounces": 28.35,
    "lb": 453.59,
    "lbs": 453.59,
    "pound": 453.59,
    "tbsp": 15.0,
    "tablespoon": 15.0,
    "tablespoons": 15.0,
    "tsp": 5.0,
    "teaspoon": 5.0,
    "teaspoons": 5.0,
    "cup": 240.0,
    "cups": 240.0,
    "ml": 1.0,
    "l": 1000.0,
    "clove": 5.0,
    "cloves": 5.0,
    "slice": 30.0,
    "slices": 30.0,
    "piece": 50.0,
    "pieces": 50.0,
    "serving": 100.0,
}

# Standard food density database per 100g
DEFAULT_FOOD_DATABASE: Dict[str, Dict[str, float]] = {
    # Proteins
    "chicken breast": {"calories": 165.0, "protein": 31.0, "carbs": 0.0, "fat": 3.6, "fiber": 0.0},
    "chicken": {"calories": 180.0, "protein": 28.0, "carbs": 0.0, "fat": 7.0, "fiber": 0.0},
    "salmon": {"calories": 208.0, "protein": 20.0, "carbs": 0.0, "fat": 13.0, "fiber": 0.0},
    "beef": {"calories": 250.0, "protein": 26.0, "carbs": 0.0, "fat": 15.0, "fiber": 0.0},
    "egg": {"calories": 143.0, "protein": 12.6, "carbs": 0.7, "fat": 9.5, "fiber": 0.0},
    "tofu": {"calories": 76.0, "protein": 8.0, "carbs": 1.9, "fat": 4.8, "fiber": 0.3},
    "pork": {"calories": 242.0, "protein": 27.0, "carbs": 0.0, "fat": 14.0, "fiber": 0.0},
    "shrimp": {"calories": 99.0, "protein": 24.0, "carbs": 0.2, "fat": 0.3, "fiber": 0.0},
    "tuna": {"calories": 130.0, "protein": 28.0, "carbs": 0.0, "fat": 1.0, "fiber": 0.0},
    
    # Carbs / Grains
    "pasta": {"calories": 131.0, "protein": 5.0, "carbs": 25.0, "fat": 1.1, "fiber": 1.8},  # cooked
    "uncooked pasta": {"calories": 371.0, "protein": 13.0, "carbs": 75.0, "fat": 1.5, "fiber": 3.2},
    "spaghetti": {"calories": 131.0, "protein": 5.0, "carbs": 25.0, "fat": 1.1, "fiber": 1.8},
    "rice": {"calories": 130.0, "protein": 2.7, "carbs": 28.0, "fat": 0.3, "fiber": 0.4},
    "brown rice": {"calories": 111.0, "protein": 2.6, "carbs": 23.0, "fat": 0.9, "fiber": 1.8},
    "bread": {"calories": 265.0, "protein": 9.0, "carbs": 49.0, "fat": 3.2, "fiber": 2.7},
    "oats": {"calories": 389.0, "protein": 16.9, "carbs": 66.3, "fat": 6.9, "fiber": 10.6},
    "potato": {"calories": 77.0, "protein": 2.0, "carbs": 17.0, "fat": 0.1, "fiber": 2.2},
    
    # Fats / Oils
    "olive oil": {"calories": 884.0, "protein": 0.0, "carbs": 0.0, "fat": 100.0, "fiber": 0.0},
    "vegetable oil": {"calories": 884.0, "protein": 0.0, "carbs": 0.0, "fat": 100.0, "fiber": 0.0},
    "butter": {"calories": 717.0, "protein": 0.9, "carbs": 0.1, "fat": 81.0, "fiber": 0.0},
    "avocado": {"calories": 160.0, "protein": 2.0, "carbs": 8.5, "fat": 14.7, "fiber": 6.7},
    "parmesan cheese": {"calories": 431.0, "protein": 38.0, "carbs": 4.1, "fat": 29.0, "fiber": 0.0},
    "cheddar cheese": {"calories": 403.0, "protein": 25.0, "carbs": 1.3, "fat": 33.0, "fiber": 0.0},
    "cheese": {"calories": 350.0, "protein": 22.0, "carbs": 2.0, "fat": 28.0, "fiber": 0.0},
    
    # Vegetables / Herbs / Spices
    "garlic": {"calories": 149.0, "protein": 6.4, "carbs": 33.0, "fat": 0.5, "fiber": 2.1},
    "onion": {"calories": 40.0, "protein": 1.1, "carbs": 9.3, "fat": 0.1, "fiber": 1.7},
    "tomato": {"calories": 18.0, "protein": 0.9, "carbs": 3.9, "fat": 0.2, "fiber": 1.2},
    "broccoli": {"calories": 34.0, "protein": 2.8, "carbs": 7.0, "fat": 0.4, "fiber": 2.6},
    "spinach": {"calories": 23.0, "protein": 2.9, "carbs": 3.6, "fat": 0.4, "fiber": 2.2},
    "bell pepper": {"calories": 20.0, "protein": 0.9, "carbs": 4.6, "fat": 0.2, "fiber": 1.7},
    "mushroom": {"calories": 22.0, "protein": 3.1, "carbs": 3.3, "fat": 0.3, "fiber": 1.0},
    "salt": {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0},
    "black pepper": {"calories": 251.0, "protein": 10.4, "carbs": 64.0, "fat": 3.3, "fiber": 25.3},
    "basil": {"calories": 23.0, "protein": 3.2, "carbs": 2.7, "fat": 0.6, "fiber": 1.6},
}

class BaseNutritionProvider(ABC):
    @abstractmethod
    async def get_ingredient_nutrition(self, name: str, quantity: float, unit: str) -> Dict[str, float]:
        """Return dict with calories, protein, carbs, fat, fiber."""
        pass

class InternalDBNutritionProvider(BaseNutritionProvider):
    def __init__(self, custom_db: Optional[Dict[str, Dict[str, float]]] = None):
        self.db = custom_db or DEFAULT_FOOD_DATABASE

    def _find_best_match(self, name: str) -> Optional[Dict[str, float]]:
        clean_name = name.lower().strip()
        
        # 1. Exact match
        if clean_name in self.db:
            return self.db[clean_name]
            
        # 2. Substring match
        for food_key, values in self.db.items():
            if food_key in clean_name or clean_name in food_key:
                return values
                
        # 3. Word token matching
        tokens = clean_name.split()
        for token in tokens:
            if len(token) > 3:
                for food_key, values in self.db.items():
                    if token in food_key:
                        return values
                        
        return None

    async def get_ingredient_nutrition(self, name: str, quantity: float, unit: str) -> Dict[str, float]:
        match = self._find_best_match(name)
        if not match:
            # Fallback default estimate for unknown ingredient
            match = {"calories": 100.0, "protein": 2.0, "carbs": 15.0, "fat": 3.0, "fiber": 1.0}

        # Convert unit to grams
        clean_unit = unit.lower().strip().rstrip("s")
        gram_multiplier = UNIT_TO_GRAMS.get(clean_unit, 1.0)
        if clean_unit not in UNIT_TO_GRAMS and unit.lower().strip() in UNIT_TO_GRAMS:
            gram_multiplier = UNIT_TO_GRAMS[unit.lower().strip()]
            
        total_grams = max(1.0, quantity * gram_multiplier)
        scale = total_grams / 100.0
        
        return {
            "calories": round(match["calories"] * scale, 2),
            "protein": round(match["protein"] * scale, 2),
            "carbs": round(match["carbs"] * scale, 2),
            "fat": round(match["fat"] * scale, 2),
            "fiber": round(match.get("fiber", 0.0) * scale, 2)
        }

class USDANutritionProvider(BaseNutritionProvider):
    def __init__(self, api_key: str = "DEMO_KEY"):
        self.api_key = api_key
        self.base_url = "https://api.nal.usda.gov/fdc/v1"
        self.fallback = InternalDBNutritionProvider()

    async def get_ingredient_nutrition(self, name: str, quantity: float, unit: str) -> Dict[str, float]:
        if not self.api_key or self.api_key == "DEMO_KEY":
            # Direct to internal provider if no production API key
            return await self.fallback.get_ingredient_nutrition(name, quantity, unit)
            
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(
                    f"{self.base_url}/foods/search",
                    params={
                        "api_key": self.api_key,
                        "query": name,
                        "pageSize": 1
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    foods = data.get("foods", [])
                    if foods:
                        food = foods[0]
                        nutrients = food.get("foodNutrients", [])
                        
                        cal, prot, carb, fat, fiber = 0.0, 0.0, 0.0, 0.0, 0.0
                        for n in nutrients:
                            n_name = n.get("nutrientName", "").lower()
                            val = n.get("value", 0.0)
                            if "energy" in n_name or "calorie" in n_name:
                                cal = val
                            elif "protein" in n_name:
                                prot = val
                            elif "carbohydrate" in n_name:
                                carb = val
                            elif "total lipid" in n_name or "fat" in n_name:
                                fat = val
                            elif "fiber" in n_name:
                                fiber = val
                                
                        gram_multiplier = UNIT_TO_GRAMS.get(unit.lower().strip(), 1.0)
                        total_grams = max(1.0, quantity * gram_multiplier)
                        scale = total_grams / 100.0
                        
                        return {
                            "calories": round(cal * scale, 2),
                            "protein": round(prot * scale, 2),
                            "carbs": round(carb * scale, 2),
                            "fat": round(fat * scale, 2),
                            "fiber": round(fiber * scale, 2)
                        }
        except Exception:
            pass
            
        # Fallback if USDA search fails or times out
        return await self.fallback.get_ingredient_nutrition(name, quantity, unit)

class CompositeNutritionProvider(BaseNutritionProvider):
    def __init__(self, usda_key: Optional[str] = None):
        self.internal_provider = InternalDBNutritionProvider()
        self.usda_provider = USDANutritionProvider(api_key=usda_key or settings.USDA_API_KEY)
        self._macros_provider = None

    @property
    def macros_provider(self):
        if self._macros_provider is None:
            from app.services.macros_calculator.provider import MacrosCalculatorNutritionProvider
            self._macros_provider = MacrosCalculatorNutritionProvider()
        return self._macros_provider

    async def get_ingredient_nutrition(self, name: str, quantity: float, unit: str) -> Dict[str, float]:
        # 1. Fast local match check first
        local_match = self.internal_provider._find_best_match(name)
        if local_match:
            return await self.internal_provider.get_ingredient_nutrition(name, quantity, unit)
            
        # 2. Try Macros-Calculator if available
        if settings.MACROS_CALCULATOR_TOKEN:
            try:
                macros_result = await self.macros_provider.get_ingredient_nutrition(name, quantity, unit)
                if macros_result.get("calories", 0) > 0:
                    return macros_result
            except Exception:
                pass

        # 3. USDA / Internal fallback lookup
        return await self.usda_provider.get_ingredient_nutrition(name, quantity, unit)

# Singleton provider
nutrition_provider = CompositeNutritionProvider()

