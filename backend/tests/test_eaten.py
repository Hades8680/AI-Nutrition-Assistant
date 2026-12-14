"""'Đã ăn': recipes the person accepted and sent to Macros, kept apart from what they only scanned."""
from datetime import datetime

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.meal_log import UserMealLog
from app.models.recipe import Recipe, UserRecipeHistory

client = TestClient(app)
T0 = datetime(2026, 11, 1, 12, 0, 0)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def uid(token):
    return int(token.removeprefix("fake-token-"))


def seed(token, name, url, when=T0):
    with SessionLocal() as db:
        recipe = Recipe(name=name, source_url=url, servings=2, instructions=[],
                        total_calories=800, total_protein=40, total_carbs=90, total_fat=20)
        db.add(recipe)
        db.flush()
        history = UserRecipeHistory(
            macros_user_id=uid(token), recipe_id=recipe.id, analyzed_at=when, servings_analyzed=1.0,
            compatibility_score=72.0, compatibility_tier="Phù hợp",
            personalized_metrics={"calories": {"value": 400.0}, "protein": {"value": 20.0}})
        db.add(history)
        db.commit()
        return history.id, recipe.id


def log(token, recipe_id, **body):
    res = client.post(f"/api/recipes/{recipe_id}/log-meal", headers=auth(token), json={"servings": 1, **body})
    assert res.status_code == 200, res.text
    return res.json()


def eaten(token, **params):
    res = client.get("/api/me/eaten", headers=auth(token), params=params)
    assert res.status_code == 200, res.text
    return res.json()


def test_eaten_endpoints_require_a_login():
    assert client.get("/api/me/eaten").status_code == 401
    assert client.delete("/api/me/eaten/x").status_code == 401


def test_scanning_alone_is_not_eating(fake_macros):
    token = fake_macros.create_user("eat-scan@example.com")
    seed(token, "Phở bò", "https://example.com/pho")
    page = eaten(token)
    assert page["total"] == 0 and page["items"] == []
    summary = client.get("/api/me/data/summary", headers=auth(token)).json()
    assert summary["history_count"] == 1 and summary["eaten_count"] == 0


def test_logging_a_meal_records_what_was_sent_to_macros(fake_macros):
    token = fake_macros.create_user("eat-log@example.com")
    hid, rid = seed(token, "Phở bò", "https://example.com/pho")
    res = log(token, rid, servings=1, meal_type="dinner", date_str="2026-11-05")
    assert res["meal_log_id"]

    page = eaten(token)
    assert page["total"] == 1
    item = page["items"][0]
    sent = fake_macros.meals[-1]
    assert item["recipe_name"] == "Phở bò"
    assert item["meal_date"] == "2026-11-05" and item["meal_type"] == "dinner"
    # 800 kcal recipe for 2 servings, 1 serving eaten: exactly what Macros got.
    assert item["calories"] == sent["calories"] == 400
    assert item["protein"] == sent["protein"] == 20
    assert item["history_id"] == hid
    assert item["macros_meal_id"] == len(fake_macros.meals)
    assert page["totals"]["meals"] == 1 and page["totals"]["calories"] == 400

    # The analysis and the recipe both know they were eaten.
    hist = client.get("/api/me/history", headers=auth(token)).json()["items"][0]
    assert hist["eaten_count"] == 1
    assert client.get(f"/api/me/history/{hid}", headers=auth(token)).json()["eaten_count"] == 1
    rec = client.get("/api/me/recipes", headers=auth(token)).json()["items"][0]
    assert rec["eaten_count"] == 1 and rec["last_eaten_on"] == "2026-11-05"
    summary = client.get("/api/me/data/summary", headers=auth(token)).json()
    assert summary["eaten_count"] == 1 and summary["eaten_recipe_count"] == 1
    assert summary["last_eaten_on"] == "2026-11-05"


def test_a_bad_date_is_refused_before_anything_is_sent(fake_macros):
    token = fake_macros.create_user("eat-baddate@example.com")
    _, rid = seed(token, "Bún chả", "https://example.com/bun")
    before = len(fake_macros.meals)
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1, "date_str": "11/05/2026"})
    assert res.status_code == 422
    assert len(fake_macros.meals) == before
    assert eaten(token)["total"] == 0


def test_no_log_when_macros_refuses(fake_macros, monkeypatch):
    token = fake_macros.create_user("eat-refused@example.com")
    _, rid = seed(token, "Bún chả", "https://example.com/bun")

    async def refuse(meal_data, token=None):
        return None
    from app.services.macros_calculator.client import macros_calculator_client
    monkeypatch.setattr(macros_calculator_client, "create_meal", refuse)
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1})
    assert res.status_code == 502
    assert eaten(token)["total"] == 0


def test_filters_totals_and_paging(fake_macros):
    token = fake_macros.create_user("eat-filter@example.com")
    _, pho = seed(token, "Phở bò", "https://example.com/pho")
    _, bun = seed(token, "Bún chả", "https://example.com/bun")
    log(token, pho, date_str="2026-11-01")
    log(token, pho, date_str="2026-11-03", servings=2)
    log(token, bun, date_str="2026-11-03")

    page = eaten(token)
    assert page["total"] == 3
    assert page["totals"]["days"] == 2
    assert page["totals"]["calories"] == 400 + 800 + 400
    assert [i["meal_date"] for i in page["items"]] == ["2026-11-03", "2026-11-03", "2026-11-01"]

    assert eaten(token, q="pho")["total"] == 2  # accent-insensitive
    assert eaten(token, **{"from": "2026-11-02"})["total"] == 2
    assert eaten(token, **{"to": "2026-11-02"})["total"] == 1
    second = eaten(token, limit=2, offset=2)
    assert len(second["items"]) == 1 and second["totals"]["meals"] == 3
    assert client.get("/api/me/eaten", headers=auth(token), params={"from": "2026-11-05", "to": "2026-11-01"}).status_code == 422

    recipes = client.get("/api/me/recipes", headers=auth(token), params={"sort": "eaten"}).json()["items"]
    assert [r["name"] for r in recipes] == ["Phở bò", "Bún chả"]
    assert recipes[0]["eaten_count"] == 2
    seed(token, "Gỏi cuốn", "https://example.com/goi")
    only_eaten = client.get("/api/me/recipes", headers=auth(token), params={"eaten": "true"}).json()
    assert {r["name"] for r in only_eaten["items"]} == {"Phở bò", "Bún chả"}
    not_eaten = client.get("/api/me/recipes", headers=auth(token), params={"eaten": "false"}).json()
    assert [r["name"] for r in not_eaten["items"]] == ["Gỏi cuốn"]


def test_deleting_the_analysis_keeps_what_was_eaten(fake_macros):
    token = fake_macros.create_user("eat-keep@example.com")
    hid, rid = seed(token, "Phở bò", "https://example.com/pho")
    log(token, rid, date_str="2026-11-02")
    assert client.delete(f"/api/recipes/history/{hid}", headers=auth(token)).status_code == 200

    page = eaten(token)
    assert page["total"] == 1
    assert page["items"][0]["recipe_name"] == "Phở bò"
    assert page["items"][0]["history_id"] is None  # the analysis is gone, the meal is not


def test_each_person_sees_and_deletes_only_their_own(fake_macros):
    a = fake_macros.create_user("eat-a@example.com")
    b = fake_macros.create_user("eat-b@example.com")
    _, rid = seed(a, "Phở bò", "https://example.com/pho")
    log_id = log(a, rid)["meal_log_id"]
    assert eaten(b)["total"] == 0
    assert client.delete(f"/api/me/eaten/{log_id}", headers=auth(b)).status_code == 404
    assert eaten(a)["total"] == 1
    assert client.delete(f"/api/me/eaten/{log_id}", headers=auth(a)).status_code == 200
    assert eaten(a)["total"] == 0


def test_forgetting_by_macros_meal_id(fake_macros):
    a = fake_macros.create_user("eat-mid-a@example.com")
    b = fake_macros.create_user("eat-mid-b@example.com")
    _, rid = seed(a, "Phở bò", "https://example.com/pho")
    meal_id = eaten(a) and log(a, rid)["logged_meal"]["id"]
    # Someone else's meal id never touches this person's entries.
    assert client.delete(f"/api/me/eaten/by-macros-meal/{meal_id}", headers=auth(b)).json() == {"deleted": 0}
    assert eaten(a)["total"] == 1
    assert client.delete(f"/api/me/eaten/by-macros-meal/{meal_id}", headers=auth(a)).json() == {"deleted": 1}
    assert eaten(a)["total"] == 0


def test_export_import_round_trip_and_delete_all(fake_macros):
    token = fake_macros.create_user("eat-backup@example.com")
    _, rid = seed(token, "Phở bò", "https://example.com/pho")
    log(token, rid, date_str="2026-11-04", meal_type="breakfast")
    bundle = client.get("/api/me/data/export", headers=auth(token)).json()
    assert len(bundle["meal_logs"]) == 1
    assert bundle["meal_logs"][0]["meal_date"] == "2026-11-04"

    # Importing the same file again adds nothing.
    again = client.post("/api/me/data/import", headers=auth(token), json=bundle).json()
    assert again["meal_logs_imported"] == 0

    gone = client.request("DELETE", "/api/me/data", headers=auth(token), json={"confirm": "XOA"}).json()
    assert gone["meal_logs_removed"] == 1
    assert eaten(token)["total"] == 0

    restored = client.post("/api/me/data/import", headers=auth(token), json=bundle).json()
    assert restored["meal_logs_imported"] == 1
    item = eaten(token)["items"][0]
    assert item["recipe_name"] == "Phở bò" and item["meal_type"] == "breakfast"
    assert item["macros_meal_id"] is None  # ids from a file are not trusted

    # A bad entry is skipped, the good one in the same file still lands.
    bad = dict(bundle, history=[], meal_logs=[{"recipe_name": "", "meal_date": "x"},
                                              dict(bundle["meal_logs"][0], logged_at="2026-11-04T08:00:00Z")])
    assert client.post("/api/me/data/import", headers=auth(token), json=bad).json()["meal_logs_imported"] == 1
    with SessionLocal() as db:
        assert db.query(UserMealLog).filter(UserMealLog.macros_user_id == uid(token)).count() == 2


# --- asking before logging what looks wrong -----------------------------------------------------


def test_logging_the_same_recipe_twice_on_a_day_asks_first(fake_macros):
    token = fake_macros.create_user("dup@example.com")
    _, rid = seed(token, "Phở bò", "https://example.com/pho")
    log(token, rid, date_str="2026-11-05")
    sent = len(fake_macros.meals)

    again = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1, "date_str": "2026-11-05"})
    assert again.status_code == 409
    detail = again.json()["detail"]
    assert detail["code"] == "CONFIRM_NEEDED"
    assert [w["code"] for w in detail["warnings"]] == ["DUPLICATE"]
    assert "05/11/2026" in detail["message"]
    assert len(fake_macros.meals) == sent  # nothing reached Macros
    assert eaten(token)["total"] == 1

    # Another day is fine; confirming logs it anyway.
    log(token, rid, date_str="2026-11-06")
    log(token, rid, date_str="2026-11-05", force=True)
    assert eaten(token)["total"] == 3


def test_a_meal_already_in_macros_under_the_log_meal_name_counts_as_logged(fake_macros):
    from datetime import date as _date
    token = fake_macros.create_user("dup-macros@example.com")
    _, rid = seed(token, "Phở  bò", "https://example.com/pho")
    today = _date.today().isoformat()
    fake_macros.meals_today = [{"id": 99, "date": today, "name": "[Bữa tối] phở bò (2.0 phần)", "calories": 800}]
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1})
    assert res.status_code == 409
    assert res.json()["detail"]["warnings"][0]["code"] == "DUPLICATE"
    # A different dish that day does not count.
    fake_macros.meals_today = [{"id": 99, "date": today, "name": "[Bữa tối] Phở gà (1.0 phần)", "calories": 800}]
    assert client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1}).status_code == 200


def test_a_huge_portion_asks_first(fake_macros):
    token = fake_macros.create_user("huge@example.com")
    with SessionLocal() as db:
        recipe = Recipe(name="Thịt kho", source_url="https://example.com/kho", servings=1, instructions=[],
                        total_calories=16653, total_protein=318, total_carbs=237, total_fat=1594)
        db.add(recipe)
        db.flush()
        db.add(UserRecipeHistory(macros_user_id=uid(token), recipe_id=recipe.id, analyzed_at=T0, servings_analyzed=1.0,
                                 compatibility_score=20.0, compatibility_tier="Kém", personalized_metrics={}))
        db.commit()
        rid = recipe.id
    res = client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1, "date_str": "2026-11-07"})
    assert res.status_code == 409
    warnings = res.json()["detail"]["warnings"]
    assert [w["code"] for w in warnings] == ["IMPLAUSIBLE"]
    assert "16.653 kcal" in warnings[0]["message"]
    assert fake_macros.meals == []
    assert log(token, rid, date_str="2026-11-07", force=True)["meal_log_id"]
