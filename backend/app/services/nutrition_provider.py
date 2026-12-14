"""
Nutrition Provider — Refactored (Phase 1–5)
============================================
Changes:
- REMOVED: Silent fallback (100 kcal/100g) for unknown ingredients.
- ADDED:   FoodMatchResult schema with match_type, confidence, warnings.
- ADDED:   Integration with extended food database (200+ foods, 14 categories).
- ADDED:   UnitConversionService (MASS / VOLUME / COUNT separation).
- ADDED:   Vague-quantity detection ("to taste", "as needed", "vừa đủ").
- ADDED:   count-to-grams conversion for egg, clove, can, etc.
- KEPT:    Backward-compatible `get_ingredient_nutrition()` on all provider classes
           (returns dict), so existing callers (macros provider, USDA) still work.
- ADDED:   `find_food_match()` method on InternalDBNutritionProvider that returns
           FoodMatchResult for callers that want full metadata.
- ADDED:   COOKING_ABSORPTION_FACTOR — realistic absorption rates for cooking
           ingredients (oil, water, broth…) that are not fully consumed by the dish.

NO DEFAULT VALUES are assigned when a food is not found.
Callers must handle the NO_MATCH case explicitly.
"""

import logging
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Tuple
import httpx

from app.core.config import settings
from app.schemas.food_match import (
    FoodMatchResult, NutritionValues, IngredientNutritionResult
)
from app.data.food_database_extended import (
    FOOD_DATABASE_EXTENDED, FOOD_LOOKUP, get_nutrition_per_100g, COUNT_TO_GRAMS
)

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────
# SECTION 1: UNIT CONVERSION SERVICE
# ─────────────────────────────────────────────────────────────────────

# MASS units → grams (exact)
MASS_UNITS: Dict[str, float] = {
    "g":         1.0,
    "gram":      1.0,
    "grams":     1.0,
    "gr":        1.0,
    "gam":       1.0,     # Vietnamese: gam
    "kg":        1000.0,
    "kilogram":  1000.0,
    "kí":        1000.0,  # Vietnamese: kí
    "ki":        1000.0,
    "ký":        1000.0,  # Vietnamese: ký
    "ky":        1000.0,
    "lạng":      100.0,   # Vietnamese: 1 lạng = 100g
    "lang":      100.0,
    "oz":        28.35,
    "ounce":     28.35,
    "ounces":    28.35,
    "lb":        453.59,
    "lbs":       453.59,
    "pound":     453.59,
    "pounds":    453.59,
}

# VOLUME units → milliliters (then density needed for ml → g)
VOLUME_UNITS_TO_ML: Dict[str, float] = {
    "ml":             1.0,
    "milliliter":     1.0,
    "milliliters":    1.0,
    "l":              1000.0,
    "liter":          1000.0,
    "liters":         1000.0,
    "litre":          1000.0,
    "litres":         1000.0,
    "lít":            1000.0,  # Vietnamese: lít
    "lit":            1000.0,
    "tbsp":           15.0,
    "tablespoon":     15.0,
    "tablespoons":    15.0,
    "muỗng canh":     15.0,    # Vietnamese: muỗng canh = tbsp (15ml)
    "muong canh":     15.0,
    "thìa canh":      15.0,    # Vietnamese: thìa canh = tbsp (15ml)
    "thia canh":      15.0,
    "muỗng ăn":       15.0,
    "muong an":       15.0,
    "muỗng":          15.0,    # Vietnamese: muỗng chung mặc định 15ml
    "muong":          15.0,
    "thìa":           15.0,
    "thia":           15.0,
    "tsp":            5.0,
    "teaspoon":       5.0,
    "teaspoons":      5.0,
    "muỗng cà phê":   5.0,     # Vietnamese: muỗng cà phê = tsp (5ml)
    "muong ca phe":   5.0,
    "muỗng cafe":     5.0,
    "muong cafe":     5.0,
    "thìa cà phê":    5.0,
    "thia ca phe":    5.0,
    "thìa cafe":      5.0,
    "thia cafe":      5.0,
    "cup":            240.0,
    "cups":           240.0,
    "chén":           240.0,   # Vietnamese: chén = cup
    "bát":            250.0,   # Vietnamese: bát = bowl (~250ml)
    "ly":             240.0,   # Vietnamese: ly = glass (~240ml)
    "cốc":            240.0,   # Vietnamese: cốc = cup (~240ml)
    "coc":            240.0,
    "fl oz":          29.57,
}

# Category-specific density approximations (g/ml) for volume → mass conversion
# These are approximate averages; exact density varies by food variety/brand.
CATEGORY_DENSITY: Dict[str, float] = {
    "oils_fats":          0.92,   # oils are lighter than water
    "sauces_condiments":  1.08,   # denser than water (sugar/salt content)
    "dairy":              1.03,   # milk, cream ~ slightly denser than water
    "flour_baking_flour": 0.55,   # flour is much less dense (120g/cup, not 240g)
    "flour_baking_sugar": 0.85,   # sugar ~170g/cup
    "beverages":          1.00,   # mostly water
    "default":            1.00,   # water-equivalent for unknown categories
}

# Specific density overrides per food item (canonical name → g/ml)
FOOD_SPECIFIC_DENSITY: Dict[str, float] = {
    "all-purpose flour":  0.53,   # 1 cup flour ≈ 128g, not 240g
    "flour":              0.53,
    "bột mì":             0.53,
    "sugar":              0.845,  # 1 cup sugar ≈ 200g
    "brown sugar":        0.845,
    "cocoa powder":       0.48,
    "breadcrumbs":        0.42,
    "oats":               0.34,
    "olive oil":          0.91,
    "vegetable oil":      0.92,
    "butter":             0.91,
    "honey":              1.42,
    "milk":               1.03,
    "heavy cream":        0.99,
    "coconut milk":       0.96,
    "water":              1.00,
    "nước lọc":           1.00,
    "soy sauce":          1.17,
    "fish sauce":         1.18,
    "nước mắm":           1.18,
    "dầu hào":            1.15,
    "oyster sauce":       1.15,
    "vinegar":            1.01,
    # Grains (cooked): much denser than water per cup due to starch swelling
    "rice":               0.775,  # 1 cup cooked rice ≈ 186g (USDA: ~185-195g)
    "raw rice":           0.85,   # 1 cup dry rice ≈ 200g
    "brown rice":         0.775,
    "pasta":              0.70,   # 1 cup cooked pasta ≈ 168g
    "dry pasta":          0.55,
    "oats":               0.34,   # 1 cup dry oats ≈ 81g
    "quinoa":             0.75,   # 1 cup cooked quinoa ≈ 180g
    "apple":              0.46,   # 1 cup sliced apple ≈ 110g
    "carrot":             0.54,   # 1 cup sliced carrot ≈ 128g
    "onion":              0.67,   # 1 cup chopped onion ≈ 160g
    "chicken":            0.58,   # 1 cup cubed cooked chicken ≈ 140g
    "chicken breast":     0.58,
    "peas":               0.6,    # 1 cup frozen peas ≈ 145g
    "sweetcorn":          0.6,
    "corn":               0.6,
    "potato":             0.63,   # 1 cup diced potato ≈ 150g
    "cheddar cheese":     0.47,   # 1 cup shredded cheddar ≈ 113g
    "mozzarella":         0.47,
    "parmesan cheese":    0.42,
    "raisins":            0.61,
    "uncooked white rice": 0.78,  # 1 cup dry rice ≈ 185g
    "self-raising flour": 0.53,
    "caster sugar":       0.84,
}

# ─────────────────────────────────────────────────────────────────────
# COOKING ABSORPTION FACTOR
# ─────────────────────────────────────────────────────────────────────
# Many recipes list the TOTAL amount of a cooking medium (oil, water,
# stock…) used in the process, but only a fraction is actually absorbed
# into the food and consumed.  Using 100 % of the listed quantity would
# grossly overcount calories (e.g. 400 ml frying oil → 3,500 kcal).
#
# Factors below are evidence-based estimates from food science literature
# and USDA cooking-yield data.  They are intentionally conservative
# (i.e. slightly higher than the lab minimum) to avoid underreporting.
#
# How the factor is applied:
#   effective_grams = raw_grams × absorption_factor
#
# Keys are lowercase canonical food names as they appear in FOOD_LOOKUP /
# FOOD_SPECIFIC_DENSITY.  Matching uses substring lookup so "dầu ăn",
# "dầu thực vật", "dầu olive", "vegetable oil", "olive oil" all resolve
# to the "oil" entry.  More specific keys take priority over generic ones.
# ─────────────────────────────────────────────────────────────────────

COOKING_ABSORPTION_FACTOR: Dict[str, float] = {
    # ── Frying / sautéing oils ───────────────────────────────────────
    # Deep-frying: food absorbs ~8–25 % of oil depending on coating and
    # surface area; battered/breaded items absorb the most (~20–25 %).
    # Pan-frying / stir-frying: ~10–15 % absorbed.
    # Using 0.15 (15 %) as a reasonable default for mixed Vietnamese
    # home-cooking styles.
    "vegetable oil":    0.15,
    "olive oil":        0.15,
    "cooking oil":      0.15,
    "palm oil":         0.15,
    "coconut oil":      0.15,
    "canola oil":       0.15,
    "sunflower oil":    0.15,
    "peanut oil":       0.15,
    "dầu ăn":           0.15,   # generic cooking oil
    "dầu thực vật":     0.15,
    "dầu chiên":        0.15,
    "dầu dừa":          0.15,
    "dầu olive":        0.15,
    "dầu ô liu":        0.15,
    "dầu mè":           0.20,   # sesame oil is often added as finishing oil → more absorbed
    "sesame oil":       0.20,
    "butter":           0.25,   # butter in sauté: more of it stays vs deep-fry oil
    "bơ lạt":           0.25,
    "bơ thực vật":      0.25,
    "lard":             0.15,
    "mỡ heo":           0.15,
    "mỡ lợn":           0.15,

    # ── Cooking water / liquid ───────────────────────────────────────
    # Water used for boiling, steaming, or blanching is NOT consumed.
    # Some liquid is absorbed by starchy ingredients (pasta, rice) but
    # this is already baked into the per-100g cooked values in the DB.
    "water":            0.05,   # ~5 % absorbed surface moisture / steam
    "nước":             0.05,
    "nước lọc":         0.05,
    "nước sôi":         0.05,
    "nước lạnh":        0.05,
    "nước ấm":          0.05,

    # ── Stocks / broths ─────────────────────────────────────────────
    # Braising / soup base: ingredients absorb 10–30 % of the broth;
    # the rest is either served as soup (accounted for separately) or
    # discarded.  Using 0.30 for dishes where broth is drunk (pho, canh).
    "chicken broth":    0.30,
    "beef broth":       0.30,
    "beef pho broth":   0.30,
    "vegetable broth":  0.30,
    "chicken stock":    0.30,
    "beef stock":       0.30,
    "nước dùng":        0.30,
    "nước hầm":         0.30,
    "nước lèo":         0.30,

    # ── Marinating / seasoning sauces ────────────────────────────────
    # Part of marinade/glaze stays in the pan or bowl.
    "soy sauce":        0.40,   # soy sauce in stir-fry: used in small qty, mostly absorbed
    "xì dầu":           0.40,
    "nước tương":       0.40,
    "fish sauce":       0.60,   # nước mắm used as seasoning: largely retained in dish
    "nước mắm":         0.60,
    "oyster sauce":     0.70,   # dầu hào: thick sauce, mostly stays in dish
    "dầu hào":          0.70,
    "hoisin sauce":     0.70,
}

# Exact-only keys that could collide as substrings of other foods
# (e.g. "water spinach", "peanut butter", "avocado/quả bơ").
_ABSORPTION_EXACT_ONLY = {"water", "butter", "bơ", "nước"}

# Word-boundary regex patterns for unambiguous multi-word / specific keys,
# sorted longest-first so more specific keys win.
_ABSORPTION_PATTERNS = [
    (
        key,
        re.compile(r"(?<!\w)" + re.escape(key) + r"(?!\w)", re.IGNORECASE),
        COOKING_ABSORPTION_FACTOR[key],
    )
    for key in sorted(COOKING_ABSORPTION_FACTOR.keys(), key=len, reverse=True)
    if key not in _ABSORPTION_EXACT_ONLY
]


def get_cooking_absorption_factor(food_name: str, matched_food_name: Optional[str] = None) -> float:
    """
    Return the cooking absorption factor for a food item (0–1).
    1.0 = fully consumed (default for all solid ingredients).
    <1.0 = only this fraction of the listed quantity is absorbed.

    Checks exact canonical name first (prevents false positives like
    "water spinach" or "peanut butter"), then word-boundary matches on
    unambiguous cooking-medium terms.
    """
    candidates = []
    if matched_food_name:
        candidates.append(matched_food_name.lower().strip())
    if food_name:
        candidates.append(food_name.lower().strip())

    # 1. Exact match against canonical or raw name
    for cand in candidates:
        if cand in COOKING_ABSORPTION_FACTOR:
            return COOKING_ABSORPTION_FACTOR[cand]

    # 2. If canonical food is a known solid food (e.g. "water spinach", "peanut butter"),
    #    never let raw-name substring matching downgrade it.
    if matched_food_name:
        m_lower = matched_food_name.lower().strip()
        for _, pattern, factor in _ABSORPTION_PATTERNS:
            if pattern.search(m_lower):
                return factor
        return 1.0

    # 3. Fallback when no canonical match name is supplied: word-boundary match on raw name
    for cand in candidates:
        for _, pattern, factor in _ABSORPTION_PATTERNS:
            if pattern.search(cand):
                return factor
    return 1.0  # default: ingredient is fully consumed


# COUNT units that map directly to count-of-food-items
COUNT_UNIT_KEYWORDS: set = {
    "clove", "cloves", "clove of garlic",
    "tép", "tep", "tép tỏi",
    "củ", "cu", "củ hành",
    "cây", "cay", "cây sả",
    "quả", "qua", "trái", "trai",
    "egg", "eggs",
    "quail egg", "quail eggs",
    "slice", "slices",
    "lát", "lat", "miếng", "mieng", "khúc", "khuc",
    "can", "cans", "tin", "tins",
    "piece", "pieces",
    "banana", "apple", "mango", "cam", "orange", "lemon", "chanh",
    "pinch", "pinches", "nhúm", "chút", "ít",
    "drop", "drops",
    "knob", "handful", "bunch", "sprig", "dash", "splash", "drizzle", "thumb-sized piece",
}

GENERIC_COUNT_UNITS: set = {"quả", "qua", "trái", "trai", "cái", "con", "piece", "pieces", "serving"}

# Vietnamese vague quantity patterns — these mean "unspecified amount"
VAGUE_QUANTITY_PATTERNS = [
    r"\bto taste\b",
    r"\bas needed\b",
    r"\bas required\b",
    r"\boptional\b",
    r"\bvừa đủ\b",
    r"\bvừa phải\b",
    r"\bmột ít\b",
    r"\bít\b",
    r"\ba little\b",
    r"\bsome\b",
    r"\bfor garnish\b",
    r"\bto serve\b",
    r"\bfor serving\b",
    r"\bfor taste\b",
]
VAGUE_PATTERN_COMPILED = re.compile(
    "|".join(VAGUE_QUANTITY_PATTERNS),
    re.IGNORECASE
)


def _singular(word: str) -> str:
    """Rough English singular, enough for ingredient names ("tomatoes" -> "tomato")."""
    if not word.isascii() or len(word) <= 3:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("oes", "ches", "shes", "xes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us")):
        return word[:-1]
    return word


def _normalise(text: str) -> str:
    words = re.findall(r"[^\W_]+(?:[-'][^\W_]+)*", text.lower())
    return " ".join(_singular(w) for w in words)


# Normalised name/alias -> food. Built from FOOD_LOOKUP so the first table entry wins.
_NORM_LOOKUP: Dict[str, Dict[str, Any]] = {}
for _term, _food in FOOD_LOOKUP.items():
    _NORM_LOOKUP.setdefault(_normalise(_term), _food)


class UnitConversionService:
    """
    Convert ingredient quantity + unit into grams.

    Returns (grams: Optional[float], quantity_status: str, notes: str)
    quantity_status: "ok" | "vague" | "unit_unknown" | "estimated"
    """

    @staticmethod
    def is_vague(raw_text: str) -> bool:
        """Check whether the ingredient text represents a vague quantity."""
        return bool(VAGUE_PATTERN_COMPILED.search(raw_text))

    @staticmethod
    def get_food_density(food_name: str, food_category: Optional[str]) -> float:
        """
        Return density (g/ml) for a food.
        Priority: food-specific override > category default > 1.0
        """
        name_lower = food_name.lower().strip() if food_name else ""
        if name_lower in FOOD_SPECIFIC_DENSITY:
            return FOOD_SPECIFIC_DENSITY[name_lower]
        if food_category == "oils_fats":
            return CATEGORY_DENSITY["oils_fats"]
        if food_category == "sauces_condiments":
            return CATEGORY_DENSITY["sauces_condiments"]
        if food_category == "dairy":
            return CATEGORY_DENSITY["dairy"]
        return CATEGORY_DENSITY["default"]

    @staticmethod
    def convert(
        quantity: Optional[float],
        unit: str,
        food_name: str = "",
        food_category: Optional[str] = None,
        raw_text: str = ""
    ) -> Tuple[Optional[float], str, str]:
        """
        Convert (quantity, unit, food_name) → (grams, quantity_status, notes).

        Returns:
            grams:           Estimated grams, or None if cannot determine.
            quantity_status: 'ok' | 'vague' | 'unit_unknown' | 'estimated'
            notes:           Explanation string for audit log.
        """
        # Step 0: Vague check on raw text
        if raw_text and UnitConversionService.is_vague(raw_text):
            return None, "vague", f"Vague quantity detected in: '{raw_text}'"

        # Step 0b: No quantity provided
        if quantity is None:
            return None, "vague", "Quantity is None (vague or not parseable)"

        unit_lower = unit.lower().strip()
        unit_lower_no_s = unit_lower.rstrip("s")

        # Step 1: MASS units — direct conversion
        for key, factor in MASS_UNITS.items():
            if unit_lower == key or unit_lower_no_s == key:
                grams = round(quantity * factor, 3)
                return grams, "ok", f"{quantity} {unit} = {grams}g (mass unit)"

        # Step 2: VOLUME units — convert to ml, then to grams using density
        for key, ml_factor in VOLUME_UNITS_TO_ML.items():
            if unit_lower == key or unit_lower_no_s == key:
                ml = quantity * ml_factor
                density = UnitConversionService.get_food_density(food_name, food_category)
                grams = round(ml * density, 3)
                notes = f"{quantity} {unit} → {ml:.1f}ml × density {density} g/ml = {grams:.1f}g"
                return grams, "ok" if density != 1.0 or food_name == "" else "estimated", notes

        # Step 3: COUNT units — look up in COUNT_TO_GRAMS table
        count_key = None
        # "10 trái trứng", "10 quả ớt": a generic "fruit/piece" unit says nothing about
        # size, so the food's own item weight (egg 50 g, chilli 5 g) wins over "quả ≈ 100 g".
        food_key = (food_name or "").lower().strip()
        if unit_lower in GENERIC_COUNT_UNITS and food_key in COUNT_TO_GRAMS:
            count_key = food_key
        elif unit_lower in COUNT_UNIT_KEYWORDS:
            count_key = unit_lower
        elif unit_lower_no_s in COUNT_UNIT_KEYWORDS:
            count_key = unit_lower_no_s

        # Also try food name as count unit (e.g., "2 eggs" parsed as quantity=2, unit="egg")
        food_lower = food_name.lower().strip()
        if count_key is None and food_lower in COUNT_TO_GRAMS:
            count_key = food_lower
        if count_key is None and food_lower.rstrip("s") in COUNT_TO_GRAMS:
            count_key = food_lower.rstrip("s")

        # Normalize count_key to the form that exists in COUNT_TO_GRAMS
        # (handles plural "eggs" → "egg", "cloves" → "clove", etc.)
        if count_key is not None and count_key not in COUNT_TO_GRAMS:
            singular = count_key.rstrip("s")
            if singular in COUNT_TO_GRAMS:
                count_key = singular

        if count_key and count_key in COUNT_TO_GRAMS:
            default_g = COUNT_TO_GRAMS[count_key]["default_g"]
            grams = round(quantity * default_g, 3)
            notes = (
                f"{quantity} x '{count_key}' approx {default_g}g each = {grams:.1f}g "
                f"({COUNT_TO_GRAMS[count_key]['notes']})"
            )
            return grams, "estimated", notes

        # Step 4: Unknown unit
        return None, "unit_unknown", f"Unrecognized unit '{unit}' for '{food_name}'"



# ─────────────────────────────────────────────────────────────────────
# SECTION 2: BASE PROVIDER INTERFACE
# ─────────────────────────────────────────────────────────────────────

class BaseNutritionProvider(ABC):
    @abstractmethod
    async def get_ingredient_nutrition(
        self, name: str, quantity: float, unit: str
    ) -> Dict[str, float]:
        """
        Return dict with calories, protein, carbs, fat, fiber.
        IMPORTANT: If data is unavailable or uncertain, callers must handle
        None or zero values explicitly — do NOT substitute arbitrary defaults.
        """
        pass


# ─────────────────────────────────────────────────────────────────────
# SECTION 3: INTERNAL DB PROVIDER (Extended 200+ foods)
# ─────────────────────────────────────────────────────────────────────

class InternalDBNutritionProvider(BaseNutritionProvider):
    """
    Internal database nutrition provider using the extended 200+ food database.
    All matches return a FoodMatchResult with full metadata.
    NO silent fallback. NO default values for unknown foods.
    """

    @staticmethod
    def _match_result(name: str, food: Dict, match_type: str, confidence: float,
                      warnings: List[str]) -> FoodMatchResult:
        if food.get("source") == "Internal":
            warnings.append(f"Nguồn dữ liệu '{food['name']}' là ước tính nội bộ.")
        return FoodMatchResult(
            input_name=name,
            matched_food_name=food["name"],
            matched_food_id=food.get("id"),
            match_type=match_type,
            confidence=confidence,
            nutrition_per_100g=NutritionValues(
                calories_per_100g=food["calories_per_100g"],
                protein_per_100g=food["protein_per_100g"],
                carbs_per_100g=food["carbs_per_100g"],
                fat_per_100g=food["fat_per_100g"],
                fiber_per_100g=food.get("fiber_per_100g", 0.0),
            ),
            nutrition_source="Internal_DB_Extended",
            food_category=food.get("category"),
            warnings=warnings,
        )

    def find_food_match(self, name: str) -> FoodMatchResult:
        """
        Find the best match for a food name in the extended database.
        Returns FoodMatchResult with match_type, confidence, and nutrition data.

        Match priority:
        1. EXACT match (confidence 0.95)
        2. ALIAS match (confidence 0.90)
        3. SUBSTRING match (confidence 0.70)
        4. APPROXIMATE token match (confidence 0.50)
        5. NO_MATCH (confidence 0.0)
        """
        clean_name = name.lower().strip()
        warnings = []

        # ── Level 1: Exact match in FOOD_LOOKUP (includes aliases) ──
        if clean_name in FOOD_LOOKUP:
            food = FOOD_LOOKUP[clean_name]
            nut = NutritionValues(
                calories_per_100g=food["calories_per_100g"],
                protein_per_100g=food["protein_per_100g"],
                carbs_per_100g=food["carbs_per_100g"],
                fat_per_100g=food["fat_per_100g"],
                fiber_per_100g=food.get("fiber_per_100g", 0.0),
            )
            # Distinguish EXACT vs ALIAS
            is_exact = clean_name == food["name"].lower()
            match_type = "EXACT" if is_exact else "ALIAS"
            confidence = 0.95 if is_exact else 0.90

            if food.get("source") == "Internal":
                warnings.append(
                    f"Dữ liệu dinh dưỡng của '{food['name']}' là ước tính nội bộ "
                    f"(không phải từ USDA). Kết quả có thể không chính xác tuyệt đối."
                )

            return FoodMatchResult(
                input_name=name,
                matched_food_name=food["name"],
                matched_food_id=food.get("id"),
                match_type=match_type,
                confidence=confidence,
                nutrition_per_100g=nut,
                nutrition_source="Internal_DB_Extended",
                food_category=food.get("category"),
                warnings=warnings,
            )

        # ── Level 1b: plural / whole-word match, longest food term wins ──
        # "chicken stock" must be stock, not chicken; "frozen peas" peas, not chickpeas.
        norm_input = _normalise(clean_name)
        if norm_input in _NORM_LOOKUP:
            food = _NORM_LOOKUP[norm_input]
            return self._match_result(name, food, "ALIAS", 0.90, warnings)
        best_term, best_food = "", None
        padded = f" {norm_input} "
        for term, food in _NORM_LOOKUP.items():
            if len(term) > len(best_term) and f" {term} " in padded:
                best_term, best_food = term, food
        if best_food is not None:
            warnings.append(
                f"Nguyên liệu '{name}' được khớp với '{best_food['name']}' theo cụm từ '{best_term}'."
            )
            return self._match_result(name, best_food, "SUBSTRING", 0.80, warnings)

        # ── Level 2: Substring match against all names + aliases ──
        best_substring: Optional[Dict] = None
        for food in FOOD_DATABASE_EXTENDED:
            food_name_lower = food["name"].lower()
            all_terms = [food_name_lower] + [a.lower() for a in food.get("aliases", [])]
            for term in all_terms:
                if term in clean_name or clean_name in term:
                    best_substring = food
                    break
            if best_substring:
                break

        if best_substring:
            nut = NutritionValues(
                calories_per_100g=best_substring["calories_per_100g"],
                protein_per_100g=best_substring["protein_per_100g"],
                carbs_per_100g=best_substring["carbs_per_100g"],
                fat_per_100g=best_substring["fat_per_100g"],
                fiber_per_100g=best_substring.get("fiber_per_100g", 0.0),
            )
            warnings.append(
                f"Nguyên liệu '{name}' được khớp gần đúng với '{best_substring['name']}' "
                f"(substring match). Giá trị dinh dưỡng có thể không chính xác hoàn toàn."
            )
            if best_substring.get("source") == "Internal":
                warnings.append(
                    f"Nguồn dữ liệu '{best_substring['name']}' là ước tính nội bộ."
                )
            return FoodMatchResult(
                input_name=name,
                matched_food_name=best_substring["name"],
                matched_food_id=best_substring.get("id"),
                match_type="SUBSTRING",
                confidence=0.70,
                nutrition_per_100g=nut,
                nutrition_source="Internal_DB_Extended",
                food_category=best_substring.get("category"),
                warnings=warnings,
            )

        # ── Level 3: Token-based approximate match ──
        tokens = [t for t in re.split(r"[\s,]+", clean_name) if len(t) > 3]
        best_approx: Optional[Dict] = None
        best_token: str = ""
        for token in tokens:
            for food in FOOD_DATABASE_EXTENDED:
                food_name_lower = food["name"].lower()
                all_terms = [food_name_lower] + [a.lower() for a in food.get("aliases", [])]
                if any(token in term for term in all_terms):
                    best_approx = food
                    best_token = token
                    break
            if best_approx:
                break

        if best_approx:
            nut = NutritionValues(
                calories_per_100g=best_approx["calories_per_100g"],
                protein_per_100g=best_approx["protein_per_100g"],
                carbs_per_100g=best_approx["carbs_per_100g"],
                fat_per_100g=best_approx["fat_per_100g"],
                fiber_per_100g=best_approx.get("fiber_per_100g", 0.0),
            )
            warnings.append(
                f"Nguyên liệu '{name}' được khớp xấp xỉ qua từ khóa '{best_token}' "
                f"với '{best_approx['name']}'. Độ tin cậy thấp (APPROXIMATE match). "
                f"Kiểm tra lại nguyên liệu này."
            )
            return FoodMatchResult(
                input_name=name,
                matched_food_name=best_approx["name"],
                matched_food_id=best_approx.get("id"),
                match_type="APPROXIMATE",
                confidence=0.50,
                nutrition_per_100g=nut,
                nutrition_source="Internal_DB_Extended",
                food_category=best_approx.get("category"),
                warnings=warnings,
            )

        # ── Level 4: NO_MATCH — do NOT assign fallback values ──
        logger.warning(
            f"[NutritionProvider] NO_MATCH for ingredient: '{name}'. "
            f"No nutrition data will be used for this ingredient."
        )
        return FoodMatchResult(
            input_name=name,
            matched_food_name=None,
            matched_food_id=None,
            match_type="NO_MATCH",
            confidence=0.0,
            nutrition_per_100g=None,
            nutrition_source="None",
            food_category=None,
            warnings=[
                f"Không tìm thấy dữ liệu dinh dưỡng cho nguyên liệu '{name}' "
                f"trong cơ sở dữ liệu. Nguyên liệu này KHÔNG được tính vào tổng dinh dưỡng. "
                f"Kết quả sẽ THẤP HƠN thực tế nếu nguyên liệu này có đóng góp calo đáng kể."
            ],
        )

    async def get_ingredient_nutrition(
        self, name: str, quantity: float, unit: str
    ) -> Dict[str, float]:
        """
        Backward-compatible method: returns dict {calories, protein, carbs, fat, fiber}.
        Returns all-zeros if NO_MATCH (no silent fallback).
        Use find_food_match() for full metadata.

        Applies COOKING_ABSORPTION_FACTOR for cooking mediums (oil, water, broth…)
        so that only the fraction actually consumed by the dish is counted.
        """
        match = self.find_food_match(name)
        if not match.has_nutrition:
            # NO_MATCH: return zeros (caller must check warnings separately)
            return {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}

        grams, _, _ = UnitConversionService.convert(
            quantity=quantity,
            unit=unit,
            food_name=match.matched_food_name or name,
            food_category=match.food_category,
        )

        if grams is None or grams <= 0:
            # Cannot determine weight
            return {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}

        # Apply cooking absorption factor — only a portion of cooking mediums
        # (frying oil, boiling water, broth) is actually absorbed and consumed.
        absorption = get_cooking_absorption_factor(name, match.matched_food_name)
        effective_grams = grams * absorption

        nut = match.nutrition_per_100g
        scale = effective_grams / 100.0
        return {
            "calories": round(nut.calories_per_100g * scale, 2),
            "protein":  round(nut.protein_per_100g * scale, 2),
            "carbs":    round(nut.carbs_per_100g * scale, 2),
            "fat":      round(nut.fat_per_100g * scale, 2),
            "fiber":    round(nut.fiber_per_100g * scale, 2),
        }


# ─────────────────────────────────────────────────────────────────────
# SECTION 4: USDA PROVIDER (with extended DB fallback, no 100kcal fallback)
# ─────────────────────────────────────────────────────────────────────

class USDANutritionProvider(BaseNutritionProvider):
    def __init__(self, api_key: str = "DEMO_KEY"):
        self.api_key = api_key
        self.base_url = "https://api.nal.usda.gov/fdc/v1"
        self.fallback = InternalDBNutritionProvider()

    async def get_ingredient_nutrition(
        self, name: str, quantity: float, unit: str
    ) -> Dict[str, float]:
        if not self.api_key or self.api_key == "DEMO_KEY":
            return await self.fallback.get_ingredient_nutrition(name, quantity, unit)

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                res = await client.get(
                    f"{self.base_url}/foods/search",
                    params={"api_key": self.api_key, "query": name, "pageSize": 1}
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
                            val = n.get("value", 0.0) or 0.0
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

                        # Use matched food name for density lookup
                        matched_name = food.get("description", name)
                        grams, _, _ = UnitConversionService.convert(
                            quantity=quantity,
                            unit=unit,
                            food_name=matched_name,
                        )

                        if grams is None or grams <= 0:
                            grams = max(1.0, quantity)  # bare minimum estimate

                        absorption = get_cooking_absorption_factor(name, matched_name)
                        scale = (grams * absorption) / 100.0
                        return {
                            "calories": round(cal * scale, 2),
                            "protein":  round(prot * scale, 2),
                            "carbs":    round(carb * scale, 2),
                            "fat":      round(fat * scale, 2),
                            "fiber":    round(fiber * scale, 2),
                        }
        except Exception as e:
            logger.warning(f"[USDA] Lookup failed for '{name}': {e}")

        # Fallback to extended internal DB (NOT to 100kcal default)
        return await self.fallback.get_ingredient_nutrition(name, quantity, unit)


# ─────────────────────────────────────────────────────────────────────
# SECTION 5: COMPOSITE PROVIDER
# ─────────────────────────────────────────────────────────────────────

class CompositeNutritionProvider(BaseNutritionProvider):
    """
    Priority order:
    1. Extended internal DB (fast, local, 200+ foods)
    2. Macros-Calculator API (if token available)
    3. USDA API (if production key available)
    4. Extended internal DB again as second-chance (already tried, returns zeros for NO_MATCH)

    NO DEFAULT 100-kcal FALLBACK.
    """

    def __init__(self, usda_key: Optional[str] = None):
        self.internal_provider = InternalDBNutritionProvider()
        self.usda_provider = USDANutritionProvider(
            api_key=usda_key or settings.USDA_API_KEY
        )
        self._macros_provider = None

    @property
    def macros_provider(self):
        if self._macros_provider is None:
            from app.services.macros_calculator.provider import MacrosCalculatorNutritionProvider
            self._macros_provider = MacrosCalculatorNutritionProvider()
        return self._macros_provider

    async def get_ingredient_nutrition(
        self, name: str, quantity: float, unit: str
    ) -> Dict[str, float]:
        # 1. Try extended internal DB first
        match = self.internal_provider.find_food_match(name)
        if match.is_matched and match.confidence >= 0.70:
            return await self.internal_provider.get_ingredient_nutrition(name, quantity, unit)

        # 2. Try Macros-Calculator API (if configured)
        if settings.MACROS_CALCULATOR_TOKEN:
            try:
                macros_result = await self.macros_provider.get_ingredient_nutrition(
                    name, quantity, unit
                )
                if macros_result.get("calories", 0) > 0:
                    return macros_result
            except Exception as e:
                logger.debug(f"[Macros] Skipped ({e})")

        # 3. Try USDA API (if production key)
        usda_result = await self.usda_provider.get_ingredient_nutrition(name, quantity, unit)
        if usda_result.get("calories", 0) > 0:
            return usda_result

        # 4. Accept low-confidence internal match (APPROXIMATE) rather than zeroing
        if match.is_matched:
            return await self.internal_provider.get_ingredient_nutrition(name, quantity, unit)

        # 5. NO_MATCH: return zeros — caller handles warnings separately
        logger.warning(
            f"[CompositeProvider] All providers failed for '{name}'. "
            f"Returning zeros. This ingredient will be excluded from totals."
        )
        return {"calories": 0.0, "protein": 0.0, "carbs": 0.0, "fat": 0.0, "fiber": 0.0}

    def find_food_match(self, name: str) -> FoodMatchResult:
        """Expose internal DB match result for use in the analyze endpoint."""
        return self.internal_provider.find_food_match(name)


# ─────────────────────────────────────────────────────────────────────
# Singleton provider instance
# ─────────────────────────────────────────────────────────────────────
nutrition_provider = CompositeNutritionProvider()
