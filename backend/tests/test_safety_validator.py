"""Layer 1 of the Allergy & Health Guard: deterministic rules and their dictionary."""
from types import SimpleNamespace

import pytest

from app.schemas.allergy import Severity
from app.services.allergy_dictionary import ALLERGEN_GROUPS, DIET_RULES, HEALTH_RULES
from app.services.safety_validator import (
    check_candidate, find_terms, groups_for_allergy, normalize, scan_ingredients,
)


def profile(**kw):
    base = dict(allergies=[], health_conditions=[], food_restrictions=[],
                dietary_preferences=[], disliked_foods=[])
    base.update(kw)
    return SimpleNamespace(**base)


def hit(ingredient, **kw):
    return scan_ingredients([ingredient], profile(**kw))


# --- What must be caught -----------------------------------------------------------


@pytest.mark.parametrize("ingredient,allergy", [
    ("1 chén đậu phộng rang", "đậu phộng"),
    ("lạc rang", "đậu phộng"),                 # local name
    ("2 tbsp peanut butter", "đậu phộng"),
    ("200g tôm sú", "tôm"),
    ("100g tép khô", "tôm"),
    ("1 con cua biển", "giáp xác"),            # group
    ("200g cá hồi", "hải sản"),                # fish counts as seafood
    ("10 con ghẹ", "hải sản"),
    ("2 eggs", "trứng"),                       # English plural
    ("2 lòng đỏ", "trứng"),
    ("500ml sữa tươi", "sữa bò"),
    ("50g phô mai", "sữa"),
    ("100g bột mì", "gluten"),
    ("1 ổ bánh mì", "gluten"),
    ("walnuts", "hạt cây"),
    ("1 muỗng tahini", "mè"),
    ("200g đậu hũ", "đậu nành"),
    ("1 quả kiwi", "kiwi"),                    # not in the dictionary: user's own words
    ("tom rang me", "tôm"),                    # typed without diacritics
])
def test_allergens_are_caught(ingredient, allergy):
    found = hit(ingredient, allergies=[allergy])
    assert found, f"{ingredient!r} should conflict with {allergy!r}"
    assert found[0].severity == Severity.CRITICAL
    assert found[0].profile_category == "allergies"


@pytest.mark.parametrize("ingredient,allergy,confidence", [
    ("1 muỗng sa tế", "hải sản", "LOW"),       # often has dried shrimp
    ("1 muỗng sa tế", "tôm", "LOW"),
    ("nước mắm", "hải sản", "HIGH"),           # always fish
    ("1 tbsp mayonnaise", "trứng", "HIGH"),
    ("xì dầu", "gluten", "LOW"),
    ("mắm ruốc", "giáp xác", "HIGH"),
])
def test_hidden_ingredients_carry_their_certainty(ingredient, allergy, confidence):
    found = hit(ingredient, allergies=[allergy])
    assert found and found[0].evidence_type == "HIDDEN_IN_SAUCE"
    assert found[0].confidence == confidence


def test_a_direct_hit_outranks_a_hidden_one():
    # "tôm khô" is shrimp itself, not merely a sauce that might hold some.
    found = hit("sa tế tôm khô", allergies=["tôm"])
    assert len(found) == 1
    assert found[0].evidence_type == "DIRECT" and found[0].confidence == "HIGH"


# --- What must NOT be flagged ---------------------------------------------------------


@pytest.mark.parametrize("ingredient,allergy", [
    ("dầu ăn", "đậu phộng"),                   # "dầu" is not inside "đậu"
    ("2 quả cà chua", "cá"),                   # cà (tomato) is not cá (fish)
    ("1 ly cà phê", "cá"),
    ("500ml sữa đậu nành", "sữa"),             # soy milk is not dairy
    ("200ml sữa dừa", "sữa bò"),
    ("100g bột gạo", "gluten"),                # rice flour is not wheat
    ("1 gói mì chính", "gluten"),              # MSG
    ("200g bún tươi", "gluten"),
    ("hamburger bun", "tôm"),
    ("200g thịt gà", "trứng"),
    ("2 muỗng ruốc thịt", "tôm"),            # pork floss, not shrimp
])
def test_look_alikes_are_not_flagged(ingredient, allergy):
    assert hit(ingredient, allergies=[allergy]) == []


def test_unrelated_ingredients_are_clean():
    assert hit("200g ức gà", allergies=["tôm", "đậu phộng", "sữa", "trứng", "gluten"]) == []


def test_an_empty_profile_flags_nothing():
    assert hit("200g tôm sú") == []


# --- Health conditions, restrictions, dislikes -------------------------------------------


def test_health_conditions_are_warnings_not_criticals():
    found = hit("100g gan heo", health_conditions=["gout"])
    assert found[0].severity == Severity.WARNING
    assert found[0].evidence_type == "HEALTH_CONDITION"


@pytest.mark.parametrize("ingredient,condition", [
    ("100g gan heo", "bệnh gút"),
    ("1 muỗng sữa đặc", "tiểu đường type 2"),
    ("2 muỗng nước mắm", "cao huyết áp"),
    ("3 trái ớt", "viêm dạ dày"),
    ("50g mỡ lợn", "mỡ máu cao"),
])
def test_conditions_are_recognised_by_their_common_names(ingredient, condition):
    assert hit(ingredient, health_conditions=[condition])


def test_vegetarian_flags_meat_but_not_vegetables_or_vegetarian_substitutes():
    assert hit("200g thịt bò", dietary_preferences=["vegetarian"])
    assert hit("1 muỗng nước mắm", food_restrictions=["ăn chay"])
    assert hit("cà tím xào", dietary_preferences=["vegetarian"]) == []
    assert hit("200g chả chay", dietary_preferences=["vegetarian"]) == []


def test_diet_findings_are_notices_never_criticals():
    found = hit("200g thịt bò", dietary_preferences=["vegetarian"])
    assert {f.severity for f in found} == {Severity.NOTICE}


def test_dislikes_and_free_text_restrictions_match_verbatim():
    found = hit("hành lá thái nhỏ", disliked_foods=["hành"])
    assert found[0].severity == Severity.NOTICE
    assert hit("1 muỗng đường", food_restrictions=["kiêng đường tinh luyện"])


def test_one_finding_per_ingredient_and_profile_item():
    found = hit("tôm khô, tôm sú, tép", allergies=["tôm"])
    assert len(found) == 1


def test_findings_point_back_at_their_ingredient():
    found = scan_ingredients(["200g ức gà", "100g tôm"], profile(allergies=["tôm"]))
    assert [f.ingredient_index for f in found] == [1]
    assert found[0].ingredient_on_web == "100g tôm"


def test_check_candidate_is_the_substitute_gate():
    assert check_candidate("đậu hũ chiên", profile(allergies=["đậu nành"]))
    assert check_candidate("ức gà", profile(allergies=["đậu nành"])) == []


# --- Matching mechanics ---------------------------------------------------------------------


def test_normalize_collapses_case_punctuation_and_space():
    assert normalize("  Tôm,  SÚ!! ") == "tôm sú"


def test_find_terms_respects_word_boundaries_and_plurals():
    assert find_terms("2 shrimps", ["shrimp"]) == ["shrimp"]
    assert find_terms("shrimpy", ["shrimp"]) == []


def test_long_text_is_clipped_before_matching():
    huge = "x " * 5000 + "tôm"
    assert hit(huge, allergies=["tôm"]) == []  # past the clip: not scanned, and not slow


# --- The dictionary itself ----------------------------------------------------------------------

ALL_RULE_TERMS = [
    (name, term)
    for name, group in {**ALLERGEN_GROUPS}.items()
    for term in (*group.direct, *group.hidden_high, *group.hidden_low)
] + [
    (name, term) for name, rule in {**HEALTH_RULES, **DIET_RULES}.items() for term in rule.terms
]


def test_includes_point_at_real_groups_without_cycles():
    for group in ALLERGEN_GROUPS.values():
        for child in group.includes:
            assert child in ALLERGEN_GROUPS, (group.key, child)

    def depth(key, seen=()):
        assert key not in seen, f"cycle through {key}"
        return 1 + max((depth(c, (*seen, key)) for c in ALLERGEN_GROUPS[key].includes), default=0)

    for key in ALLERGEN_GROUPS:
        depth(key)


def test_terms_are_lowercase_and_non_empty():
    for name, term in ALL_RULE_TERMS:
        assert term and term == term.lower() and term == term.strip(), (name, term)


def test_no_term_is_both_direct_and_hidden_in_one_group():
    for group in ALLERGEN_GROUPS.values():
        direct = {normalize(t) for t in group.direct}
        hidden = {normalize(t) for t in (*group.hidden_high, *group.hidden_low)}
        assert not direct & hidden, (group.key, direct & hidden)
        assert not {normalize(t) for t in group.hidden_high} & {normalize(t) for t in group.hidden_low}, group.key


def test_every_term_matches_itself():
    """A term that excludes or normalises itself away could never fire."""
    for group in ALLERGEN_GROUPS.values():
        for term in (*group.direct, *group.hidden_high, *group.hidden_low):
            assert find_terms(term, [term], group.exclude), (group.key, term)
    for rule in {**HEALTH_RULES, **DIET_RULES}.values():
        for term in rule.terms:
            assert find_terms(term, [term], rule.exclude), (rule.key, term)


def test_every_alias_resolves_to_its_own_group():
    for group in ALLERGEN_GROUPS.values():
        for alias in group.aliases:
            assert group in groups_for_allergy(alias), (group.key, alias)


# --- "tép" as a counting word -----------------------------------------------------------


@pytest.mark.parametrize("ingredient", [
    "2 tép tỏi", "3 tép tỏi băm", "Tỏi: 3-4 tép", "Tỏi: vài tép", "1 tép hành tím",
    "Hành khô, tỏi: vài tép", "2 tép bưởi", "3 tep toi",
])
def test_tep_counting_garlic_or_citrus_is_not_shrimp(ingredient):
    assert hit(ingredient, allergies=["tôm"]) == []
    assert hit(ingredient, allergies=["hải sản"]) == []


@pytest.mark.parametrize("ingredient", [
    "100g tép khô", "200g tép", "tép rang", "1 chén tép đồng", "3 tép tỏi, 100g tép khô",
])
def test_tep_as_shrimp_is_still_caught(ingredient):
    found = hit(ingredient, allergies=["tôm"])
    assert found and found[0].severity == Severity.CRITICAL


def test_a_counting_word_finding_still_reports_the_line_as_written():
    found = hit("Tỏi: 2 tép, Tôm: 100g", allergies=["tôm"])
    assert found and found[0].ingredient_on_web == "Tỏi: 2 tép, Tôm: 100g"


@pytest.mark.parametrize("candidate", ["cá thu", "cá ngừ", "200g cá ngừ đóng hộp", "mackerel", "tuna"])
def test_high_purine_fish_is_not_a_safe_substitute_for_gout(candidate):
    found = check_candidate(candidate, profile(health_conditions=["gout"]))
    assert found and found[0].severity == Severity.WARNING
