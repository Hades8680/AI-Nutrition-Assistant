from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.allergy import DISCLAIMER


class MacroDelta(BaseModel):
    calories: float = 0.0
    protein_g: float = 0.0
    carbs_g: float = 0.0
    fat_g: float = 0.0


class OptionSafety(BaseModel):
    validated: bool
    # Which parts of the profile this option was checked against.
    checked_against: List[str] = Field(default_factory=list)


class SubstituteOption(BaseModel):
    name: str                 # canonical food name in the nutrition database
    name_vi: str              # name to show the user
    amount_g: float
    amount_estimated: bool = False   # True when the original quantity could not be turned into grams
    why: str
    source: Literal["AGENT", "RULES"]
    safety: OptionSafety
    nutrition: MacroDelta     # of this amount
    nutrition_delta: MacroDelta  # this amount minus the original ingredient


class SubstitutionItem(BaseModel):
    ingredient_number: int    # 1-based position in the recipe
    original: str
    role: str
    violates: List[str]
    severity: Literal["CRITICAL", "WARNING", "NOTICE"]
    options: List[SubstituteOption] = Field(default_factory=list)
    omit_possible: bool = False
    advice: Optional[str] = None


class SubstitutionResult(BaseModel):
    # OK: every conflicting ingredient has at least one option.
    # PARTIAL: some do not.  NO_SAFE_SUBSTITUTE: none do.  NO_CONFLICT: nothing to replace.
    status: Literal["OK", "PARTIAL", "NO_SAFE_SUBSTITUTE", "NO_CONFLICT"]
    # agent: the LLM chose among validated foods.  rules: deterministic path only.
    mode: Literal["agent", "rules"] = "rules"
    degraded_reason: Optional[str] = None
    substitutions: List[SubstitutionItem] = Field(default_factory=list)
    recipe_before: MacroDelta = Field(default_factory=MacroDelta)
    recipe_after: MacroDelta = Field(default_factory=MacroDelta)
    score_before: Optional[float] = None
    score_after: Optional[float] = None
    tier_after: Optional[str] = None
    # score_after applies the rule-based checks to the new recipe; the LLM
    # allergy layer is not re-run on it.
    score_after_basis: str = "rules"
    remaining_macros: Optional[Dict[str, float]] = None
    tool_steps: int = 0
    disclaimer: str = DISCLAIMER


class SubstitutionRequest(BaseModel):
    pass
