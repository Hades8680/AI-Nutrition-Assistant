"""P0 of the data-management plan: nobody reads another person's recipe, and deleting
history does not leave their recipes behind."""
import os
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
import cleanup_orphan_recipes as sweep  # noqa: E402

client = TestClient(app)
LINES = ["200g chicken breast", "100g brown rice"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def analyze(token, lines=LINES, name="Test"):
    res = client.post("/api/recipes/analyze", headers=auth(token),
                      json={"name": name, "servings": 1, "raw_ingredients_text": lines})
    assert res.status_code == 200, res.text
    return res.json()["recipe_id"]


def recipe_exists(recipe_id):
    with SessionLocal() as db:
        return db.get(Recipe, recipe_id) is not None


def ingredient_count(recipe_id):
    with SessionLocal() as db:
        return db.query(RecipeIngredient).filter(RecipeIngredient.recipe_id == recipe_id).count()


def history_id(token, recipe_id):
    rows = client.get("/api/recipes/history", headers=auth(token)).json()
    return next(r["id"] for r in rows if r["recipe_id"] == recipe_id)


# --- Nobody reads someone else's recipe ----------------------------------------------------


def test_the_recipe_endpoints_require_a_login(fake_macros):
    token = fake_macros.create_user("a@example.com")
    rid = analyze(token)
    for method, path in [("get", f"/api/recipes/{rid}"), ("get", f"/api/recipes/{rid}/export"),
                         ("post", f"/api/recipes/{rid}/log-meal"), ("get", f"/api/recipes/{rid}/substitutions")]:
        assert getattr(client, method)(path).status_code == 401, path


def test_the_owner_can_still_read_export_and_log_their_recipe(fake_macros):
    token = fake_macros.create_user("a@example.com")
    rid = analyze(token)
    assert client.get(f"/api/recipes/{rid}", headers=auth(token)).status_code == 200
    assert client.get(f"/api/recipes/{rid}/export?format=json", headers=auth(token)).status_code == 200
    assert client.get(f"/api/recipes/{rid}/substitutions", headers=auth(token)).status_code == 200
    assert client.post(f"/api/recipes/{rid}/log-meal", headers=auth(token), json={"servings": 1}).status_code == 200


def test_another_user_gets_the_same_404_as_for_a_recipe_that_does_not_exist(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    rid = analyze(a)

    for method, path, kwargs in [
        ("get", f"/api/recipes/{rid}", {}),
        ("get", f"/api/recipes/{rid}/export?format=json", {}),
        ("post", f"/api/recipes/{rid}/log-meal", {"json": {"servings": 1}}),
        ("get", f"/api/recipes/{rid}/substitutions", {}),
    ]:
        theirs = getattr(client, method)(path, headers=auth(b), **kwargs)
        missing = getattr(client, method)(path.replace(rid, "no-such-recipe"), headers=auth(b), **kwargs)
        assert theirs.status_code == missing.status_code == 404, path
        assert theirs.json() == missing.json(), path   # no hint that the id exists


def test_logging_someone_elses_recipe_writes_nothing_to_macros(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    rid = analyze(a)
    client.post(f"/api/recipes/{rid}/log-meal", headers=auth(b), json={"servings": 1})
    assert fake_macros.meals == []


# --- Deleting history takes the recipe with it ------------------------------------------------


def test_deleting_one_history_item_removes_its_recipe_and_ingredient_lines(fake_macros):
    token = fake_macros.create_user("a@example.com")
    rid = analyze(token)
    assert recipe_exists(rid) and ingredient_count(rid) > 0

    res = client.delete(f"/api/recipes/history/{history_id(token, rid)}", headers=auth(token))
    assert res.status_code == 200 and res.json()["recipes_removed"] == 1
    assert not recipe_exists(rid) and ingredient_count(rid) == 0


def test_a_recipe_still_in_someone_elses_history_is_kept(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    rid = analyze(a)
    # Give B a history row for the same recipe (what sharing or an import would do).
    with SessionLocal() as db:
        db.add(UserRecipeHistory(
            macros_user_id=int(b.removeprefix("fake-token-")), recipe_id=rid,
            compatibility_score=50, compatibility_tier="Khá phù hợp", personalized_metrics={}))
        db.commit()

    client.delete(f"/api/recipes/history/{history_id(a, rid)}", headers=auth(a))
    assert recipe_exists(rid) and ingredient_count(rid) > 0          # B still has it

    client.delete(f"/api/recipes/history/{history_id(b, rid)}", headers=auth(b))
    assert not recipe_exists(rid)                                    # last one gone: recipe goes


def test_clearing_all_history_removes_my_recipes_but_not_anyone_elses(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    mine = [analyze(a, name=f"A{i}") for i in range(3)]
    theirs = analyze(b, name="B")

    res = client.delete("/api/recipes/history", headers=auth(a))
    assert res.status_code == 200
    assert res.json()["history_removed"] == 3 and res.json()["recipes_removed"] == 3
    assert not any(recipe_exists(r) for r in mine)
    assert recipe_exists(theirs) and ingredient_count(theirs) > 0
    assert len(client.get("/api/recipes/history", headers=auth(b)).json()) == 1


def test_a_failed_delete_of_someone_elses_history_item_changes_nothing(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    rid = analyze(a)
    hid = history_id(a, rid)
    assert client.delete(f"/api/recipes/history/{hid}", headers=auth(b)).status_code == 404
    assert recipe_exists(rid)
    assert len(client.get("/api/recipes/history", headers=auth(a)).json()) == 1


def test_clearing_an_empty_history_is_fine(fake_macros):
    token = fake_macros.create_user("a@example.com")
    res = client.delete("/api/recipes/history", headers=auth(token))
    assert res.status_code == 200 and res.json()["recipes_removed"] == 0


# --- The one-off sweep for data that predates the fix ------------------------------------------------


@pytest.fixture
def old_database(tmp_path):
    path = tmp_path / "old.db"
    c = sqlite3.connect(path)
    c.executescript("""
        CREATE TABLE recipes (id VARCHAR(36) PRIMARY KEY, name VARCHAR(255));
        CREATE TABLE recipe_ingredients (id VARCHAR(36) PRIMARY KEY, recipe_id VARCHAR(36), raw_text TEXT);
        CREATE TABLE user_recipe_history (id VARCHAR(36) PRIMARY KEY, recipe_id VARCHAR(36), macros_user_id INTEGER);
        INSERT INTO recipes VALUES ('kept', 'owned'), ('kept-unowned', 'history with no owner'), ('orphan-1', 'x'), ('orphan-2', 'y');
        INSERT INTO recipe_ingredients VALUES ('i1','kept','a'), ('i2','orphan-1','b'), ('i3','orphan-1','c'), ('i4','orphan-2','d');
        INSERT INTO user_recipe_history VALUES ('h1','kept',7), ('h2','kept-unowned',NULL);
    """)
    c.commit()
    c.close()
    return path


def _ids(path, table):
    c = sqlite3.connect(path)
    out = {r[0] for r in c.execute(f"SELECT id FROM {table}")}
    c.close()
    return out


def test_the_sweep_reports_by_default_and_writes_nothing(old_database):
    report = sweep.run(old_database)
    assert report["applied"] is False
    assert report["orphan_recipes"] == 2 and report["orphan_ingredient_lines"] == 3
    assert report["history_without_owner_kept"] == 1
    assert _ids(old_database, "recipes") == {"kept", "kept-unowned", "orphan-1", "orphan-2"}


def test_apply_deletes_only_orphans_and_makes_a_backup_first(old_database):
    report = sweep.run(old_database, apply=True)
    assert _ids(old_database, "recipes") == {"kept", "kept-unowned"}       # an unowned history row still protects
    assert _ids(old_database, "recipe_ingredients") == {"i1"}
    assert report["backup"] and os.path.exists(report["backup"])
    assert _ids(report["backup"], "recipes") == {"kept", "kept-unowned", "orphan-1", "orphan-2"}


def test_running_the_sweep_twice_is_harmless(old_database):
    sweep.run(old_database, apply=True)
    again = sweep.run(old_database, apply=True)
    assert again["orphan_recipes"] == 0 and again["backup"] is None


def test_the_sweep_refuses_a_database_that_is_not_ours(tmp_path):
    other = tmp_path / "other.db"
    c = sqlite3.connect(other)
    c.execute("CREATE TABLE users (id INTEGER)")
    c.commit()
    c.close()
    with pytest.raises(SystemExit, match="missing tables"):
        sweep.run(other, apply=True)
    with pytest.raises(SystemExit, match="not found"):
        sweep.run(tmp_path / "nope.db")
