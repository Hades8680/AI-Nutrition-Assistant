"""Re-analysing an entry (another serving size, or reopening it from history)
updates that entry instead of adding a new one to the history."""
import uuid

from fastapi.testclient import TestClient

from app.main import app
from conftest import signup_token

client = TestClient(app)

RECIPE = {
    "name": "Cá kho",
    "source_url": "https://example.com/ca-kho",
    "raw_ingredients_text": ["800g cá basa", "2 muỗng canh nước mắm"],
    "servings": 4,
}


def _headers():
    return {"Authorization": f"Bearer {signup_token(f'reanalyse_{uuid.uuid4().hex[:8]}@example.com')}"}


def _history(h):
    return client.get("/api/recipes/history", headers=h).json()


def test_a_serving_change_updates_the_same_history_entry():
    h = _headers()
    first = client.post("/api/recipes/analyze", headers=h, json={**RECIPE, "selected_serving": 4}).json()
    assert first["history_id"]
    for serving in (3.5, 3, 2):
        again = client.post("/api/recipes/analyze", headers=h,
                            json={**RECIPE, "selected_serving": serving, "update_history_id": first["history_id"]}).json()
        assert again["history_id"] == first["history_id"]
        assert again["recipe_id"] == first["recipe_id"]
    rows = _history(h)
    assert len(rows) == 1
    assert rows[0]["servings_analyzed"] == 2


def test_without_an_id_every_analysis_is_still_recorded():
    h = _headers()
    client.post("/api/recipes/analyze", headers=h, json=RECIPE)
    client.post("/api/recipes/analyze", headers=h, json=RECIPE)
    assert len(_history(h)) == 2


def test_an_id_for_another_recipe_or_another_user_adds_a_new_entry():
    h1, h2 = _headers(), _headers()
    mine = client.post("/api/recipes/analyze", headers=h1, json=RECIPE).json()
    # Someone else's id: ignored, their entry untouched.
    theirs = client.post("/api/recipes/analyze", headers=h2,
                         json={**RECIPE, "update_history_id": mine["history_id"]}).json()
    assert theirs["history_id"] != mine["history_id"]
    assert len(_history(h1)) == 1 and len(_history(h2)) == 1
    # Same user, different recipe: a new entry, the old one keeps its recipe.
    other = client.post("/api/recipes/analyze", headers=h1,
                        json={**RECIPE, "name": "Cá chiên", "update_history_id": mine["history_id"]}).json()
    assert other["history_id"] != mine["history_id"]
    names = sorted(r["recipe_name"] for r in _history(h1))
    assert names == ["Cá chiên", "Cá kho"]


def test_history_times_carry_their_time_zone():
    h = _headers()
    client.post("/api/recipes/analyze", headers=h, json=RECIPE)
    stamp = _history(h)[0]["analyzed_at"]
    assert stamp.endswith("Z") or stamp.endswith("+00:00"), stamp
