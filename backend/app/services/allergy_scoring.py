"""How an AllergyCheck changes the compatibility score and the explanation.

Applied after the nutrition score is computed, so NutritionCalculator stays a
pure nutrition function. Everything here is deterministic: the warning text is
assembled in code, never left to the LLM to remember.
"""
from typing import List

from app.schemas.allergy import AllergyCheck, Severity
from app.schemas.nutrition import PersonalizedScore
from app.services.nutrition_calculator import NutritionCalculator

CRITICAL_SCORE_CAP = 20.0
WARNING_PENALTY_HIGH = 30.0
WARNING_PENALTY_LOW = 20.0
NOTICE_PENALTY_EACH = 5.0
NOTICE_PENALTY_MAX = 10.0


def _distinct(values) -> List[str]:
    seen, out = set(), []
    for v in values:
        if v.casefold() not in seen:
            seen.add(v.casefold())
            out.append(v)
    return out


def apply_penalty(score: PersonalizedScore, check: AllergyCheck) -> PersonalizedScore:
    """Return `score` adjusted for the findings; the input is not modified."""
    if not check.conflicts:
        return score

    original = score.score
    new_score = original
    penalties = []

    warnings = [f for f in check.conflicts if f.severity == Severity.WARNING]
    if warnings:
        amount = WARNING_PENALTY_HIGH if any(f.confidence == "HIGH" for f in warnings) else WARNING_PENALTY_LOW
        new_score -= amount
        penalties.append({"type": "HEALTH_CONDITION", "points": -amount,
                          "items": _distinct(f.matched_profile_item for f in warnings)})

    notices = [f for f in check.conflicts if f.severity == Severity.NOTICE]
    if notices:
        items = _distinct(f.matched_profile_item for f in notices)
        amount = min(NOTICE_PENALTY_MAX, NOTICE_PENALTY_EACH * len(items))
        new_score -= amount
        penalties.append({"type": "PREFERENCE", "points": -amount, "items": items})

    criticals = [f for f in check.conflicts if f.severity == Severity.CRITICAL]
    if criticals:
        penalties.append({"type": "ALLERGY_CAP", "cap": CRITICAL_SCORE_CAP,
                          "items": _distinct(f.matched_profile_item for f in criticals)})
        new_score = min(new_score, CRITICAL_SCORE_CAP)

    new_score = round(max(0.0, min(100.0, new_score)), 1)
    tier, color = NutritionCalculator.tier_for(new_score)
    return score.model_copy(update={
        "score": new_score, "tier": tier, "color": color,
        "score_before_penalty": original, "penalties": penalties,
    })


def build_warning_prefix(check: AllergyCheck) -> str:
    """Safety text that goes in front of the AI explanation, in this order."""
    parts: List[str] = []

    criticals = [f for f in check.conflicts if f.severity == Severity.CRITICAL]
    if criticals:
        sure = [f for f in criticals if f.confidence == "HIGH"]
        if sure:
            items = ", ".join(_distinct(f.matched_profile_item for f in sure))
            parts.append(
                f"⚠️ KHÔNG NÊN ĂN: Công thức này có chứa {items}, "
                "tuyệt đối không sử dụng nếu bạn bị dị ứng!"
            )
        unsure = [f for f in criticals if f.confidence == "LOW"
                  and f.matched_profile_item.casefold() not in {s.matched_profile_item.casefold() for s in sure}]
        if unsure:
            items = ", ".join(_distinct(f.matched_profile_item for f in unsure))
            parts.append(
                f"⚠️ CẨN TRỌNG: Công thức có thể chứa {items} trong gia vị/nước sốt (chưa chắc chắn). "
                "Hãy kiểm tra thành phần hoặc tránh dùng nếu bạn bị dị ứng."
            )

    warnings = [f for f in check.conflicts if f.severity == Severity.WARNING]
    if warnings:
        ingredients = ", ".join(_distinct(f.ingredient_on_web for f in warnings)[:3])
        conditions = ", ".join(_distinct(f.matched_profile_item for f in warnings))
        parts.append(f"⚠️ Lưu ý sức khỏe: {ingredients} không phù hợp với tình trạng {conditions} của bạn.")

    if check.status == "PARTIAL":
        parts.append(
            "ℹ️ Chưa kiểm tra đầy đủ thành phần ẩn trong gia vị/nước sốt "
            "(kiểm tra bằng AI hiện không khả dụng). Hãy tự đọc kỹ thành phần nếu bạn bị dị ứng."
        )
    return " ".join(parts)
