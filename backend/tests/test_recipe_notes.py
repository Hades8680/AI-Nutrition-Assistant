"""Recipe management: analyses grouped into recipes, and the person's favourite/tags/note on each."""
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.recipe import Recipe, UserRecipeHistory
from app.models.recipe_note import UserRecipeNote
from app.services.recipe_groups import clean_tags, recipe_key

client = TestClient(app)
T0 = datetime(2026, 11, 1, 12, 0, 0)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def uid(token):
    return int(token.removeprefix("fake-token-"))


def seed(token, name, url, score=70.0, when=T0):
    with SessionLocal() as db:
        recipe = Recipe(name=name, source_url=url, servings=2, instructions=[],
                        total_calories=800, total_protein=40, total_carbs=90, total_fat=20)
        db.add(recipe)
        db.flush()
        history = UserRecipeHistory(
            macros_user_id=uid(token), recipe_id=recipe.id, analyzed_at=when, servings_analyzed=1.0,
            compatibility_score=score, compatibility_tier="Phù hợp",
            personalized_metrics={"calories": {"value": 400.0}, "protein": {"value": 20.0}})
        db.add(history)
        db.commit()
        return history.id, recipe.id


def recipes(token, **params):
    res = client.get("/api/me/recipes", headers=auth(token), params=params)
    assert res.status_code == 200, res.text
    return res.json()


def put_note(token, **body):
    return client.put("/api/me/recipes/note", headers=auth(token), json=body)


def note_rows(token):
    with SessionLocal() as db:
        return db.query(UserRecipeNote).filter(UserRecipeNote.macros_user_id == uid(token)).count()


# --- the key --------------------------------------------------------------------------------


def test_recipe_key_treats_cosmetic_url_differences_as_the_same_page():
    base = recipe_key("https://Example.com/pho-bo", "x")
    assert recipe_key("http://example.com/pho-bo/", "y") == base
    assert recipe_key("https://example.com/pho-bo#comments", None) == base
    assert recipe_key("https://example.com/pho-bo?utm_source=fb&fbclid=1", None) == base
    assert recipe_key("https://example.com/pho-bo?id=2", None) != base
    assert recipe_key("https://example.com/bun-cha", None) != base


def test_recipe_key_falls_back_to_the_name_without_a_usable_url():
    assert recipe_key(None, "Phở  Bò!") == recipe_key("", "phở bò") == "name:phở bò"
    assert recipe_key("javascript:alert(1)", "Phở bò") == "name:phở bò"


def test_clean_tags_trims_dedupes_and_caps():
    assert clean_tags(["  Bữa  sáng ", "bữa sáng", "", "Nhanh", "x" * 50], 3, 10) == ["Bữa sáng", "Nhanh", "x" * 10]


# --- listing --------------------------------------------------------------------------------


def test_the_recipe_endpoints_require_a_login():
    assert client.get("/api/me/recipes").status_code == 401
    assert client.put("/api/me/recipes/note", json={"key": "x"}).status_code == 401
    assert client.post("/api/me/recipes/delete", json={"keys": ["x"]}).status_code == 401


def test_analyses_of_the_same_page_are_one_recipe_showing_the_latest(fake_macros):
    token = fake_macros.create_user("group@example.com")
    seed(token, "Phở bò (cũ)", "http://example.com/pho/", score=50, when=T0)
    latest_id, _ = seed(token, "Phở bò", "https://example.com/pho", score=80, when=T0 + timedelta(days=2))
    seed(token, "Phở bò", "https://example.com/pho#x", score=60, when=T0 + timedelta(days=1))
    seed(token, "Bún chả", "https://example.com/bun", when=T0 + timedelta(days=3))
    seed(token, "Cơm nhà", None, when=T0)
    seed(token, "cơm  nhà", None, when=T0 + timedelta(hours=1))

    page = recipes(token)
    assert page["total"] == 3
    by_name = {i["name"]: i for i in page["items"]}
    pho = by_name["Phở bò"]
    assert pho["analyses"] == 3
    assert pho["latest_history_id"] == latest_id
    assert pho["latest_score"] == 80
    assert by_name["cơm  nhà"]["analyses"] == 2
    assert [i["name"] for i in page["items"]] == ["Bún chả", "Phở bò", "cơm  nhà"]  # newest first
    assert [i["name"] for i in recipes(token, sort="count")["items"]][0] == "Phở bò"


def test_someone_elses_recipes_are_not_listed(fake_macros):
    a = fake_macros.create_user("owner-a@example.com")
    b = fake_macros.create_user("owner-b@example.com")
    seed(a, "Bí mật", "https://example.com/secret")
    assert recipes(b)["total"] == 0


# --- notes ----------------------------------------------------------------------------------


def test_favourite_tags_and_note_are_saved_filterable_and_counted(fake_macros):
    token = fake_macros.create_user("notes@example.com")
    seed(token, "Phở bò", "https://example.com/pho")
    seed(token, "Bún chả", "https://example.com/bun")
    key = recipe_key("https://example.com/pho", None)

    res = put_note(token, key=key, favorite=True, tags=[" Bữa sáng ", "bữa sáng", "Nhanh"], note="  ít hành  ")
    assert res.status_code == 200, res.text
    assert res.json()["tags"] == ["Bữa sáng", "Nhanh"]
    assert res.json()["note"] == "ít hành"

    page = recipes(token)
    pho = next(i for i in page["items"] if i["key"] == key)
    assert pho["favorite"] is True and pho["tags"] == ["Bữa sáng", "Nhanh"] and pho["note"] == "ít hành"
    assert page["favorites"] == 1
    assert {t["tag"]: t["count"] for t in page["tags"]} == {"Bữa sáng": 1, "Nhanh": 1}

    assert [i["name"] for i in recipes(token, favorite=True)["items"]] == ["Phở bò"]
    assert [i["name"] for i in recipes(token, favorite=False)["items"]] == ["Bún chả"]
    assert [i["name"] for i in recipes(token, tag="bữa SÁNG")["items"]] == ["Phở bò"]
    assert [i["name"] for i in recipes(token, q="it hanh")["items"]] == ["Phở bò"]  # note text, accent-insensitive


def test_a_partial_update_keeps_the_other_fields_and_clearing_all_removes_the_row(fake_macros):
    token = fake_macros.create_user("partial@example.com")
    seed(token, "Phở bò", "https://example.com/pho")
    key = recipe_key("https://example.com/pho", None)
    put_note(token, key=key, favorite=True, note="ghi chú")
    assert put_note(token, key=key, tags=["Tối"]).json() | {"updated_at": None} == {
        "key": key, "favorite": True, "tags": ["Tối"], "note": "ghi chú", "updated_at": None}
    assert note_rows(token) == 1
    put_note(token, key=key, favorite=False, tags=[], note="")
    assert note_rows(token) == 0
    assert recipes(token)["items"][0]["favorite"] is False


def test_a_note_on_a_recipe_you_do_not_have_is_404(fake_macros):
    a = fake_macros.create_user("note-a@example.com")
    b = fake_macros.create_user("note-b@example.com")
    seed(a, "Phở bò", "https://example.com/pho")
    key = recipe_key("https://example.com/pho", None)
    assert put_note(b, key=key, favorite=True).status_code == 404
    assert put_note(a, key="url:https://example.com/none", favorite=True).status_code == 404
    assert note_rows(b) == 0


def test_a_note_survives_analysing_the_page_again(fake_macros):
    token = fake_macros.create_user("again@example.com")
    seed(token, "Phở bò", "https://example.com/pho")
    key = recipe_key("https://example.com/pho", None)
    put_note(token, key=key, favorite=True)
    seed(token, "Phở bò mới", "https://example.com/pho/", when=T0 + timedelta(days=1))
    item = recipes(token)["items"][0]
    assert item["name"] == "Phở bò mới" and item["analyses"] == 2 and item["favorite"] is True


# --- deleting -------------------------------------------------------------------------------


def test_deleting_a_recipe_removes_every_analysis_and_the_note_but_not_someone_elses(fake_macros):
    a = fake_macros.create_user("del-a@example.com")
    b = fake_macros.create_user("del-b@example.com")
    _, r1 = seed(a, "Phở bò", "https://example.com/pho")
    _, r2 = seed(a, "Phở bò", "https://example.com/pho", when=T0 + timedelta(days=1))
    seed(a, "Bún chả", "https://example.com/bun")
    seed(b, "Phở bò", "https://example.com/pho")
    key = recipe_key("https://example.com/pho", None)
    put_note(a, key=key, favorite=True)
    put_note(b, key=key, favorite=True)

    res = client.post("/api/me/recipes/delete", headers=auth(a), json={"keys": [key, "url:https://nope.example"]})
    assert res.status_code == 200, res.text
    assert res.json() == {"recipes_deleted": 1, "history_removed": 2, "recipes_removed": 2, "notes_removed": 1}
    assert [i["name"] for i in recipes(a)["items"]] == ["Bún chả"]
    with SessionLocal() as db:
        assert db.get(Recipe, r1) is None and db.get(Recipe, r2) is None
    assert recipes(b)["items"][0]["favorite"] is True


def test_deleting_history_drops_a_note_only_with_the_last_analysis(fake_macros):
    token = fake_macros.create_user("hist-del@example.com")
    h1, _ = seed(token, "Phở bò", "https://example.com/pho")
    h2, _ = seed(token, "Phở bò", "https://example.com/pho", when=T0 + timedelta(days=1))
    put_note(token, key=recipe_key("https://example.com/pho", None), note="giữ")
    assert client.delete(f"/api/recipes/history/{h1}", headers=auth(token)).status_code == 200
    assert note_rows(token) == 1
    assert client.post("/api/recipes/history/bulk-delete", headers=auth(token), json={"ids": [h2]}).status_code == 200
    assert note_rows(token) == 0


def test_delete_all_my_data_removes_notes(fake_macros):
    token = fake_macros.create_user("wipe-notes@example.com")
    seed(token, "Phở bò", "https://example.com/pho")
    put_note(token, key=recipe_key("https://example.com/pho", None), favorite=True)
    res = client.request("DELETE", "/api/me/data", headers=auth(token), json={"confirm": "XOA"})
    assert res.status_code == 200 and res.json()["notes_removed"] == 1
    assert note_rows(token) == 0


# --- backup ---------------------------------------------------------------------------------


def test_notes_travel_with_an_export_and_merge_on_import(fake_macros):
    a = fake_macros.create_user("exp-notes-a@example.com")
    b = fake_macros.create_user("exp-notes-b@example.com")
    seed(a, "Phở bò", "https://example.com/pho")
    key = recipe_key("https://example.com/pho", None)
    put_note(a, key=key, favorite=True, tags=["Sáng"], note="từ A")

    bundle = client.get("/api/me/data/export", headers=auth(a)).json()
    assert bundle["recipe_notes"] == [{"key": key, "favorite": True, "tags": ["Sáng"], "note": "từ A"}]
    # A note for a recipe that is not in the file is dropped, not attached to nothing.
    bundle["recipe_notes"].append({"key": "url:https://example.com/other", "favorite": True})

    seed(b, "Phở bò", "https://example.com/pho")
    put_note(b, key=key, tags=["Tối"], note="của B")
    res = client.post("/api/me/data/import", headers=auth(b), json=bundle)
    assert res.status_code == 200, res.text
    assert res.json()["notes_imported"] == 1
    item = recipes(b)["items"][0]
    assert item["favorite"] is True
    assert item["tags"] == ["Tối", "Sáng"]
    assert item["note"] == "của B"  # what B already wrote is kept


def test_an_old_backup_without_notes_still_imports(fake_macros):
    a = fake_macros.create_user("old-backup-a@example.com")
    b = fake_macros.create_user("old-backup-b@example.com")
    seed(a, "Phở bò", "https://example.com/pho")
    bundle = client.get("/api/me/data/export", headers=auth(a)).json()
    del bundle["recipe_notes"]
    res = client.post("/api/me/data/import", headers=auth(b), json=bundle)
    assert res.status_code == 200 and res.json()["imported"] == 1 and res.json()["notes_imported"] == 0
