"""
FoodMatchResult and related schemas.
Every food lookup now returns a typed result with match metadata,
so callers can make informed decisions (skip, warn, use with caveat).

Match types (in decreasing reliability order):
- EXACT:       Canonical name matches exactly.
- ALIAS:       Name matched an alias entry.
- SUBSTRING:   Input name is a substring of a DB key, or vice-versa.
- APPROXIMATE: Token-level partial match; lower confidence.
- NO_MATCH:    No match found. Nutrition will be None.

IMPORTANT: NO_MATCH records must NOT be assigned a default fallback value.
The calling code is responsible for surfacing the warning to users.
"""

from typing import Optional, Dict, List, Literal
from pydantic import BaseModel


MatchType = Literal["EXACT", "ALIAS", "SUBSTRING", "APPROXIMATE", "NO_MATCH"]
NutritionSource = Literal["Internal_DB_Extended", "Internal_DB_Legacy", "USDA_API", "Macros_Calculator", "None"]


class NutritionValues(BaseModel):
    """Nutrition values per 100g of food."""
    calories_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    fiber_per_100g: float = 0.0


class FoodMatchResult(BaseModel):
    """
    The result of a food lookup in the nutrition database.

    Fields:
    - input_name:         The original ingredient name as received.
    - matched_food_name:  The canonical food name found in DB (None if NO_MATCH).
    - matched_food_id:    The food ID (None if NO_MATCH).
    - match_type:         EXACT / ALIAS / SUBSTRING / APPROXIMATE / NO_MATCH.
    - confidence:         Confidence score 0.0–1.0. Use thresholds:
                            EXACT:       0.95
                            ALIAS:       0.90
                            SUBSTRING:   0.70
                            APPROXIMATE: 0.50
                            NO_MATCH:    0.0
    - nutrition_per_100g: Per-100g nutrition (None if NO_MATCH).
    - nutrition_source:   Which data source provided the nutrition.
    - food_category:      Category string from the extended DB (e.g. "meat", "dairy").
    - warnings:           List of human-readable warning messages.
    """
    input_name: str
    matched_food_name: Optional[str] = None
    matched_food_id: Optional[str] = None
    match_type: MatchType
    confidence: float  # 0.0 to 1.0
    nutrition_per_100g: Optional[NutritionValues] = None
    nutrition_source: NutritionSource = "None"
    food_category: Optional[str] = None
    warnings: List[str] = []

    @property
    def is_matched(self) -> bool:
        return self.match_type != "NO_MATCH"

    @property
    def has_nutrition(self) -> bool:
        return self.nutrition_per_100g is not None

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.70

    @property
    def is_low_confidence(self) -> bool:
        return self.confidence < 0.50


class IngredientNutritionResult(BaseModel):
    """
    Full result for one ingredient: match + computed total nutrition.
    quantity_grams is the estimated gram weight used in the calculation.
    If quantity_status is 'vague' or 'unit_unknown', computed nutrition
    should be treated as unreliable.
    """
    # Ingredient input
    ingredient_name: str
    quantity_raw: Optional[float]        # Parsed quantity from text (None if vague)
    unit_raw: str                         # Original unit string
    quantity_grams: Optional[float]       # Computed gram weight (None if cannot be determined)
    quantity_status: Literal[
        "ok",           # quantity and unit are unambiguous
        "vague",        # ingredient uses "to taste", "as needed", etc.
        "unit_unknown", # unit not recognized and no count conversion available
        "estimated"     # some assumption was made (e.g., count conversion)
    ]

    # Match result
    food_match: FoodMatchResult

    # Computed totals (None if no usable nutrition data)
    computed_calories: Optional[float] = None
    computed_protein: Optional[float] = None
    computed_carbs: Optional[float] = None
    computed_fat: Optional[float] = None
    computed_fiber: Optional[float] = None

    # Contribution flag
    skipped_in_total: bool = False  # True if this ingredient was excluded from total

    @property
    def all_warnings(self) -> List[str]:
        """Merged warnings from match + quantity status."""
        w = list(self.food_match.warnings)
        if self.quantity_status == "vague":
            w.append(f"Nguyên liệu '{self.ingredient_name}' có số lượng mơ hồ ('vừa đủ', 'to taste', v.v.) — bỏ qua trong tính toán.")
        elif self.quantity_status == "unit_unknown":
            w.append(f"Không nhận ra đơn vị '{self.unit_raw}' của '{self.ingredient_name}' — bỏ qua trong tính toán.")
        elif self.quantity_status == "estimated":
            w.append(f"Khối lượng của '{self.ingredient_name}' được ước tính dựa trên quy đổi mặc định ({self.quantity_grams}g).")
        return w
