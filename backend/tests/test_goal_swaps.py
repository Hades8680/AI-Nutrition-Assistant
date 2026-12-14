"""Goal-based swaps: each suggestion says what changes and by how much, computed, never guessed."""
from fastapi.testclient import TestClient

from app.main import app
from app.services import goal_swaps
from app.services.substitution_tools import find_food
from app.services.safety_validator import check_candidate

client = TestClient(app)

PORK_DISH = ["300g thịt ba chỉ", "200g cơm trắng", "30ml dầu ăn", "1 muỗng canh nước mắm"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def analyze(token, lines, servings=2, name="Ba chỉ rang"):
    res = client.post("/api/recipes/analyze", headers=auth(token),
                      json={"name": name, "servings": servings, "raw_ingredients_text": lines})
    assert res.status_code == 200, res.text
    return res.json()


def swaps(token, recipe_id):
    res = client.get(f"/api/recipes/{recipe_id}/goal-swaps", headers=auth(token))
    assert res.status_code == 200, res.text
    return res.json()


def test_requires_login_and_ownership(fake_macros):
    assert client.get("/api/recipes/x/goal-swaps").status_code == 401
    owner = fake_macros.create_user("gs-owner@example.com")
    other = fake_macros.create_user("gs-other@example.com")
    rid = analyze(owner, PORK_DISH)["recipe_id"]
    assert client.get(f"/api/recipes/{rid}/goal-swaps", headers=auth(other)).status_code == 404


def test_weight_loss_swaps_cut_calories_and_never_lower_the_score(fake_macros):
    token = fake_macros.create_user("gs-loss@example.com", goal_rate_kg_per_week=-0.5)
    rid = analyze(token, PORK_DISH)["recipe_id"]
    r = swaps(token, rid)
    assert r["swaps"], r
    for s in r["swaps"]:
        assert s["score_after"] >= s["score_before"]
        assert s["per_serving_delta"]["calories"] <= goal_swaps.MAX_KCAL_AGAINST_GOAL, s["headline"]
        assert s["score_delta"] == round(s["score_after"] - s["score_before"], 1)
        assert s["headline"].startswith("Đổi ")
        assert "kcal" in s["headline"] and "điểm" in s["headline"]
        assert find_food(s["substitute"]) is not None
    # Best first.
    deltas = [s["score_delta"] for s in r["swaps"]]
    assert deltas == sorted(deltas, reverse=True)


def test_score_before_matches_a_fresh_score(fake_macros):
    token = fake_macros.create_user("gs-score@example.com")
    res = analyze(token, PORK_DISH)
    r = swaps(token, res["recipe_id"])
    assert abs(r["score_before"] - r["analysis_score"]) <= 1.0


def test_swaps_respect_allergies(fake_macros):
    token = fake_macros.create_user("gs-allergy@example.com", allergies=["đậu nành", "sữa"])
    rid = analyze(token, ["200g thịt ba chỉ", "100ml kem tươi", "30g bơ"])["recipe_id"]
    r = swaps(token, rid)
    prof = type("P", (), {"allergies": ["đậu nành", "sữa"], "health_conditions": [], "food_restrictions": [],
                           "dietary_preferences": [], "disliked_foods": []})()
    for s in r["swaps"]:
        for line in find_food(s["substitute"]).lines():
            assert check_candidate(line, prof) == [], (s["substitute"], line)


def test_headline_wording():
    assert goal_swaps.headline("thịt ba chỉ", "ức gà", -120.4, 62, 78, 10, "loss") == \
        "Đổi thịt ba chỉ sang ức gà giảm 120 kcal/phần, điểm tăng từ 62 lên 78"
    assert goal_swaps.headline("cơm trắng", "gạo lứt", -5, 70, 70, 1, "maintenance").endswith("điểm giữ nguyên 70")
    assert "thêm 12 g đạm" in goal_swaps.headline("đậu hũ", "ức gà", 30, 60, 66, 12, "muscle")


def test_goal_kind():
    assert goal_swaps.goal_kind("weight_loss") == "loss"
    assert goal_swaps.goal_kind("muscle_gain") == "muscle"
    assert goal_swaps.goal_kind("weight_gain") == "gain"
    assert goal_swaps.goal_kind(None) == "maintenance"


def test_no_absurd_swaps(fake_macros):
    # The pool shelves baking soda with the flours; rice must never become baking soda.
    token = fake_macros.create_user("gs-absurd@example.com", goal_rate_kg_per_week=-0.5)
    for lines in (PORK_DISH, ["200g cơm trắng", "150g ức gà"], ["300g bánh phở", "200g thịt bò"]):
        r = swaps(token, analyze(token, lines)["recipe_id"])
        for s in r["swaps"]:
            food = find_food(s["substitute"])
            assert s["substitute"] not in goal_swaps._NOT_A_SWAP
            assert food.category != "flour_baking", s["headline"]
            assert food.calories > 0, s["headline"]


HUGE_FATTY = ["600g thịt ba chỉ", "300g tôm khô", "200g hạt điều", "100ml dầu ăn"]


def test_huge_portion_suggests_eating_less_and_explains_the_stuck_score(fake_macros):
    token = fake_macros.create_user("gs-portion@example.com", calorie_goal=2800, protein_goal=180)
    r = swaps(token, analyze(token, HUGE_FATTY, servings=1)["recipe_id"])
    p = r["portion"]
    assert p is not None and p["servings_to"] < p["servings_from"]
    assert p["score_after"] > r["score_before"] and p["delta"]["calories"] < 0
    assert p["headline"].startswith("Ăn ") and "điểm tăng từ" in p["headline"]
    if not any(s["score_delta"] > 0 for s in r["swaps"]):
        assert r["score_note"] and "kcal" in r["score_note"]


def test_unchanged_score_needs_lean_protein(fake_macros):
    # Muscle gain: "+428 kcal for +15 g protein" is more calories, not more protein.
    token = fake_macros.create_user("gs-lean@example.com", calorie_goal=2800, protein_goal=180)
    with_muscle = dict(goal="muscle_gain")
    r = swaps(token, analyze(token, HUGE_FATTY + ["150g bột bắp"], servings=1)["recipe_id"])
    for s in r["swaps"]:
        d = s["per_serving_delta"]
        if s["score_delta"] <= 0 and d["calories"] > goal_swaps.MAX_KCAL_AGAINST_GOAL:
            assert d["protein_g"] > 0 and d["calories"] <= goal_swaps.LEAN_KCAL_PER_G_PROTEIN * d["protein_g"], s


def test_combined_only_when_it_beats_the_best_single_swap(fake_macros):
    token = fake_macros.create_user("gs-combined@example.com", goal_rate_kg_per_week=-0.5)
    r = swaps(token, analyze(token, PORK_DISH)["recipe_id"])
    if r["combined"]:
        assert r["combined"]["score_after"] > max(s["score_after"] for s in r["swaps"])
    assert len(r["swaps"]) <= goal_swaps.MAX_SWAPS


def test_trailing_amount_is_not_part_of_the_name():
    from app.services.substitution_tools import OriginalIngredient
    o = OriginalIngredient(number=1, raw_text="Thịt ếch 300 gr", name="thịt ếch xyz", quantity=300, unit="g",
                           calories=200, protein=40, carbs=0, fat=3)
    assert goal_swaps._display_name(o) == "Thịt ếch"


def test_every_swap_shown_raises_the_score(fake_macros):
    for goal in ({"goal_rate_kg_per_week": -0.5}, {"calorie_goal": 2800, "protein_goal": 180}, {}):
        token = fake_macros.create_user(f"gs-raise-{len(goal)}-{sorted(goal)}@example.com".replace("'", "").replace(" ", "").replace("[", "").replace("]", "").replace(",", ""), **goal)
        for lines, n in ((PORK_DISH, 2), (HUGE_FATTY, 2), (["200g cơm trắng", "150g ức gà"], 1)):
            r = swaps(token, analyze(token, lines, servings=n)["recipe_id"])
            for s in r["swaps"]:
                assert s["score_after"] > s["score_before"], s["headline"]
                assert "giữ nguyên" not in s["headline"]


def test_swaps_move_to_the_suggested_portion_when_the_amount_is_the_problem(fake_macros):
    token = fake_macros.create_user("gs-basis@example.com", calorie_goal=2800, protein_goal=180)
    r = swaps(token, analyze(token, HUGE_FATTY, servings=2)["recipe_id"])
    if r["swaps_basis_servings"] is not None:
        assert r["portion"] and r["swaps_basis_servings"] == r["portion"]["servings_to"]
        assert all(s["score_before"] == r["portion"]["score_after"] for s in r["swaps"])
