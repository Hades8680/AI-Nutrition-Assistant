import os
import sys
import tempfile

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# The suite must never touch the developer's real nutrition_assistant.db (the
# app converts old databases in place at import time). This has to be set
# before any `app` module is imported, which is why it sits above the imports.
_TEST_DB_DIR = tempfile.mkdtemp(prefix="nutrition_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TEST_DB_DIR, 'test.db')}"

# Tests must not call live LLMs: it costs quota and makes results vary run to
# run. An empty environment variable overrides the key in .env, and every
# service falls back to its deterministic path when the key is empty.
for _name in ("GEMINI_API_KEY", "OPENAI_API_KEY"):
    os.environ[_name] = ""

import itertools  # noqa: E402
from typing import Any, Dict, Optional  # noqa: E402

import pytest  # noqa: E402

from app.core import macros_auth  # noqa: E402
from app.services.macros_calculator.client import MacrosUnavailable, macros_calculator_client  # noqa: E402


class FakeMacros:
    """In-memory stand-in for the Macros-Calculator API.

    Mirrors the behaviour the AI backend depends on: signup/login issue a
    token, GET /auth/me validates it, PUT /settings replaces the goals and
    patches the rest, and tokens can be revoked or the whole service taken
    down. Install it with the `fake_macros` fixture (autouse).
    """

    DEFAULT_SETTINGS: Dict[str, Any] = {
        "calorie_goal": 2000.0, "protein_goal": 150.0, "carbs_goal": 250.0, "fat_goal": 70.0,
        "track_carbs": False, "track_fat": False, "weight_unit": "kg",
        "height_cm": None, "birth_date": None, "sex": None, "activity_level": None,
        "goal_rate_kg_per_week": None, "targets_auto": False,
        "water_goal_ml": None, "water_quick_adds": None, "steps_goal": None,
        "weigh_in_reminder_time": None, "weigh_in_reminder_days": 1,
        "allergies": [], "food_restrictions": [], "dietary_preferences": [],
        "health_conditions": [], "disliked_foods": [],
    }
    DIET_FIELDS = ("allergies", "food_restrictions", "dietary_preferences",
                   "health_conditions", "disliked_foods")

    # Shared across instances: the test database lives for the whole session,
    # so a user id reused by a later test would inherit an earlier test's history.
    _ids = itertools.count(1)

    current: "FakeMacros" = None  # the instance installed for the running test

    def __init__(self) -> None:
        self.users: Dict[int, Dict[str, Any]] = {}
        self.down = False
        self.revoked: set[str] = set()
        self.calls: list[str] = []
        self.meals: list[Dict[str, Any]] = []
        self.meals_today: list[Dict[str, Any]] = []   # what get_meals returns

    # -- helpers used by tests ------------------------------------------------
    def create_user(self, email: str, password: str = "password123", **settings) -> str:
        uid = next(self._ids)
        self.users[uid] = {
            "email": email.strip().lower(), "password": password,
            "settings": {**self.DEFAULT_SETTINGS, **settings}, "weights": [],
        }
        return self.token_for(uid)

    @staticmethod
    def token_for(uid: int) -> str:
        return f"fake-token-{uid}"

    def uid_for_email(self, email: str) -> Optional[int]:
        email = email.strip().lower()
        return next((u for u, d in self.users.items() if d["email"] == email), None)

    def settings_of(self, token: str) -> Dict[str, Any]:
        return self.users[self._uid(token)]["settings"]

    def _uid(self, token: str) -> int:
        if self.down:
            raise MacrosUnavailable("fake outage")
        if token in self.revoked or not token.startswith("fake-token-"):
            raise PermissionError
        uid = int(token.removeprefix("fake-token-"))
        if uid not in self.users:
            raise PermissionError
        return uid

    # -- the client surface the app calls -------------------------------------
    async def verify_token(self, token):
        self.calls.append("verify_token")
        try:
            uid = self._uid(token)
        except PermissionError:
            return None
        return {"id": uid, "email": self.users[uid]["email"], "is_admin": False}

    async def get_settings(self, token):
        self.calls.append("get_settings")
        return dict(self.users[self._uid(token)]["settings"])

    async def get_targets(self, token):
        self.calls.append("get_targets")
        user = self.users[self._uid(token)]
        weight = user["weights"][-1][1] if user["weights"] else None
        return {"missing": [], "bmr": None, "tdee": None, "weight_kg": weight}

    async def update_settings(self, payload, token):
        self.calls.append("update_settings")
        current = self.users[self._uid(token)]["settings"]
        for key in ("calorie_goal", "protein_goal", "carbs_goal", "fat_goal",
                    "track_carbs", "track_fat", "weight_unit"):
            if key in payload:
                current[key] = payload[key]
        for key, value in payload.items():
            if key in current:
                current[key] = value
        return dict(current)

    async def save_weight(self, weight_date, weight_kg, token):
        self.calls.append("save_weight")
        self.users[self._uid(token)]["weights"].append((weight_date, weight_kg))
        return {"id": 1, "date": weight_date, "weight_kg": weight_kg}

    async def get_meals(self, target_date=None, token=None):
        self.calls.append("get_meals")
        self._uid(token)
        return list(self.meals_today)

    async def create_meal(self, meal_data, token=None):
        self.calls.append("create_meal")
        self._uid(token)
        self.meals.append(meal_data)
        return {"id": len(self.meals), **meal_data}


@pytest.fixture(autouse=True)
def no_live_llm(monkeypatch):
    """Send recipe analysis down the deterministic provider path.

    With the key blank GeminiNutritionService would still run its Vietnamese
    keyword heuristic, which is not meant for English recipes and returns
    near-zero nutrition for them. Returning None makes the router use the
    ingredient-by-ingredient provider lookup instead, the path a real fallback
    takes.
    """
    from app.services.gemini_nutrition_service import gemini_nutrition_service

    async def _none(*args, **kwargs):
        return None

    monkeypatch.setattr(gemini_nutrition_service, "analyze_recipe_ingredients", _none)


@pytest.fixture(autouse=True)
def clean_agent_state():
    """The test database lives for the whole session; the agent's cache and usage
    counters must not leak from one test into the next."""
    from app.core.database import SessionLocal
    from app.models.substitution import AgentUsage, SubstitutionCache

    from app.services import rate_limiter

    def wipe():
        rate_limiter.reset()
        with SessionLocal() as db:
            db.query(SubstitutionCache).delete()
            db.query(AgentUsage).delete()
            db.commit()
    wipe()
    yield
    wipe()


@pytest.fixture(autouse=True)
def fake_macros(monkeypatch):
    fake = FakeMacros()
    FakeMacros.current = fake
    for name in ("verify_token", "get_settings", "get_targets",
                 "update_settings", "save_weight", "create_meal", "get_meals"):
        monkeypatch.setattr(macros_calculator_client, name, getattr(fake, name))
    macros_auth.clear_caches()
    yield fake
    macros_auth.clear_caches()


def signup_token(email: str, password: str = "password123") -> str:
    """Create an account in the fake Macros-Calculator and return its bearer token."""
    return FakeMacros.current.create_user(email, password)
