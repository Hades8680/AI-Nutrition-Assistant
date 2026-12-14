"""Goal-based swaps: "đổi A sang B giảm 120 kcal, điểm tăng từ 62 lên 78".

The Substitution Agent replaces ingredients that CONFLICT with the profile
(allergies, conditions, dislikes). This answers a different question: which
single change brings this recipe closest to the person's goal (lose weight,
gain muscle, keep weight), and by how much?

Every number shown is computed, never guessed:
  - candidates come from the same curated pool and safety filter as the agent
    (substitution_tools.rank_candidates), so nothing unsafe is ever offered;
  - each candidate replaces the same weight of the original ingredient;
  - the recipe is re-scored with the same NutritionCalculator + allergy penalty
    the analysis uses, per the portion the person analysed.

No LLM and no network call: it is cheap enough to run every time the drawer opens.
"""
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.services.macros_calculator.profile import UserContext
from app.services.substitution_agent import _score, build_violations
from app.services.substitution_tools import (
    ROLE_VI, Food, OriginalIngredient, RankInputs, find_food, per_amount, rank_candidates,
)

MAX_SWAPS = 3
CANDIDATES_PER_INGREDIENT = 12
# Ignore ingredients too small to matter (a pinch of pepper) and swaps whose
# effect would round to nothing on the plate.
MIN_INGREDIENT_KCAL = 20.0
MIN_KCAL_EFFECT = 15.0      # per serving, for weight-loss / weight-gain goals
MIN_PROTEIN_EFFECT = 3.0    # g per serving, for muscle gain
MIN_SCORE_EFFECT = 0.5
MAX_KCAL_AGAINST_GOAL = 5.0  # per serving: rounding noise, not a real move the wrong way
# Protein added by a swap must come lean: chicken breast is ~5 kcal per gram of protein,
# dried pasta ~28. Above this, "thêm đạm" is really "thêm calo".
LEAN_KCAL_PER_G_PROTEIN = 10.0
PORTION_STEPS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0)

GOAL_VI = {"loss": "giảm cân", "gain": "tăng cân", "muscle": "tăng cơ", "maintenance": "giữ cân"}


def goal_kind(goal: Optional[str]) -> str:
    g = (goal or "").lower()
    if "loss" in g or "lose" in g:
        return "loss"
    if "muscle" in g:
        return "muscle"
    if "gain" in g:
        return "gain"
    return "maintenance"


@dataclass
class _Candidate:
    original: OriginalIngredient
    food: Food
    reasons: List[str]
    delta: Dict[str, float]          # whole recipe: new minus original
    score: float
    tier: str
    goal_gain: float                 # how much it helps the goal; > 0 is good


# Pool names that read ambiguously on their own ("bơ" is both butter and avocado).
_CLEARER_VI = {
    "avocado": "quả bơ", "butter": "bơ (động vật)",
    # Pool foods with no Vietnamese alias.
    "uncooked white rice": "gạo trắng", "whole milk": "sữa tươi nguyên kem", "sweet potato": "khoai lang",
    "sweetcorn": "bắp ngọt", "fish fillet": "phi lê cá", "canned chickpeas": "đậu gà đóng hộp",
    "canned lentils": "đậu lăng đóng hộp", "canned beans": "đậu đóng hộp", "baked beans": "đậu sốt cà chua",
    "rapeseed oil": "dầu hạt cải", "sour cream": "kem chua", "single cream": "kem tươi loãng",
    "double cream": "kem tươi béo", "feta": "phô mai feta", "ricotta": "phô mai ricotta",
    "parmesan cheese": "phô mai parmesan", "halloumi": "phô mai halloumi", "mascarpone": "phô mai mascarpone",
    "lemon": "chanh vàng", "lemon juice": "nước cốt chanh vàng", "tortilla": "bánh tortilla",
    "naan": "bánh naan", "dried pasta shapes": "nui khô", "gnocchi": "bánh gnocchi", "artichoke": "atisô",
    "tahini": "sốt mè tahini", "chorizo": "xúc xích chorizo",
}
_LEADING_AMOUNT = re.compile(
    r"^\s*[\d.,/½¼¾\s-]*\s*(kg|g|gr|gram|mg|ml|l|lít|muỗng canh|muỗng cà phê|muỗng|thìa canh|thìa|"
    r"chén|bát|cốc|ly|tbsp|tsp|cup|cups|quả|trái|củ|cây|nhánh|tép|lát|miếng|con|gói|hộp)?(?!\w)\s*",
    re.IGNORECASE,
)


_TRAILING_AMOUNT = re.compile(
    r"\s+[\d.,/½¼¾]+\s*(kg|g|gr|gram|mg|ml|l|lít|muỗng canh|muỗng cà phê|muỗng|thìa|chén|bát|cốc|ly|"
    r"quả|trái|củ|cây|nhánh|tép|lát|miếng|con|gói|hộp)?\s*$",
    re.IGNORECASE,
)


def food_name_vi(food: Food) -> str:
    return _CLEARER_VI.get(food.name, food.name_vi)


def _display_name(o: OriginalIngredient) -> str:
    food = find_food(o.name)
    if food:
        return food_name_vi(food)
    text = _LEADING_AMOUNT.sub("", o.raw_text or "", count=1)
    text = _TRAILING_AMOUNT.sub("", text).strip(" ,.-")
    return text or o.raw_text.strip() or o.name


# The pool labels some foods by shelf: baking soda and yeast sit with the flours
# ("starch"), so a plain role match would turn rice into baking soda.
_MAIN_ROLES = {"protein", "starch", "dairy"}
_NOT_A_SWAP = {"baking soda", "baking powder", "yeast", "gelatin", "salt", "water",
               "caster sugar", "maple syrup", "vanilla extract", "self-raising flour", "pie crust"}


def plausible_swap(original: OriginalIngredient, food: Food) -> bool:
    """Would a cook accept this as the same part of the dish, at the same weight?"""
    if food.name in _NOT_A_SWAP:
        return False
    # Cooking oil is swapped for another cooking fat, not for avocado.
    # (The pool shelves avocado with the oils too.)
    if original.role == "fat" and original.category in (None, "oils_fats") and (
            food.category != "oils_fats" or food.name in ("avocado", "butter", "lard", "ghee", "margarine")):
        # Butter "saves" a few kcal over oil only by trading it for saturated fat.
        return False
    # Noodles stay noodles-or-rice, grains stay grains: no corn in phở.
    if original.role == "starch" and original.category and food.category != original.category:
        return False
    if original.role in _MAIN_ROLES:
        if food.category == "flour_baking" and original.category != "flour_baking":
            return False
        # A main ingredient is not replaced by something with almost no energy (that is
        # leaving it out, not swapping it): at least a quarter of the original's kcal/100 g.
        orig_food = find_food(original.name)
        grams = original.grams or 0.0
        orig_density = (original.calories / grams * 100.0) if grams and original.calories else (
            orig_food.calories if orig_food else 0.0)
        if orig_density > 0 and food.calories < 0.25 * orig_density:
            return False
    return True


def _goal_gain(kind: str, d_serving: Dict[str, float]) -> float:
    """Movement toward the goal, in comparable units (kcal, or 10 kcal per gram of protein)."""
    if kind == "loss":
        return -d_serving["calories"]
    if kind == "gain":
        return d_serving["calories"]
    if kind == "muscle":
        return d_serving["protein"] * 10.0
    # Keeping weight: fewer calories from fat, more protein, at about the same energy.
    return d_serving["protein"] * 10.0 - d_serving["fat"] * 9.0 - abs(d_serving["calories"]) * 0.2


def _meaningful(kind: str, d_serving: Dict[str, float], score_delta: float) -> bool:
    # Never against the goal, even when the score likes it (a light meal scores higher
    # with more calories, but "đổi để giảm cân" must not add them).
    if kind == "loss" and d_serving["calories"] > MAX_KCAL_AGAINST_GOAL:
        return False
    if kind == "gain" and d_serving["calories"] < -MAX_KCAL_AGAINST_GOAL:
        return False
    if kind == "muscle" and d_serving["protein"] < 0:
        return False
    # More calories only count as "more protein" if they come lean.
    if kind != "gain" and d_serving["calories"] > MAX_KCAL_AGAINST_GOAL:
        if d_serving["protein"] <= 0 or d_serving["calories"] > LEAN_KCAL_PER_G_PROTEIN * d_serving["protein"]:
            return False
    # A swap is shown only if it actually raises the score: "điểm giữ nguyên" is not a reason to cook differently.
    return score_delta >= MIN_SCORE_EFFECT


def _fmt(n: float) -> str:
    return f"{abs(n):.0f}"


def headline(name_from: str, name_to: str, kcal: float, score_before: float, score_after: float,
             protein: float, kind: str) -> str:
    """One sentence a person can act on, e.g. "Đổi thịt ba chỉ sang ức gà giảm 120 kcal, điểm tăng từ 62 lên 78"."""
    parts = [f"Đổi {name_from} sang {name_to}"]
    if abs(kcal) >= 1:
        parts.append(f"{'giảm' if kcal < 0 else 'thêm'} {_fmt(kcal)} kcal/phần")
    if kind in ("muscle", "maintenance") and abs(protein) >= 1:
        parts.append(f"{'thêm' if protein > 0 else 'bớt'} {_fmt(protein)} g đạm")
    sb, sa = round(score_before), round(score_after)
    if sa > sb:
        parts.append(f"điểm tăng từ {sb} lên {sa}")
    elif sa < sb:
        parts.append(f"điểm giảm từ {sb} xuống {sa}")
    else:
        parts.append(f"điểm giữ nguyên {sb}")
    return parts[0] + " " + ", ".join(parts[1:])


def suggest(
    *,
    recipe_servings: int,
    servings_analyzed: float,
    rows: Sequence[Dict[str, Any]],
    profile: UserContext,
    saved_findings: Sequence[Dict[str, Any]] = (),
    limit: int = MAX_SWAPS,
) -> Dict[str, Any]:
    originals = [
        OriginalIngredient(
            number=i, raw_text=r["raw_text"] or "", name=r["name"] or "", quantity=float(r.get("quantity") or 1.0),
            unit=r.get("unit") or "serving", calories=float(r.get("calories") or 0.0),
            protein=float(r.get("protein") or 0.0), carbs=float(r.get("carbs") or 0.0),
            fat=float(r.get("fat") or 0.0),
        ) for i, r in enumerate(rows, start=1)
    ]
    kind = goal_kind(profile.goal)
    violations = {v.original.number: v for v in build_violations(originals, profile, saved_findings)}
    findings_all = [f for v in violations.values() for f in v.findings]

    totals = {k: sum(getattr(o, k) for o in originals) for k in ("calories", "protein", "carbs", "fat")}
    factor = (servings_analyzed or 1.0) / max(1, recipe_servings or 1)

    def serving(t: Dict[str, float]) -> Dict[str, float]:
        return {k: round(v * factor, 1) for k, v in t.items()}

    def findings_without(numbers) -> list:
        return [f for n, v in violations.items() if n not in numbers for f in v.findings]

    before = _score(serving(totals), profile, findings_all)
    inputs = RankInputs(
        goal=profile.goal,
        remaining={"calories": profile.daily_calories, "protein_g": profile.protein_g,
                   "carbs_g": profile.carbs_g, "fat_g": profile.fat_g},
        targets={"calories": profile.daily_calories, "protein_g": profile.protein_g,
                 "carbs_g": profile.carbs_g, "fat_g": profile.fat_g},
    )

    def swaps_at(fct: float, base_score: float, base_tier: str):
        """Score-raising swaps when one serving is `fct` of the recipe."""
        def per(t: Dict[str, float]) -> Dict[str, float]:
            return {k: round(v * fct, 1) for k, v in t.items()}

        best: List[_Candidate] = []
        for o in originals:
            if o.role == "other" or (o.calories < MIN_INGREDIENT_KCAL and o.number not in violations):
                continue
            grams = float(o.grams or 100.0)
            pick: Optional[_Candidate] = None
            sensible = [t for t in rank_candidates(o, profile, inputs) if plausible_swap(o, t[1])]
            for _, food, reasons in sensible[:CANDIDATES_PER_INGREDIENT]:
                n = per_amount(food, grams)
                d = {"calories": n["calories"] - o.calories, "protein": n["protein_g"] - o.protein,
                     "carbs": n["carbs_g"] - o.carbs, "fat": n["fat_g"] - o.fat}
                after_totals = {k: totals[k] + d[k] for k in totals}
                after = _score(per(after_totals), profile, findings_without({o.number}))
                d_serving = {k: v * fct for k, v in d.items()}
                if not _meaningful(kind, d_serving, after.score - base_score):
                    continue
                cand = _Candidate(o, food, reasons, d, after.score, after.tier, _goal_gain(kind, d_serving))
                if pick is None or (cand.score, cand.goal_gain) > (pick.score, pick.goal_gain):
                    pick = cand
            if pick:
                best.append(pick)

        best.sort(key=lambda c: (-(c.score - base_score), -c.goal_gain, c.original.number))
        best = best[:limit]

        out = []
        for c in best:
            d_serving = {k: round(v * fct, 1) for k, v in c.delta.items()}
            name_from, name_to = _display_name(c.original), food_name_vi(c.food)
            why = [r for r in c.reasons if not r.startswith("cùng vai trò")][:2]
            if c.original.number in violations:
                why.insert(0, "bỏ được xung đột với hồ sơ: " + ", ".join(violations[c.original.number].violates))
            out.append({
                "ingredient_number": c.original.number,
                "original": c.original.raw_text,
                "original_name": name_from,
                "substitute": c.food.name,
                "substitute_name": name_to,
                "role": c.original.role,
                "role_vi": ROLE_VI.get(c.original.role, c.original.role),
                "amount_g": round(float(c.original.grams or 100.0), 1),
                "amount_estimated": c.original.grams_estimated,
                "per_serving_delta": {"calories": d_serving["calories"], "protein_g": d_serving["protein"],
                                      "carbs_g": d_serving["carbs"], "fat_g": d_serving["fat"]},
                "score_before": base_score,
                "score_after": c.score,
                "score_delta": round(c.score - base_score, 1),
                "tier_after": c.tier,
                "why": why,
                "headline": headline(name_from, name_to, d_serving["calories"], base_score, c.score,
                                     d_serving["protein"], kind),
            })

        # Several suggestions together, applied one by one, each kept only if it raises the score
        # further; shown only when that beats the best single swap.
        combined = None
        if len(best) > 1:
            cur = dict(totals)
            applied: List[int] = []
            cur_score, cur_tier = base_score, base_tier
            for c in best:
                trial = {k: cur[k] + c.delta[k] for k in cur}
                sc = _score(per(trial), profile, findings_without(set(applied) | {c.original.number}))
                if sc.score > cur_score:
                    cur, cur_score, cur_tier = trial, sc.score, sc.tier
                    applied.append(c.original.number)
            if len(applied) > 1 and cur_score > max(c.score for c in best):
                after_p, base_p = per(cur), per(totals)
                combined = {
                    "applied": applied,
                    # "thịt ba chỉ → gà tây", in the order shown, for "Đổi cùng lúc ..."
                    "applied_names": [f"{_display_name(c.original)} → {food_name_vi(c.food)}"
                                      for c in best if c.original.number in applied],
                    "score_before": base_score, "score_after": cur_score, "tier_after": cur_tier,
                    "per_serving_after": {"calories": after_p["calories"], "protein_g": after_p["protein"],
                                          "carbs_g": after_p["carbs"], "fat_g": after_p["fat"]},
                    "per_serving_delta": {"calories": round(after_p["calories"] - base_p["calories"], 1),
                                          "protein_g": round(after_p["protein"] - base_p["protein"], 1)},
                }
        return out, combined

    swaps, combined = swaps_at(factor, before.score, before.tier)
    base = serving(totals)
    portion = _portion(kind, totals, recipe_servings, servings_analyzed, profile, findings_all, before.score)
    basis = None
    note = None
    if not swaps:
        # Why swapping ingredients does not raise the score at this portion.
        note = score_limits(base, profile, kind, findings_all)
        if portion:
            # The amount is what holds the score down; at the suggested amount, swaps can count again.
            p_factor = portion["servings_to"] / max(1, recipe_servings or 1)
            swaps, combined = swaps_at(p_factor, portion["score_after"], portion["tier_after"])
            if swaps:
                basis = portion["servings_to"]
    return {
        "goal": profile.goal,
        "goal_kind": kind,
        "goal_vi": GOAL_VI[kind],
        "score_before": before.score,
        "tier_before": before.tier,
        "per_serving_before": {"calories": base["calories"], "protein_g": base["protein"],
                               "carbs_g": base["carbs"], "fat_g": base["fat"]},
        "servings_analyzed": servings_analyzed,
        "recipe_servings": recipe_servings,
        "swaps": swaps,
        # None: swaps are for the portion analysed. A number: they assume this portion (the suggested one).
        "swaps_basis_servings": basis,
        "combined": combined,
        "portion": portion,
        "score_note": note,
        "note": ("Điểm tính lại bằng đúng công thức chấm điểm của bản phân tích, cho khẩu phần bạn đã chọn. "
                 "Lượng thay thế bằng đúng khối lượng nguyên liệu gốc."),
    }


def _num(n: float, digits: int = 0) -> str:
    """Vietnamese number: 1.149 / 0,5."""
    if digits == 0:
        return f"{round(n):,}".replace(",", ".")
    return f"{n:.{digits}f}".rstrip("0").rstrip(".").replace(".", ",")


def _portion(kind, totals, recipe_servings, servings_analyzed, profile, findings, score_before):
    """The portion (from PORTION_STEPS) that scores best, when it beats the current one.

    A swap changes one ingredient; when one serving is far outside the 20-35 % of the
    day a meal should be, no swap moves the score. The amount eaten does."""
    current = servings_analyzed or 1.0
    best = None
    for s in PORTION_STEPS:
        if abs(s - current) < 1e-6:
            continue
        if kind == "loss" and s > current:
            continue
        if kind == "gain" and s < current:
            continue
        f = s / max(1, recipe_servings or 1)
        per = {k: round(v * f, 1) for k, v in totals.items()}
        sc = _score(per, profile, findings)
        key = (sc.score, -abs(s - current))
        if best is None or key > best[0]:
            best = (key, s, per, sc)
    if best is None or best[3].score < score_before + MIN_SCORE_EFFECT:
        return None
    _, s, per, sc = best
    f0 = current / max(1, recipe_servings or 1)
    kcal_before = totals["calories"] * f0
    d_kcal = per["calories"] - kcal_before
    d_prot = per["protein"] - totals["protein"] * f0
    return {
        "servings_from": current, "servings_to": s,
        "per_serving_after": {"calories": per["calories"], "protein_g": per["protein"],
                              "carbs_g": per["carbs"], "fat_g": per["fat"]},
        "delta": {"calories": round(d_kcal, 1), "protein_g": round(d_prot, 1)},
        "score_before": score_before, "score_after": sc.score, "tier_after": sc.tier,
        "headline": (f"Ăn {_num(s, 1)} phần thay vì {_num(current, 1)} phần "
                     f"{'giảm' if d_kcal < 0 else 'thêm'} {_num(abs(d_kcal))} kcal, "
                     f"điểm tăng từ {round(score_before)} lên {round(sc.score)}"),
    }


def score_limits(per: Dict[str, float], profile, kind: str, findings) -> Optional[str]:
    """Plain-language reasons the score is stuck, read off the same thresholds the score uses."""
    reasons = []
    target_cal = max(1.0, float(profile.daily_calories or 2000.0))
    target_p = max(1.0, float(profile.protein_g or 120.0))
    cal_pct = per["calories"] / target_cal * 100.0
    prot_pct = per["protein"] / target_p * 100.0
    energy = max(1.0, per["protein"] * 4 + per["carbs"] * 4 + per["fat"] * 9)
    fat_pct = per["fat"] * 9 / energy * 100.0
    if cal_pct > 42:
        reasons.append(f"một phần đang có {_num(per['calories'])} kcal ({_num(cal_pct)}% mục tiêu ngày, "
                       f"một bữa nên 20–35%), đổi một nguyên liệu chưa đủ kéo về mức đó")
    elif cal_pct < 15:
        reasons.append(f"một phần chỉ có {_num(per['calories'])} kcal ({_num(cal_pct)}% mục tiêu ngày, "
                       f"một bữa nên 20–35%)")
    if fat_pct > 45:
        reasons.append(f"chất béo chiếm {_num(fat_pct)}% năng lượng (nên ≤ 35%)")
    if prot_pct >= 28 and kind in ("muscle", "maintenance", "loss"):
        reasons.append("đạm đã đạt mức tối đa của thang điểm, thêm đạm không cộng thêm điểm")
    if any(getattr(f, "severity", None) is not None and str(getattr(f.severity, "value", f.severity)) == "CRITICAL"
           for f in findings):
        reasons.append("điểm đang bị giới hạn vì món có thành phần bạn dị ứng")
    if not reasons:
        return None
    return "Đổi nguyên liệu chưa làm điểm tăng ở khẩu phần này vì " + "; ".join(reasons) + "."
