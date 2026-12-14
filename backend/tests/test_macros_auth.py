"""Authentication and profile data delegated to Macros-Calculator.

The AI backend keeps no accounts: every request is checked against Macros with
the caller's own token, and the profile is read from (and saved to) Macros.
`fake_macros` (tests/conftest.py) stands in for the Macros API.
"""
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.core import macros_auth
from app.core.config import settings
from app.core.database import engine
from app.core.schema_migrations import migrate_history_to_macros_user_id
from app.main import app

client = TestClient(app)

RECIPE = {"name": "Salmon", "servings": 1, "raw_ingredients_text": ["200g salmon"]}


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# --- Token handling ------------------------------------------------------------


def test_a_request_without_a_token_is_401():
    assert client.get("/api/users/me/profile").status_code == 401


def test_an_unknown_token_is_401():
    assert client.get("/api/users/me/profile", headers=auth("garbage")).status_code == 401


def test_a_macros_outage_is_503_not_401(fake_macros):
    token = fake_macros.create_user("a@example.com")
    fake_macros.down = True
    response = client.get("/api/users/me/profile", headers=auth(token))
    # 401 would make the extension discard a perfectly good token.
    assert response.status_code == 503


def test_a_revoked_token_stops_working_when_the_cache_is_off(fake_macros, monkeypatch):
    monkeypatch.setattr(settings, "MACROS_AUTH_CACHE_TTL_S", 0)
    token = fake_macros.create_user("a@example.com")
    assert client.get("/api/users/me/profile", headers=auth(token)).status_code == 200

    fake_macros.revoked.add(token)
    assert client.get("/api/users/me/profile", headers=auth(token)).status_code == 401


def test_verified_tokens_are_cached_for_a_burst_of_requests(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for _ in range(3):
        assert client.get("/api/users/me/profile", headers=auth(token)).status_code == 200
    assert fake_macros.calls.count("verify_token") == 1


def test_the_profile_is_read_fresh_every_time_by_default(fake_macros):
    """An allergy saved straight into Macros must count for the very next request."""
    token = fake_macros.create_user("a@example.com")
    for _ in range(3):
        assert client.get("/api/users/me/profile", headers=auth(token)).status_code == 200
    assert fake_macros.calls.count("get_settings") == 3


def test_the_profile_cache_can_be_switched_on(fake_macros, monkeypatch):
    monkeypatch.setattr(settings, "MACROS_PROFILE_CACHE_TTL_S", 30)
    token = fake_macros.create_user("a@example.com")
    for _ in range(3):
        assert client.get("/api/users/me/profile", headers=auth(token)).status_code == 200
    assert fake_macros.calls.count("get_settings") == 1


def test_invalidate_forgets_a_token(fake_macros):
    token = fake_macros.create_user("a@example.com")
    client.get("/api/users/me/profile", headers=auth(token))
    macros_auth.invalidate(token)
    client.get("/api/users/me/profile", headers=auth(token))
    assert fake_macros.calls.count("verify_token") == 2


# --- No credentials pass through this service ----------------------------------------


def test_this_service_has_no_login_or_register_endpoint():
    for path in ("/api/auth/login", "/api/auth/register"):
        assert client.post(path, json={"email": "a@example.com", "password": "password123"}).status_code in (404, 405)


def test_no_user_tables_exist_any_more():
    tables = set(inspect(engine).get_table_names())
    assert not tables & {"users", "user_profiles", "nutrition_profiles"}


# --- Profile is read from Macros -------------------------------------------------


def test_the_profile_comes_from_macros(fake_macros):
    token = fake_macros.create_user(
        "a@example.com",
        height_cm=181.0, birth_date="1990-05-04", sex="female", activity_level="active",
        goal_rate_kg_per_week=-0.4, calorie_goal=1800.0,
        allergies=["tôm"], health_conditions=["gout"], disliked_foods=["hành"],
    )
    profile = client.get("/api/users/me/profile", headers=auth(token)).json()
    assert profile["height_cm"] == 181.0
    assert profile["sex"] == "female"
    # Macros "active" (x1.725) is this service's "very_active" (x1.725).
    assert profile["activity_level"] == "very_active"
    assert profile["goal"] == "moderate_weight_loss"
    assert profile["allergies"] == ["tôm"]
    assert profile["health_conditions"] == ["gout"]
    assert profile["disliked_foods"] == ["hành"]
    nutrition = client.get("/api/users/me/nutrition-profile", headers=auth(token)).json()
    assert nutrition["daily_calories"] == 1800.0


def test_each_user_sees_only_their_own_profile(fake_macros):
    a = fake_macros.create_user("a@example.com", allergies=["tôm"])
    b = fake_macros.create_user("b@example.com", allergies=["sữa"])
    assert client.get("/api/users/me/profile", headers=auth(a)).json()["allergies"] == ["tôm"]
    assert client.get("/api/users/me/profile", headers=auth(b)).json()["allergies"] == ["sữa"]


def test_analysis_uses_the_targets_stored_in_macros(fake_macros):
    token = fake_macros.create_user("a@example.com", calorie_goal=3000.0, protein_goal=200.0)
    res = client.post("/api/recipes/analyze", headers=auth(token), json=RECIPE)
    assert res.status_code == 200
    analysis = res.json()["personalized_analysis"]
    assert analysis["calories"]["daily_target"] == 3000.0
    assert analysis["protein"]["daily_target"] == 200.0


# --- Saving the profile writes to Macros ---------------------------------------------


def _put(token, **overrides):
    body = {"age": 30, "sex": "male", "height_cm": 180, "weight_kg": 80,
            "activity_level": "moderately_active", "goal": "maintenance", **overrides}
    return client.put("/api/users/me/profile", headers=auth(token), json=body)


def test_saving_a_profile_does_not_wipe_lists_the_client_did_not_send(fake_macros):
    token = fake_macros.create_user(
        "a@example.com", health_conditions=["gout"], disliked_foods=["hành"]
    )
    res = _put(token, allergies=["sữa"])
    assert res.status_code == 200
    stored = fake_macros.settings_of(token)
    assert stored["allergies"] == ["sữa"]
    assert stored["health_conditions"] == ["gout"]
    assert stored["disliked_foods"] == ["hành"]


def test_saving_a_profile_keeps_settings_it_does_not_own(fake_macros):
    token = fake_macros.create_user("a@example.com", steps_goal=9000, water_goal_ml=2500.0)
    _put(token)
    stored = fake_macros.settings_of(token)
    assert stored["steps_goal"] == 9000
    assert stored["water_goal_ml"] == 2500.0


def test_saving_translates_activity_into_macros_vocabulary(fake_macros):
    token = fake_macros.create_user("a@example.com")
    _put(token, activity_level="extra_active")
    assert fake_macros.settings_of(token)["activity_level"] == "very_active"
    _put(token, activity_level="very_active")
    assert fake_macros.settings_of(token)["activity_level"] == "active"


def test_every_named_goal_survives_the_round_trip_through_macros(fake_macros):
    token = fake_macros.create_user("a@example.com")
    for goal in ("aggressive_weight_loss", "moderate_weight_loss", "slow_weight_loss",
                 "maintenance", "slow_weight_gain", "moderate_weight_gain", "muscle_gain"):
        assert _put(token, goal=goal).json()["goal"] == goal, goal


def test_the_birth_date_is_kept_when_the_age_is_unchanged(fake_macros):
    token = fake_macros.create_user("a@example.com", birth_date="1990-05-04")
    age = client.get("/api/users/me/profile", headers=auth(token)).json()["age"]
    _put(token, age=age)
    assert fake_macros.settings_of(token)["birth_date"] == "1990-05-04"


def test_a_weigh_in_is_logged_only_when_the_weight_changes(fake_macros):
    token = fake_macros.create_user("a@example.com")
    _put(token, weight_kg=70.0)  # equals the 70 kg default: nothing to log
    assert "save_weight" not in fake_macros.calls
    _put(token, weight_kg=75.0)
    assert fake_macros.calls.count("save_weight") == 1


def test_a_stale_profile_response_is_not_served_after_saving(fake_macros):
    token = fake_macros.create_user("a@example.com", height_cm=170.0)
    client.get("/api/users/me/profile", headers=auth(token))  # warm the cache
    _put(token, height_cm=190)
    assert client.get("/api/users/me/profile", headers=auth(token)).json()["height_cm"] == 190


def test_removed_endpoints_are_gone():
    assert client.post("/api/users/sync-macros-calculator", json={}).status_code in (404, 405)
    # This one used to answer without any authentication.
    assert client.get("/api/users/some-id/nutrition-profile").status_code == 404


# --- History is per Macros user ---------------------------------------------------------


def test_history_is_private_to_the_macros_user(fake_macros):
    a = fake_macros.create_user("a@example.com")
    b = fake_macros.create_user("b@example.com")
    assert client.post("/api/recipes/analyze", headers=auth(a), json=RECIPE).status_code == 200

    assert len(client.get("/api/recipes/history", headers=auth(a)).json()) == 1
    assert client.get("/api/recipes/history", headers=auth(b)).json() == []

    item_id = client.get("/api/recipes/history", headers=auth(a)).json()[0]["id"]
    assert client.delete(f"/api/recipes/history/{item_id}", headers=auth(b)).status_code == 404
    assert client.delete(f"/api/recipes/history/{item_id}", headers=auth(a)).status_code == 200


def test_log_meal_uses_the_callers_own_token(fake_macros):
    token = fake_macros.create_user("a@example.com")
    recipe_id = client.post("/api/recipes/analyze", headers=auth(token), json=RECIPE).json()["recipe_id"]
    res = client.post(f"/api/recipes/{recipe_id}/log-meal", headers=auth(token), json={"servings": 1})
    assert res.status_code == 200
    assert len(fake_macros.meals) == 1


# --- CORS ------------------------------------------------------------------------------


def test_cors_no_longer_admits_every_origin():
    evil = client.options("/api/users/me/profile", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "GET",
    })
    assert "access-control-allow-origin" not in evil.headers
    ok = client.options("/api/users/me/profile", headers={
        "Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET",
    })
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"


# --- Converting an old database ----------------------------------------------------------


def _old_database(tmp_path):
    old = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with old.begin() as conn:
        conn.execute(text("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY, email VARCHAR(255))"))
        conn.execute(text("CREATE TABLE recipes (id VARCHAR(36) PRIMARY KEY, name VARCHAR(255))"))
        conn.execute(text(
            "CREATE TABLE user_recipe_history ("
            "id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36) NOT NULL REFERENCES users(id), "
            "recipe_id VARCHAR(36) NOT NULL REFERENCES recipes(id), analyzed_at DATETIME, "
            "servings_analyzed FLOAT, compatibility_score FLOAT NOT NULL, "
            "compatibility_tier VARCHAR(50) NOT NULL, personalized_metrics JSON, ai_explanation TEXT)"
        ))
        conn.execute(text("CREATE INDEX ix_user_recipe_history_user_id ON user_recipe_history (user_id)"))
        conn.execute(text("INSERT INTO users VALUES ('u-1', 'old@example.com')"))
        conn.execute(text("INSERT INTO recipes VALUES ('r-1', 'Old recipe')"))
        conn.execute(text(
            "INSERT INTO user_recipe_history VALUES "
            "('h-1', 'u-1', 'r-1', '2026-01-01 00:00:00', 1.0, 77.5, 'Phù hợp', '{\"a\": 1}', 'ok')"
        ))
    return old


def test_an_old_history_table_is_converted_in_place(tmp_path):
    old = _old_database(tmp_path)
    assert migrate_history_to_macros_user_id(old) is True

    columns = {c["name"] for c in inspect(old).get_columns("user_recipe_history")}
    assert {"macros_user_id", "legacy_user_id"} <= columns
    assert "user_id" not in columns
    with old.connect() as conn:
        row = conn.execute(text(
            "SELECT id, macros_user_id, legacy_user_id, compatibility_score, ai_explanation "
            "FROM user_recipe_history"
        )).one()
    assert tuple(row) == ("h-1", None, "u-1", 77.5, "ok")

    # The old users table is left alone for the migration script to read.
    assert "users" in inspect(old).get_table_names()
    # And a second run is a no-op.
    assert migrate_history_to_macros_user_id(old) is False
    # New rows can now be written without a user_id.
    with old.begin() as conn:
        conn.execute(text(
            "INSERT INTO user_recipe_history (id, macros_user_id, recipe_id, compatibility_score, "
            "compatibility_tier) VALUES ('h-2', 7, 'r-1', 50, 'Khá phù hợp')"
        ))
