"""P1 of the data-management plan: browse, export, import and erase my own data."""
import copy
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.core.database import SessionLocal, engine
from app.core.schema_migrations import ensure_indexes, migrate_history_to_macros_user_id
from app.main import app
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory
from app.models.substitution import AgentUsage
from app.schemas.data_management import MAX_IMPORT_ITEMS
from app.services import rate_limiter

client = TestClient(app)
NOW = datetime(2026, 11, 1, 12, 0, 0)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def uid(token):
    return int(token.removeprefix("fake-token-"))


def seed(token, name, score=70.0, when=NOW, severity=None, status="OK", ingredients=2):
    """Insert one analysis straight into the database (faster and more exact than analysing)."""
    metrics = {"calories": {"value": 500.0}, "protein": {"value": 30.0}}
    if severity is not None:
        metrics["allergy_check"] = {"status": status, "highest_severity": severity, "conflicts": [
            {"ingredient_on_web": "200g tôm", "matched_profile_item": "tôm", "severity": severity}]}
        metrics["score_before_penalty"] = 88.0
        metrics["penalties"] = [{"type": "ALLERGY_CAP", "cap": 20.0}]
    with SessionLocal() as db:
        recipe = Recipe(name=name, source_url=f"https://example.com/{name}", servings=2,
                        instructions=["Bước 1"], total_calories=900, total_protein=60, total_carbs=80, total_fat=30)
        db.add(recipe)
        db.flush()
        for i in range(ingredients):
            db.add(RecipeIngredient(recipe_id=recipe.id, raw_text=f"{i + 1}00g thứ {i}", normalized_name=f"thứ {i}",
                                    quantity=100 * (i + 1), unit="g", calories=100, protein=5, carbs=10, fat=2))
        history = UserRecipeHistory(
            macros_user_id=uid(token), recipe_id=recipe.id, analyzed_at=when, servings_analyzed=1.0,
            compatibility_score=score, compatibility_tier="Phù hợp", personalized_metrics=metrics,
            ai_explanation="Giải thích")
        db.add(history)
        db.commit()
        return history.id, recipe.id


def page(token, **params):
    res = client.get("/api/me/history", headers=auth(token), params=params)
    assert res.status_code == 200, res.text
    return res.json()


def names(result):
    return [i["recipe_name"] for i in result["items"]]


def count_rows(token):
    with SessionLocal() as db:
        return db.query(UserRecipeHistory).filter(UserRecipeHistory.macros_user_id == uid(token)).count()


def recipe_exists(recipe_id):
    with SessionLocal() as db:
        return db.get(Recipe, recipe_id) is not None


# --- listing --------------------------------------------------------------------------------


def test_the_history_endpoints_require_a_login():
    for method, path in [("get", "/api/me/history"), ("get", "/api/me/history/x"), ("get", "/api/me/data/summary"),
                         ("get", "/api/me/data/export"), ("post", "/api/me/data/import"),
                         ("delete", "/api/me/data"), ("post", "/api/recipes/history/bulk-delete")]:
        assert getattr(client, method)(path).status_code in (401, 422), path
    assert client.get("/api/me/history").status_code == 401


def test_an_empty_history_is_an_empty_page(fake_macros):
    token = fake_macros.create_user("a@example.com")
    assert page(token) == {"items": [], "total": 0, "limit": 20, "offset": 0, "truncated": False}


def test_pages_cover_the_history_once_newest_first(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for i in range(7):
        seed(token, f"Món {i}", when=NOW + timedelta(hours=i))
    seen = []
    for offset in (0, 3, 6):
        result = page(token, limit=3, offset=offset)
        assert result["total"] == 7
        seen += names(result)
    assert seen == [f"Món {i}" for i in range(6, -1, -1)]       # newest first, nothing repeated or missed
    assert page(token, limit=3, offset=7)["items"] == []


def test_paging_limits_are_enforced(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for params in ({"limit": 0}, {"limit": 101}, {"offset": -1}, {"q": "x" * 101}, {"sort": "random"},
                   {"severity": "HIGH"}, {"score_min": 101}, {"score_min": 80, "score_max": 20},
                   {"from": "2026-12-01", "to": "2026-01-01"}):
        assert client.get("/api/me/history", headers=auth(token), params=params).status_code == 422, params


def test_filtering_by_score_and_date(fake_macros):
    token = fake_macros.create_user("a@example.com")
    seed(token, "Thấp", score=20, when=datetime(2026, 10, 1, 9))
    seed(token, "Giữa", score=55, when=datetime(2026, 10, 15, 9))
    seed(token, "Cao", score=95, when=datetime(2026, 10, 31, 23, 59))
    assert names(page(token, score_min=50)) == ["Cao", "Giữa"]
    assert names(page(token, score_max=55)) == ["Giữa", "Thấp"]
    assert names(page(token, score_min=55, score_max=55)) == ["Giữa"]
    # the "to" day is included in full, up to its last minute
    assert names(page(token, **{"from": "2026-10-15", "to": "2026-10-31"})) == ["Cao", "Giữa"]
    assert names(page(token, **{"to": "2026-10-14"})) == ["Thấp"]


def test_text_search_ignores_case_and_accents(fake_macros):
    token = fake_macros.create_user("a@example.com")
    seed(token, "Cá hấp xì dầu", when=NOW)
    seed(token, "Thịt kho củ cải", when=NOW + timedelta(hours=1))
    assert names(page(token, q="ca hap")) == ["Cá hấp xì dầu"]
    assert names(page(token, q="THỊT")) == ["Thịt kho củ cải"]
    assert names(page(token, q="cu cai")) == ["Thịt kho củ cải"]
    assert page(token, q="không có")["total"] == 0


def test_punctuation_in_the_search_is_text_not_a_pattern(fake_macros):
    token = fake_macros.create_user("a@example.com")
    seed(token, "Món 100%")
    seed(token, "Món khác")
    assert names(page(token, q="100%")) == ["Món 100%"]
    # "_" and "%" are not SQL wildcards here: "m_n" does not match "Món".
    assert page(token, q="m_n")["total"] == 0
    # a query that is only punctuation says nothing, so it filters nothing
    assert page(token, q="%")["total"] == 2


def test_filtering_by_allergy_severity(fake_macros):
    token = fake_macros.create_user("a@example.com")
    seed(token, "Nguy hiểm", severity="CRITICAL", when=NOW)
    seed(token, "Sức khỏe", severity="WARNING", when=NOW + timedelta(hours=1))
    seed(token, "Sạch", severity="NONE", when=NOW + timedelta(hours=2))
    seed(token, "Cũ", severity=None, when=NOW + timedelta(hours=3))          # analysed before the check existed
    assert names(page(token, severity="CRITICAL")) == ["Nguy hiểm"]
    assert names(page(token, severity="WARNING")) == ["Sức khỏe"]
    assert names(page(token, severity="NONE")) == ["Cũ", "Sạch"]
    by_name = {i["recipe_name"]: i for i in page(token)["items"]}
    assert by_name["Nguy hiểm"]["allergy_severity"] == "CRITICAL" and by_name["Nguy hiểm"]["allergy_status"] == "OK"
    assert by_name["Cũ"]["allergy_status"] is None          # not checked, which is not the same as clean


def test_filters_combine_and_paginate(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for i in range(6):
        seed(token, f"Cá {i}", score=80, severity="CRITICAL", when=NOW + timedelta(hours=i))
    seed(token, "Cá thấp", score=10, severity="CRITICAL", when=NOW + timedelta(hours=9))
    result = page(token, q="ca", severity="CRITICAL", score_min=50, limit=4, offset=4)
    assert result["total"] == 6 and len(result["items"]) == 2


@pytest.mark.parametrize("sort,expected", [
    ("analyzed_desc", ["C", "B", "A"]), ("analyzed_asc", ["A", "B", "C"]),
    ("score_desc", ["B", "C", "A"]), ("score_asc", ["A", "C", "B"]), ("name_asc", ["A", "B", "C"]),
])
def test_sorting(fake_macros, sort, expected):
    token = fake_macros.create_user("a@example.com")
    seed(token, "A", score=10, when=NOW)
    seed(token, "B", score=90, when=NOW + timedelta(hours=1))
    seed(token, "C", score=50, when=NOW + timedelta(hours=2))
    assert names(page(token, sort=sort)) == expected


def test_one_persons_history_never_appears_in_anothers(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "Của A")
    seed(b, "Của B")
    assert names(page(a)) == ["Của A"] and names(page(b)) == ["Của B"]
    assert page(a, q="của b")["total"] == 0


def test_rows_that_have_no_owner_are_invisible(fake_macros):
    token = fake_macros.create_user("a@example.com")
    with SessionLocal() as db:
        r = Recipe(name="Mồ côi", servings=1)
        db.add(r)
        db.flush()
        db.add(UserRecipeHistory(macros_user_id=None, legacy_user_id="old", recipe_id=r.id, analyzed_at=NOW,
                                 compatibility_score=50, compatibility_tier="x", personalized_metrics={}))
        db.commit()
    assert page(token)["total"] == 0


# --- detail ---------------------------------------------------------------------------------


def test_the_detail_of_an_item_has_the_recipe_and_the_allergy_findings(fake_macros):
    token = fake_macros.create_user("a@example.com")
    hid, rid = seed(token, "Chi tiết", severity="CRITICAL", ingredients=3)
    res = client.get(f"/api/me/history/{hid}", headers=auth(token))
    assert res.status_code == 200
    d = res.json()
    assert d["recipe_name"] == "Chi tiết" and d["ai_explanation"] == "Giải thích"
    assert d["allergy_check"]["highest_severity"] == "CRITICAL" and d["score_before_penalty"] == 88.0
    assert d["penalties"][0]["type"] == "ALLERGY_CAP"
    assert [i["raw_text"] for i in d["recipe"]["ingredients"]] == ["100g thứ 0", "200g thứ 1", "300g thứ 2"] \
        or len(d["recipe"]["ingredients"]) == 3
    assert d["recipe"]["instructions"] == ["Bước 1"] and d["recipe"]["id"] == rid


def test_someone_elses_detail_is_the_same_404_as_a_missing_one(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    hid, _ = seed(a, "Riêng tư")
    theirs = client.get(f"/api/me/history/{hid}", headers=auth(b))
    missing = client.get("/api/me/history/no-such-id", headers=auth(b))
    assert theirs.status_code == missing.status_code == 404 and theirs.json() == missing.json()


# --- summary --------------------------------------------------------------------------------


def test_the_summary_counts_only_my_data(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "1", when=datetime(2026, 1, 1))
    seed(a, "2", when=datetime(2026, 6, 1))
    seed(b, "x")
    with SessionLocal() as db:
        db.add(AgentUsage(macros_user_id=uid(a), day=datetime.now(timezone.utc).date().isoformat(), runs=4))
        db.commit()
    s = client.get("/api/me/data/summary", headers=auth(a)).json()
    assert s["history_count"] == 2 and s["recipe_count"] == 2 and s["agent_runs_today"] == 4
    assert s["oldest_analysis"].startswith("2026-01-01") and s["newest_analysis"].startswith("2026-06-01")
    assert s["agent_daily_limit"] > 0
    empty = client.get("/api/me/data/summary", headers=auth(fake_macros.create_user("c@example.com"))).json()
    assert empty["history_count"] == 0 and empty["oldest_analysis"] is None


# --- bulk delete ----------------------------------------------------------------------------------


def test_bulk_delete_removes_my_items_and_their_recipes(fake_macros):
    token = fake_macros.create_user("a@example.com")
    made = [seed(token, f"M{i}") for i in range(4)]
    res = client.post("/api/recipes/history/bulk-delete", headers=auth(token), json={"ids": [made[0][0], made[1][0]]})
    assert res.json() == {"deleted": 2, "recipes_removed": 2}
    assert count_rows(token) == 2 and not recipe_exists(made[0][1]) and recipe_exists(made[2][1])


def test_bulk_delete_silently_skips_what_is_not_mine(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    mine, _ = seed(a, "Của A")
    theirs, their_recipe = seed(b, "Của B")
    res = client.post("/api/recipes/history/bulk-delete", headers=auth(a),
                      json={"ids": [mine, theirs, "no-such-id", mine]})
    assert res.json()["deleted"] == 1                               # no hint which ids were foreign or unknown
    assert count_rows(b) == 1 and recipe_exists(their_recipe)


def test_bulk_delete_bounds(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for ids in ([], [str(i) for i in range(201)]):
        assert client.post("/api/recipes/history/bulk-delete", headers=auth(token), json={"ids": ids}).status_code == 422


# --- export and import ------------------------------------------------------------------------------


def export(token):
    res = client.get("/api/me/data/export", headers=auth(token))
    assert res.status_code == 200, res.text
    return res.json()


def test_the_export_holds_my_analyses_and_nobody_elses(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "Một", when=NOW)
    seed(a, "Hai", when=NOW + timedelta(hours=1), severity="WARNING")
    seed(b, "Của B")
    data = export(a)
    assert data["format"] == "ai-nutrition-analysis" and data["schema_version"] == 1 and data["truncated"] is False
    assert [h["recipe"]["name"] for h in data["history"]] == ["Một", "Hai"]          # oldest first
    assert data["history"][1]["personalized_metrics"]["allergy_check"]["highest_severity"] == "WARNING"
    assert data["history"][0]["analyzed_at"].endswith("Z")
    assert len(data["history"][0]["recipe"]["ingredients"]) == 2


def test_the_export_carries_no_identifiers(fake_macros):
    a = fake_macros.create_user("a@example.com")
    seed(a, "Một")
    blob = str(export(a))
    for forbidden in ("macros_user_id", "legacy_user_id", "a@example.com", "fake-token", "'id'", "recipe_id"):
        assert forbidden not in blob, forbidden


def test_export_then_import_into_another_account_reproduces_the_history(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "Một", score=40, when=NOW, severity="CRITICAL")
    seed(a, "Hai", score=90, when=NOW + timedelta(hours=1))
    bundle = export(a)

    res = client.post("/api/me/data/import", headers=auth(b), json=bundle)
    assert res.status_code == 200 and res.json() == {"imported": 2, "skipped_duplicates": 0, "rejected": 0, "notes_imported": 0, "meal_logs_imported": 0}
    mine = page(b)
    assert names(mine) == ["Hai", "Một"] and count_rows(a) == 2           # B got a copy, A is unchanged
    assert {i["recipe_name"]: i["allergy_severity"] for i in mine["items"]}["Một"] == "CRITICAL"
    detail = client.get(f"/api/me/history/{mine['items'][1]['id']}", headers=auth(b)).json()
    assert len(detail["recipe"]["ingredients"]) == 2 and detail["compatibility_score"] == 40


def test_importing_the_same_file_again_adds_nothing(fake_macros):
    a = fake_macros.create_user("a@example.com")
    seed(a, "Một", when=NOW)
    bundle = export(a)
    assert client.post("/api/me/data/import", headers=auth(a), json=bundle).json() == {
        "imported": 0, "skipped_duplicates": 1, "rejected": 0, "notes_imported": 0, "meal_logs_imported": 0}
    assert count_rows(a) == 1


def test_an_import_is_always_assigned_to_the_sender(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    bundle = export(fake_macros_with_one(a, fake_macros))
    for item in bundle["history"]:
        item.update({"macros_user_id": uid(b), "user_id": "someone", "id": "forced-id", "legacy_user_id": "x"})
        item["recipe"].update({"id": "forced-recipe", "user_id": uid(b)})
    client.post("/api/me/data/import", headers=auth(a), json=bundle)
    assert count_rows(b) == 0 and count_rows(a) >= 1
    ids = [i["id"] for i in page(a)["items"]]
    assert "forced-id" not in ids
    with SessionLocal() as db:
        assert db.get(Recipe, "forced-recipe") is None


def fake_macros_with_one(token, fake_macros):
    seed(token, "Nguồn", when=NOW + timedelta(days=3))
    return token


def test_bad_entries_are_counted_and_skipped_not_fatal(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "Tốt", when=NOW)
    good = export(a)["history"][0]
    broken = [
        {**copy.deepcopy(good), "compatibility_score": 150},                        # out of range
        {**copy.deepcopy(good), "analyzed_at": "not a date"},
        {k: v for k, v in good.items() if k != "recipe"},                           # no recipe
        {**copy.deepcopy(good), "recipe": {**good["recipe"], "name": ""}},          # empty name
        {**copy.deepcopy(good), "recipe": {**good["recipe"], "ingredients": [{"raw_text": "x" * 600}]}},
        "not even an object",
        {**copy.deepcopy(good), "servings_analyzed": 0},
    ]
    bundle = {"format": "ai-nutrition-analysis", "schema_version": 1, "history": [good, *broken]}
    res = client.post("/api/me/data/import", headers=auth(b), json=bundle)
    assert res.status_code == 200 and res.json() == {"imported": 1, "skipped_duplicates": 0, "rejected": len(broken), "notes_imported": 0, "meal_logs_imported": 0}


@pytest.mark.parametrize("bundle", [
    {"format": "something-else", "schema_version": 1, "history": []},
    {"format": "ai-nutrition-analysis", "schema_version": 2, "history": []},
    {"format": "ai-nutrition-analysis", "history": []},
    {"format": "ai-nutrition-analysis", "schema_version": 1},
    {"format": "ai-nutrition-analysis", "schema_version": 1, "history": "nope"},
    {"format": "ai-nutrition-analysis", "schema_version": 1, "history": [{}] * (MAX_IMPORT_ITEMS + 1)},
    [],
])
def test_a_file_of_the_wrong_shape_is_refused_outright(fake_macros, bundle):
    token = fake_macros.create_user("a@example.com")
    assert client.post("/api/me/data/import", headers=auth(token), json=bundle).status_code == 422


def test_an_oversized_upload_is_refused_before_it_is_read(fake_macros):
    token = fake_macros.create_user("a@example.com")
    body = '{"format":"ai-nutrition-analysis","schema_version":1,"history":[],"pad":"' + "x" * (9 * 1024 * 1024) + '"}'
    res = client.post("/api/me/data/import", headers={**auth(token), "Content-Type": "application/json"}, content=body)
    assert res.status_code == 413


def test_oversized_metrics_are_dropped_not_stored(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "Lớn", when=NOW)
    item = export(a)["history"][0]
    item["personalized_metrics"] = {"blob": "x" * 30_000}
    client.post("/api/me/data/import", headers=auth(b), json={
        "format": "ai-nutrition-analysis", "schema_version": 1, "history": [item]})
    with SessionLocal() as db:
        row = db.query(UserRecipeHistory).filter(UserRecipeHistory.macros_user_id == uid(b)).one()
        assert row.personalized_metrics == {}


def test_html_in_an_imported_name_is_stored_as_plain_text(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    seed(a, "x", when=NOW)
    item = export(a)["history"][0]
    item["recipe"]["name"] = "<img src=x onerror=alert(1)>"
    client.post("/api/me/data/import", headers=auth(b), json={
        "format": "ai-nutrition-analysis", "schema_version": 1, "history": [item]})
    assert names(page(b)) == ["<img src=x onerror=alert(1)>"]      # stored verbatim; the clients render text only


# --- erase everything -------------------------------------------------------------------------------------


def test_deleting_my_data_needs_the_confirmation_word(fake_macros):
    token = fake_macros.create_user("a@example.com")
    seed(token, "Giữ")
    for body in ({"confirm": ""}, {"confirm": "yes"}, {"confirm": "XOA TAT CA"}):
        assert client.request("DELETE", "/api/me/data", headers=auth(token), json=body).status_code == 400
    assert client.request("DELETE", "/api/me/data", headers=auth(token), json={}).status_code == 422
    assert client.request("DELETE", "/api/me/data", headers=auth(token)).status_code == 422
    assert count_rows(token) == 1


def test_deleting_my_data_removes_history_recipes_and_counters_but_only_mine(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    mine = [seed(a, f"A{i}") for i in range(3)]
    theirs_h, theirs_r = seed(b, "B")
    day = datetime.now(timezone.utc).date().isoformat()
    with SessionLocal() as db:
        db.add_all([AgentUsage(macros_user_id=uid(a), day=day, runs=2), AgentUsage(macros_user_id=uid(b), day=day, runs=1)])
        db.commit()

    res = client.request("DELETE", "/api/me/data", headers=auth(a), json={"confirm": "xoa"})
    assert res.status_code == 200
    assert res.json() == {"history_removed": 3, "recipes_removed": 3, "agent_counters_removed": 1, "notes_removed": 0, "meal_logs_removed": 0, "meal_plan_removed": 0}
    assert count_rows(a) == 0 and not any(recipe_exists(r) for _, r in mine)
    assert count_rows(b) == 1 and recipe_exists(theirs_r)
    with SessionLocal() as db:
        assert db.query(AgentUsage).filter(AgentUsage.macros_user_id == uid(b)).count() == 1


def test_a_recipe_still_in_another_history_survives_my_erase(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    _, rid = seed(a, "Dùng chung")
    with SessionLocal() as db:
        db.add(UserRecipeHistory(macros_user_id=uid(b), recipe_id=rid, analyzed_at=NOW, compatibility_score=50,
                                 compatibility_tier="x", personalized_metrics={}))
        db.commit()
    res = client.request("DELETE", "/api/me/data", headers=auth(a), json={"confirm": "XOA"})
    assert res.json()["recipes_removed"] == 0 and recipe_exists(rid)


# --- rate limits ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("action,call,limit", [
    ("export", lambda t: client.get("/api/me/data/export", headers=auth(t)), 2),
    ("import", lambda t: client.post("/api/me/data/import", headers=auth(t), json={
        "format": "ai-nutrition-analysis", "schema_version": 1, "history": []}), 2),
    ("bulk_delete", lambda t: client.post("/api/recipes/history/bulk-delete", headers=auth(t), json={"ids": ["x"]}), 2),
    ("delete_all", lambda t: client.request("DELETE", "/api/me/data", headers=auth(t), json={"confirm": "XOA"}), 2),
])
def test_bulk_operations_have_an_hourly_allowance(fake_macros, monkeypatch, action, call, limit):
    monkeypatch.setitem(rate_limiter.LIMITS, action, limit)
    token = fake_macros.create_user(f"{action}@example.com")
    assert [call(token).status_code for _ in range(limit)] == [200] * limit
    blocked = call(token)
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0
    other = fake_macros.create_user(f"{action}-other@example.com")
    assert call(other).status_code == 200                           # someone else's allowance is untouched


def test_a_refused_confirmation_does_not_use_up_the_allowance(fake_macros, monkeypatch):
    monkeypatch.setitem(rate_limiter.LIMITS, "delete_all", 1)
    token = fake_macros.create_user("a@example.com")
    assert client.request("DELETE", "/api/me/data", headers=auth(token), json={"confirm": "no"}).status_code == 400
    assert client.request("DELETE", "/api/me/data", headers=auth(token), json={"confirm": "XOA"}).status_code == 200


def test_the_limiter_window_slides():
    rate_limiter.reset()
    for i in range(3):
        rate_limiter.check(1, "delete_all", now=100.0 + i)
    with pytest.raises(rate_limiter.TooManyRequests) as e:
        rate_limiter.check(1, "delete_all", now=200.0)
    assert 3300 < e.value.retry_after <= 3600
    rate_limiter.check(1, "delete_all", now=100.0 + 3601)           # the oldest call has aged out


# --- the index ---------------------------------------------------------------------------------------------------


def test_the_paging_index_exists():
    names_ = {ix["name"] for ix in inspect(engine).get_indexes("user_recipe_history")}
    assert "ix_history_user_analyzed" in names_


def test_an_existing_database_gets_the_index_and_running_it_twice_is_harmless(tmp_path):
    old = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with old.begin() as conn:
        conn.execute(text("CREATE TABLE recipes (id VARCHAR(36) PRIMARY KEY, name VARCHAR(255))"))
        conn.execute(text(
            "CREATE TABLE user_recipe_history (id VARCHAR(36) PRIMARY KEY, macros_user_id INTEGER, "
            "legacy_user_id VARCHAR(36), recipe_id VARCHAR(36) NOT NULL, analyzed_at DATETIME, "
            "servings_analyzed FLOAT, compatibility_score FLOAT NOT NULL, compatibility_tier VARCHAR(50) NOT NULL, "
            "personalized_metrics JSON, ai_explanation TEXT)"))
    assert "ix_history_user_analyzed" not in {i["name"] for i in inspect(old).get_indexes("user_recipe_history")}
    ensure_indexes(old)
    ensure_indexes(old)
    assert "ix_history_user_analyzed" in {i["name"] for i in inspect(old).get_indexes("user_recipe_history")}


def test_a_legacy_table_is_converted_before_it_is_indexed(tmp_path):
    old = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    with old.begin() as conn:
        conn.execute(text("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)"))
        conn.execute(text("CREATE TABLE recipes (id VARCHAR(36) PRIMARY KEY, name VARCHAR(255))"))
        conn.execute(text(
            "CREATE TABLE user_recipe_history (id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL, "
            "recipe_id VARCHAR(36) NOT NULL, analyzed_at DATETIME, servings_analyzed FLOAT, "
            "compatibility_score FLOAT NOT NULL, compatibility_tier VARCHAR(50) NOT NULL, "
            "personalized_metrics JSON, ai_explanation TEXT)"))
    ensure_indexes(old)                                  # legacy layout: leaves it alone
    assert migrate_history_to_macros_user_id(old) is True
    ensure_indexes(old)
    assert "ix_history_user_analyzed" in {i["name"] for i in inspect(old).get_indexes("user_recipe_history")}
