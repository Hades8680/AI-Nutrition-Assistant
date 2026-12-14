"""Weekly meal plan: a grid of the person's own recipes, measured against their calorie target."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.recipe import Recipe, UserRecipeHistory
from app.services import rate_limiter

client = TestClient(app)
TODAY = datetime.now(timezone.utc).date()
MONDAY = TODAY - timedelta(days=TODAY.weekday())
NEXT_MONDAY = MONDAY + timedelta(days=7)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def uid(token):
    return int(token.removeprefix("fake-token-"))


def seed(token, name, kcal_per_serving, score=70.0, servings=2, allergy=None):
    with SessionLocal() as db:
        r = Recipe(name=name, source_url=f"https://example.com/{uid(token)}/{name}", servings=servings,
                   instructions=[], total_calories=kcal_per_serving * servings, total_protein=20 * servings,
                   total_carbs=50 * servings, total_fat=10 * servings)
        db.add(r)
        db.flush()
        metrics = {"calories": {"value": kcal_per_serving}}
        if allergy:
            metrics["allergy_check"] = {"status": "OK", "highest_severity": allergy, "conflicts": []}
        h = UserRecipeHistory(macros_user_id=uid(token), recipe_id=r.id, servings_analyzed=1.0,
                              compatibility_score=score, compatibility_tier="Phù hợp", personalized_metrics=metrics)
        db.add(h)
        db.commit()
        return h.id, r.id


def week(token, start=NEXT_MONDAY):
    res = client.get("/api/me/meal-plan", headers=auth(token), params={"start": start.isoformat()})
    assert res.status_code == 200, res.text
    return res.json()


def recipe_key(token, name):
    items = client.get("/api/me/meal-plan/recipes", headers=auth(token)).json()["items"]
    return next(i["key"] for i in items if i["name"] == name)


def add(token, day, meal="lunch", **body):
    return client.post("/api/me/meal-plan/entries", headers=auth(token),
                       json={"date": day.isoformat(), "meal_type": meal, **body})


def test_requires_login():
    assert client.get("/api/me/meal-plan").status_code == 401
    assert client.post("/api/me/meal-plan/generate", json={}).status_code == 401


def test_week_starts_on_monday_and_is_empty(fake_macros):
    token = fake_macros.create_user("plan-empty@example.com")
    w = week(token, NEXT_MONDAY + timedelta(days=3))
    assert w["week_start"] == NEXT_MONDAY.isoformat()
    assert len(w["days"]) == 7 and all(d["status"] == "empty" for d in w["days"])
    assert w["days"][0]["weekday_vi"] == "Thứ Hai"


def test_add_move_and_delete_an_entry(fake_macros):
    token = fake_macros.create_user("plan-add@example.com", calorie_goal=2000)
    seed(token, "Phở gà", 500)
    res = add(token, NEXT_MONDAY, recipe_key=recipe_key(token, "Phở gà"), servings=2)
    assert res.status_code == 201, res.text
    e = res.json()
    assert e["calories"] == 1000 and e["per_serving"]["calories"] == 500
    day = week(token)["days"][0]
    assert day["totals"]["calories"] == 1000 and day["status"] == "under" and day["calorie_pct"] == 50.0

    res = client.patch(f"/api/me/meal-plan/entries/{e['id']}", headers=auth(token),
                       json={"date": (NEXT_MONDAY + timedelta(days=2)).isoformat(), "servings": 4})
    assert res.status_code == 200, res.text
    w = week(token)
    assert w["days"][0]["entries"] == [] and w["days"][2]["totals"]["calories"] == 2000
    assert w["days"][2]["status"] == "on"

    assert client.delete(f"/api/me/meal-plan/entries/{e['id']}", headers=auth(token)).status_code == 200
    assert week(token)["summary"]["entries"] == 0


def test_add_by_history_id(fake_macros):
    token = fake_macros.create_user("plan-hist@example.com")
    hid, _ = seed(token, "Cơm tấm", 650)
    res = add(token, NEXT_MONDAY, "dinner", history_id=hid)
    assert res.status_code == 201, res.text
    assert res.json()["recipe_name"] == "Cơm tấm"


def test_cannot_touch_another_persons_plan(fake_macros):
    owner = fake_macros.create_user("plan-owner@example.com")
    other = fake_macros.create_user("plan-other@example.com")
    hid, _ = seed(owner, "Bún chả", 600)
    # Another person's history id is not one of your recipes.
    assert add(other, NEXT_MONDAY, history_id=hid).status_code == 404
    e = add(owner, NEXT_MONDAY, history_id=hid).json()
    assert client.patch(f"/api/me/meal-plan/entries/{e['id']}", headers=auth(other),
                        json={"servings": 2}).status_code == 404
    assert client.delete(f"/api/me/meal-plan/entries/{e['id']}", headers=auth(other)).status_code == 404
    assert week(other)["summary"]["entries"] == 0


def test_generate_fills_the_week_near_target_and_skips_allergy_conflicts(fake_macros):
    rate_limiter.reset()
    token = fake_macros.create_user("plan-gen@example.com", calorie_goal=2000)
    seed(token, "Cháo yến mạch", 450, score=80)
    seed(token, "Cơm gà", 700, score=75)
    seed(token, "Cá kho", 600, score=85)
    seed(token, "Bánh tôm", 650, score=95, allergy="CRITICAL")
    res = client.post("/api/me/meal-plan/generate", headers=auth(token), json={"start": NEXT_MONDAY.isoformat()})
    assert res.status_code == 200, res.text
    w = res.json()
    assert w["added"] == 21
    names = {e["recipe_name"] for d in w["days"] for e in d["entries"]}
    assert "Bánh tôm" not in names and len(names) == 3
    for d in w["days"]:
        keys = [e["recipe_key"] for e in d["entries"]]
        assert len(keys) == len(set(keys))           # no recipe twice in one day
        assert 0.7 * 2000 <= d["totals"]["calories"] <= 1.3 * 2000, d["totals"]

    # Filling again adds nothing; overwrite replaces.
    again = client.post("/api/me/meal-plan/generate", headers=auth(token),
                        json={"start": NEXT_MONDAY.isoformat()}).json()
    assert again["added"] == 0 and again["summary"]["entries"] == 21
    over = client.post("/api/me/meal-plan/generate", headers=auth(token),
                       json={"start": NEXT_MONDAY.isoformat(), "overwrite": True,
                             "meal_types": ["lunch", "dinner"]}).json()
    assert over["added"] == 14 and over["summary"]["entries"] == 14


def test_generate_without_recipes_explains(fake_macros):
    rate_limiter.reset()
    token = fake_macros.create_user("plan-none@example.com")
    res = client.post("/api/me/meal-plan/generate", headers=auth(token), json={"start": NEXT_MONDAY.isoformat()})
    assert res.status_code == 422 and "phân tích" in res.json()["detail"]


def test_generate_leaves_past_days_alone(fake_macros):
    rate_limiter.reset()
    token = fake_macros.create_user("plan-past@example.com")
    seed(token, "Phở", 500)
    last_week = MONDAY - timedelta(days=7)
    w = client.post("/api/me/meal-plan/generate", headers=auth(token), json={"start": last_week.isoformat()}).json()
    assert w["added"] == 0


def test_eaten_flag_comes_from_meal_logs(fake_macros):
    token = fake_macros.create_user("plan-eaten@example.com")
    hid, rid = seed(token, "Gỏi cuốn", 300)
    e = add(token, TODAY, history_id=hid).json()
    assert e["eaten"] is False
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token),
                      json={"servings": 1, "meal_type": "lunch", "date_str": TODAY.isoformat()})
    assert res.status_code == 200, res.text
    w = week(token, TODAY)
    entry = next(x for d in w["days"] for x in d["entries"] if x["id"] == e["id"])
    assert entry["eaten"] is True and w["summary"]["eaten"] == 1


def test_delete_all_data_clears_the_plan(fake_macros):
    token = fake_macros.create_user("plan-erase@example.com")
    hid, _ = seed(token, "Bò kho", 700)
    add(token, NEXT_MONDAY, history_id=hid)
    rate_limiter.reset()
    res = client.request("DELETE", "/api/me/data", headers=auth(token), json={"confirm": "XOA"})
    assert res.status_code == 200, res.text
    assert res.json()["meal_plan_removed"] == 1
    assert week(token)["summary"]["entries"] == 0


def test_meals_logged_without_a_plan_show_on_their_day(fake_macros):
    # "Ghi nhận" from the popup logs a meal without planning it: the week must still show it.
    token = fake_macros.create_user("plan-unplanned@example.com", calorie_goal=2000)
    hid, rid = seed(token, "Cá hồi chiên bơ", 600)
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token),
                      json={"servings": 1.5, "meal_type": "lunch", "date_str": TODAY.isoformat()})
    assert res.status_code == 200, res.text
    w = week(token, TODAY)
    day = next(d for d in w["days"] if d["date"] == TODAY.isoformat())
    assert day["entries"] == []
    assert [x["recipe_name"] for x in day["eaten_unplanned"]] == ["Cá hồi chiên bơ"]
    assert day["eaten_unplanned"][0]["meal_type"] == "lunch" and day["eaten_unplanned"][0]["servings"] == 1.5
    assert day["eaten_totals"]["calories"] == 900 and day["eaten_count"] == 1
    assert w["summary"]["logged"] == 1 and w["summary"]["eaten_unplanned"] == 1

    # Once planned, the same meal counts as the planned one, not as an extra.
    add(token, TODAY, history_id=hid)
    day = next(d for d in week(token, TODAY)["days"] if d["date"] == TODAY.isoformat())
    assert day["eaten_unplanned"] == [] and day["entries"][0]["eaten"] is True


def test_today_is_the_callers_date_within_a_day_of_utc(fake_macros):
    token = fake_macros.create_user("plan-today@example.com")
    tomorrow = TODAY + timedelta(days=1)
    res = client.get("/api/me/meal-plan", headers=auth(token), params={"today": tomorrow.isoformat()})
    days = res.json()["days"]
    assert [d["date"] for d in days if d["is_today"]] in ([tomorrow.isoformat()], [])
    if tomorrow.isoformat() in [d["date"] for d in days]:
        assert next(d for d in days if d["date"] == tomorrow.isoformat())["is_today"] is True
    # A claim far from UTC is ignored.
    far = TODAY + timedelta(days=30)
    days = client.get("/api/me/meal-plan", headers=auth(token), params={"today": far.isoformat()}).json()["days"]
    assert all(not d["is_today"] for d in days if d["date"] == far.isoformat())
    assert any(d["is_today"] for d in days)
