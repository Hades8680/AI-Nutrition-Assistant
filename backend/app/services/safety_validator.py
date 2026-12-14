"""Deterministic ingredient safety check (layer 1 of the Allergy & Health Guard).

No network, no LLM, no randomness: given the same ingredient lines and the same
profile it always returns the same findings. That is the point. This layer is
the floor the semantic (LLM) layer adds to, and the validator the Substitution
Agent runs every candidate through, so a model that goes wrong can only ever
lose findings from the LLM's side, never from this one.

Matching rules (each one exists because of a real false positive):
  * whole words only      "dầu" must not match inside "đậu", "ham" not in "hamburger"
  * diacritic-sensitive   "cá" (fish) is not "cà" (tomato)
  * ...unless the text has no diacritics at all ("tom rang me")  - then terms of
    three or more letters are compared with their diacritics stripped
  * optional English plural  shrimp/shrimps, egg/eggs, walnut/walnuts
  * per-group exclusions  "sữa đậu nành" is not dairy; "bột gạo" is not wheat
"""
import re
import unicodedata
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from app.schemas.allergy import Finding, Severity
from app.services.allergy_dictionary import (
    ALLERGEN_GROUPS, COUNTED_FOODS, COUNTER_WORDS, DIET_RULES, HEALTH_RULES, AllergenGroup, RuleSet,
)

MAX_INGREDIENT_CHARS = 300


# ------------------------------------------------------------------ text helpers

def normalize(text: str) -> str:
    """NFC, lower-case, punctuation to spaces, whitespace collapsed."""
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[^\w\s]|_", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def strip_diacritics(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def _has_diacritics(text: str) -> bool:
    return strip_diacritics(text) != unicodedata.normalize("NFC", text).replace("đ", "d")


@lru_cache(maxsize=4096)
def _pattern(term: str) -> "re.Pattern[str]":
    words = r"\s+".join(re.escape(w) for w in term.split())
    return re.compile(rf"(?<!\w){words}(?:s|es)?(?!\w)", re.UNICODE)


def _remove(text: str, phrases: Iterable[str]) -> str:
    for phrase in phrases:
        text = _pattern(normalize(phrase)).sub(" ", text)
    return text


def find_terms(text: str, terms: Iterable[str], exclude: Iterable[str] = ()) -> List[str]:
    """Which of `terms` occur in `text` as whole words (longest first)."""
    norm = normalize(text)
    if not norm:
        return []
    norm = _remove(norm, exclude)
    ascii_only = not _has_diacritics(norm)
    hits: List[str] = []
    for term in sorted({normalize(t) for t in terms if normalize(t)}, key=len, reverse=True):
        if _pattern(term).search(norm):
            hits.append(term)
        elif ascii_only and len(term) >= 3:
            folded = strip_diacritics(term)
            if folded != term and _pattern(folded).search(norm):
                hits.append(term)
    return hits


# --------------------------------------------------------------- group resolution

def _group_closure(group: AllergenGroup) -> List[AllergenGroup]:
    seen: Dict[str, AllergenGroup] = {}

    def walk(g: AllergenGroup) -> None:
        if g.key in seen:
            return
        seen[g.key] = g
        for child in g.includes:
            walk(ALLERGEN_GROUPS[child])

    walk(group)
    return list(seen.values())


def groups_for_allergy(item: str) -> List[AllergenGroup]:
    """Allergen groups a free-text allergy such as "hải sản" or "lạc" refers to."""
    found: Dict[str, AllergenGroup] = {}
    for group in ALLERGEN_GROUPS.values():
        if find_terms(item, group.aliases, group.exclude):
            for member in _group_closure(group):
                found[member.key] = member
    return list(found.values())


def rules_for(item: str, rules: Dict[str, RuleSet]) -> List[RuleSet]:
    return [r for r in rules.values() if find_terms(item, r.aliases, r.exclude)]


# ------------------------------------------------------------- counting words

def _alternatives(terms: Iterable[str]) -> str:
    """Regex alternation of `terms` and their diacritic-free spellings, longest first."""
    forms = {f for t in terms for f in (normalize(t), strip_diacritics(normalize(t)))}
    return "|".join(re.escape(f).replace(r"\ ", r"\s+") for f in sorted(forms, key=len, reverse=True))


_COUNTER = _alternatives(COUNTER_WORDS)
_COUNTED = _alternatives(COUNTED_FOODS)
_NUMBER = r"(?:\d+(?:[.,]\d+)?(?:\s*-\s*\d+)?|vài|vai|một|mot|hai|ba|bốn|bon|năm|nam|mấy|may|nửa|nua)"
# "tép tỏi", "tép hành tím"
_COUNTER_BEFORE_FOOD = re.compile(rf"(?<!\w)(?:{_COUNTER})(?=\s+(?:{_COUNTED})(?!\w))", re.UNICODE)
# "3 tép", "vài tép" (only removed when the line names a counted food)
_COUNT_THEN_COUNTER = re.compile(rf"(?<!\w)({_NUMBER})\s+(?:{_COUNTER})(?!\w)", re.UNICODE)
_COUNTED_FOOD = re.compile(rf"(?<!\w)(?:{_COUNTED})(?!\w)", re.UNICODE)


def without_counter_words(text: str) -> str:
    """`text` (normalized) with counting uses of words like "tép" taken out.

    "3 tép tỏi" -> "3 tỏi", "Tỏi: vài tép" -> "tỏi vài", but "100g tép khô" and
    "tép rang" are left alone: there "tép" is the shrimp.
    """
    norm = normalize(text)
    norm = _COUNTER_BEFORE_FOOD.sub(" ", norm)
    if _COUNTED_FOOD.search(norm):
        norm = _COUNT_THEN_COUNTER.sub(r"\1 ", norm)
    return re.sub(r"\s+", " ", norm).strip()


# --------------------------------------------------------------------- scanning

def _clip(text: str) -> str:
    return (text or "").strip()[:MAX_INGREDIENT_CHARS]


def _allergy_findings(index: int, ingredient: str, item: str) -> List[Finding]:
    """Best finding (if any) for one ingredient against one allergy."""
    candidates: List[Tuple[int, str, str, str]] = []  # (rank, confidence, evidence, why)

    groups = groups_for_allergy(item)

    # The allergy as the user typed it, searched verbatim. This is what catches
    # allergens the dictionary has never heard of ("kiwi"). It honours the
    # groups' exclusions, otherwise "sữa" would flag soy milk.
    exclusions = [phrase for g in groups for phrase in g.exclude]
    own = find_terms(ingredient, [item], exclusions)
    if own:
        candidates.append((3, "HIGH", "DIRECT",
                           f"Nguyên liệu có “{own[0]}”, trùng với dị ứng “{item}” của bạn."))

    for group in groups:
        for term in find_terms(ingredient, group.direct, group.exclude):
            candidates.append((3, "HIGH", "DIRECT",
                               f"“{term}” thuộc nhóm {group.label_vi}, liên quan tới dị ứng “{item}” của bạn."))
        for term in find_terms(ingredient, group.hidden_high, group.exclude):
            candidates.append((2, "HIGH", "HIDDEN_IN_SAUCE",
                               f"“{term}” thường chứa {group.label_vi}, liên quan tới dị ứng “{item}” của bạn."))
        for term in find_terms(ingredient, group.hidden_low, group.exclude):
            candidates.append((1, "LOW", "HIDDEN_IN_SAUCE",
                               f"“{term}” có thể chứa {group.label_vi} (tùy cách chế biến), liên quan tới dị ứng “{item}” của bạn."))

    if not candidates:
        return []
    _, confidence, evidence, why = max(candidates, key=lambda c: c[0])
    return [Finding(
        ingredient_index=index, ingredient_on_web=ingredient, matched_profile_item=item,
        profile_category="allergies", severity=Severity.CRITICAL,
        confidence=confidence, evidence_type=evidence, reason=why, source="RULE",
    )]


def _rule_findings(
    index: int, ingredient: str, item: str, category: str, severity: Severity,
    rules: Dict[str, RuleSet], evidence: str,
) -> List[Finding]:
    for rule in rules_for(item, rules):
        terms = find_terms(ingredient, rule.terms, rule.exclude)
        if terms:
            return [Finding(
                ingredient_index=index, ingredient_on_web=ingredient, matched_profile_item=item,
                profile_category=category, severity=severity, confidence="HIGH",
                evidence_type=evidence,
                reason=f"“{terms[0]}” {rule.reason_vi} ({rule.label_vi}).", source="RULE",
            )]
    return []


def scan_ingredients(ingredients: Sequence[str], profile) -> List[Finding]:
    """All rule-based findings of `ingredients` against `profile`.

    `profile` is anything with the five list attributes of UserContext. At most
    one finding is produced per (ingredient, profile item).
    """
    all_findings: List[Finding] = []
    for index, raw in enumerate(ingredients):
        original = _clip(raw)
        if not original:
            continue
        # Matched without counting words ("3 tép tỏi" is garlic, not shrimp);
        # reported with the line as the page wrote it.
        ingredient = without_counter_words(original)
        found = _scan_one(index, ingredient, profile)
        all_findings += [f.model_copy(update={"ingredient_on_web": original}) for f in found]
    return all_findings


def _scan_one(index: int, ingredient: str, profile) -> List[Finding]:
    """Findings for one (already cleaned) ingredient line."""
    findings: List[Finding] = []
    if not ingredient:
        return findings
    for item in getattr(profile, "allergies", []) or []:
        findings += _allergy_findings(index, ingredient, item)
    for item in getattr(profile, "health_conditions", []) or []:
        findings += _rule_findings(index, ingredient, item, "health_conditions",
                                   Severity.WARNING, HEALTH_RULES, "HEALTH_CONDITION")
    for category in ("food_restrictions", "dietary_preferences"):
        for item in getattr(profile, category, []) or []:
            found = _rule_findings(index, ingredient, item, category,
                                   Severity.NOTICE, DIET_RULES, "PREFERENCE")
            if not found and find_terms(ingredient, [item]):
                found = [Finding(
                    ingredient_index=index, ingredient_on_web=ingredient, matched_profile_item=item,
                    profile_category=category, severity=Severity.NOTICE, confidence="HIGH",
                    evidence_type="PREFERENCE",
                    reason=f"Nguyên liệu có “{item}”, bạn đã ghi chú muốn tránh.", source="RULE")]
            findings += found
    for item in getattr(profile, "disliked_foods", []) or []:
        if find_terms(ingredient, [item]):
            findings.append(Finding(
                ingredient_index=index, ingredient_on_web=ingredient, matched_profile_item=item,
                profile_category="disliked_foods", severity=Severity.NOTICE, confidence="HIGH",
                evidence_type="PREFERENCE",
                reason=f"Nguyên liệu có “{item}”, món bạn không thích.", source="RULE"))
    return findings


def check_candidate(name: str, profile) -> List[Finding]:
    """Is a single proposed ingredient (e.g. a substitute) in conflict with the
    profile? An empty list means no conflict found by the rules. The Substitution
    Agent calls this on every candidate before showing it."""
    return scan_ingredients([name], profile)
