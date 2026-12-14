from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class Severity(str, Enum):
    CRITICAL = "CRITICAL"   # allergy
    WARNING = "WARNING"     # health condition
    NOTICE = "NOTICE"       # restriction / preference / dislike


SEVERITY_RANK = {Severity.CRITICAL: 3, Severity.WARNING: 2, Severity.NOTICE: 1}

ProfileCategory = Literal[
    "allergies", "health_conditions", "food_restrictions", "dietary_preferences", "disliked_foods"
]

DISCLAIMER = "Thông tin tham khảo, không thay thế tư vấn y tế."


class Finding(BaseModel):
    """One ingredient that conflicts with one item of the user's profile."""

    ingredient_index: Optional[int] = None
    ingredient_on_web: str
    matched_profile_item: str
    profile_category: ProfileCategory
    # Decided by the category the profile item sits in, never by the LLM.
    severity: Severity
    # HIGH: the ingredient names it, or always contains it. LOW: may contain it.
    confidence: Literal["HIGH", "LOW"]
    evidence_type: Literal["DIRECT", "HIDDEN_IN_SAUCE", "HEALTH_CONDITION", "PREFERENCE"]
    reason: str
    source: Literal["RULE", "LLM"] = "RULE"


class AllergyCheck(BaseModel):
    """Outcome of checking a recipe against the user's dietary profile.

    `status` is the honest part. OK means every check that the profile calls for
    ran. PARTIAL means the semantic (LLM) check could not run, so hidden
    ingredients may have been missed - clients must say so rather than imply the
    recipe is safe. NOT_APPLICABLE means the profile lists nothing to check.
    """

    status: Literal["OK", "PARTIAL", "NOT_APPLICABLE"]
    partial_reason: Optional[str] = None
    has_conflict: bool = False
    highest_severity: Literal["CRITICAL", "WARNING", "NOTICE", "NONE"] = "NONE"
    conflicts: List[Finding] = Field(default_factory=list)
    checked_items: int = 0
    disclaimer: str = DISCLAIMER
