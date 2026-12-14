import httpx
import logging
from datetime import datetime, date
from typing import Dict, Any, Optional, List
from app.core.config import settings

logger = logging.getLogger(__name__)


class MacrosUnavailable(Exception):
    """Macros Calculator did not answer, or answered with a server error.

    Distinct from "the token is bad": callers map this to HTTP 503, never 401,
    so an outage does not log every user out of the extension.
    """


class MacrosCalculatorClient:
    """
    Client for the Macros-Calculator REST API, the single source of truth for
    accounts, body profile, dietary profile and calorie/macro targets.

    Every user-scoped method takes the *user's own* bearer token and never
    falls back to a shared one. The client is a process-wide singleton, so any
    token kept on it would be served to whichever request came next. The only
    ambient credential is `service_token`, used for the food library search
    (which holds no per-user data).
    """

    def __init__(self, base_url: Optional[str] = None, service_token: Optional[str] = None):
        self.base_url = (base_url or settings.MACROS_CALCULATOR_BASE_URL).rstrip("/")
        self.service_token = service_token or settings.MACROS_CALCULATOR_TOKEN

    @staticmethod
    def _headers(token: Optional[str]) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    # ------------------------------------------------------------------ auth

    async def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Ask Macros whether this token is valid. Macros is the only party that can
        answer fully: it also revokes tokens issued before a password change.
        Returns the user ({"id", "email", ...}), or None for a rejected token.
        Raises MacrosUnavailable if Macros cannot be reached.
        Endpoint: GET /api/auth/me
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(f"{self.base_url}/auth/me", headers=self._headers(token))
        except httpx.HTTPError as e:
            raise MacrosUnavailable(str(e)) from e
        if res.status_code == 200:
            return res.json()
        if res.status_code in (401, 403):
            return None
        raise MacrosUnavailable(f"Macros-Calculator returned {res.status_code}")

    # --------------------------------------------------------- user resources

    async def _get_json(self, path: str, token: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """GET a user-scoped resource; raises MacrosUnavailable unless it is 200."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(f"{self.base_url}{path}", params=params, headers=self._headers(token))
        except httpx.HTTPError as e:
            raise MacrosUnavailable(str(e)) from e
        if res.status_code != 200:
            raise MacrosUnavailable(f"Macros-Calculator {path} returned {res.status_code}")
        return res.json()

    async def get_settings(self, token: str) -> Dict[str, Any]:
        """
        Body profile, calorie/macro goals and the dietary profile.
        Endpoint: GET /api/settings
        """
        return await self._get_json("/settings", token)

    async def get_targets(self, token: str) -> Dict[str, Any]:
        """
        BMI/BMR/TDEE, calorie and macro targets, and the latest weight.
        Endpoint: GET /api/settings/targets
        """
        return await self._get_json("/settings/targets", token)

    async def update_settings(self, settings_payload: Dict[str, Any], token: str) -> Optional[Dict[str, Any]]:
        """
        Update settings on Macros-Calculator.
        Endpoint: PUT /api/settings
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.put(
                    f"{self.base_url}/settings",
                    headers=self._headers(token),
                    json=settings_payload,
                )
        except httpx.HTTPError as e:
            raise MacrosUnavailable(str(e)) from e
        if res.status_code == 200:
            return res.json()
        logger.warning("Macros-Calculator update_settings returned %s: %s", res.status_code, res.text)
        return None

    async def save_weight(self, weight_date: str, weight_kg: float, token: str) -> Optional[Dict[str, Any]]:
        """
        Log a weigh-in. Endpoint: POST /api/weights
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.base_url}/weights",
                    json={"date": weight_date, "weight_kg": weight_kg},
                    headers=self._headers(token),
                )
        except httpx.HTTPError as e:
            raise MacrosUnavailable(str(e)) from e
        if res.status_code in (200, 201):
            return res.json()
        logger.warning("Macros-Calculator save_weight returned %s", res.status_code)
        return None

    async def get_plan_day(self, target_date: Optional[str] = None, token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get effective calorie and macro targets for a specific date (incorporating banking plans).
        Endpoint: GET /api/plan/day?date=YYYY-MM-DD
        """
        try:
            params = {}
            if target_date:
                params["date"] = target_date
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/plan/day",
                    params=params,
                    headers=self._headers(token),
                )
                if res.status_code == 200:
                    return res.json()
                return None
        except Exception as e:
            logger.error(f"Error fetching plan day from Macros-Calculator: {e}")
            return None

    async def search_foods(self, query: str, token: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search foods in the Macros food library.
        Endpoint: GET /api/foods/search?q=query
        """
        token = token or self.service_token
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/foods/search",
                    params={"q": query},
                    headers=self._headers(token),
                )
                if res.status_code == 200:
                    return res.json()
                return []
        except Exception as e:
            logger.error(f"Error searching foods in Macros-Calculator: {e}")
            return []

    async def list_foods(self, token: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all foods for the authenticated user.
        Endpoint: GET /api/foods
        """
        token = token or self.service_token
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(f"{self.base_url}/foods", headers=self._headers(token))
                if res.status_code == 200:
                    return res.json()
                return []
        except Exception as e:
            logger.error(f"Error listing foods from Macros-Calculator: {e}")
            return []

    async def get_meals(self, target_date: Optional[str] = None, token: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get logged meals for a specific date.
        Endpoint: GET /api/meals?date=YYYY-MM-DD
        """
        try:
            params = {}
            if target_date:
                params["date"] = target_date
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/meals",
                    params=params,
                    headers=self._headers(token),
                )
                if res.status_code == 200:
                    return res.json()
                return []
        except Exception as e:
            logger.error(f"Error fetching meals from Macros-Calculator: {e}")
            return []

    async def create_meal(self, meal_data: Dict[str, Any], token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Create a new logged meal.
        Endpoint: POST /api/meals
        Expected meal_data: {"date": "YYYY-MM-DD", "name": "...", "calories": 123, "protein": 10, "carbs": 10, "fat": 10}
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.base_url}/meals",
                    json=meal_data,
                    headers=self._headers(token),
                )
                if res.status_code in [200, 201]:
                    return res.json()
                logger.warning(f"Macros-Calculator create_meal failed with status {res.status_code}: {res.text}")
                return None
        except Exception as e:
            logger.error(f"Error creating meal on Macros-Calculator: {e}")
            return None

    @staticmethod
    def calculate_age_from_birth_date(birth_date_str: Optional[str]) -> int:
        if not birth_date_str:
            return 25
        try:
            b_date = datetime.strptime(birth_date_str[:10], "%Y-%m-%d").date()
            today = date.today()
            age = today.year - b_date.year - ((today.month, today.day) < (b_date.month, b_date.day))
            return max(10, min(120, age))
        except Exception:
            return 25

    @staticmethod
    def map_goal_rate_to_internal_goal(goal_rate: Optional[float]) -> str:
        """
        Maps goal_rate_kg_per_week to internal goal string:
        < -0.5: aggressive_weight_loss
        -0.5 to -0.2: moderate_weight_loss
        -0.2 to -0.05: slow_weight_loss
        -0.05 to 0.05: maintenance
        0.05 to 0.2: slow_weight_gain
        0.2 to 0.5: moderate_weight_gain
        >= 0.5: muscle_gain
        """
        if goal_rate is None or abs(goal_rate) < 0.05:
            return "maintenance"
        if goal_rate <= -0.5:
            return "aggressive_weight_loss"
        if goal_rate <= -0.2:
            return "moderate_weight_loss"
        if goal_rate < 0:
            return "slow_weight_loss"
        if goal_rate >= 0.5:
            return "muscle_gain"
        if goal_rate >= 0.2:
            return "moderate_weight_gain"
        return "slow_weight_gain"

    @classmethod
    def map_settings_to_nutrition_targets(cls, settings_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and normalize calorie and macro targets from Macros Calculator settings payload.
        """
        cal_goal = float(settings_data.get("calorie_goal") or 2000.0)
        prot_goal = float(settings_data.get("protein_goal") or 120.0)
        carbs_goal = float(settings_data.get("carbs_goal") or 250.0)
        fat_goal = float(settings_data.get("fat_goal") or 65.0)
        goal_rate = settings_data.get("goal_rate_kg_per_week")

        return {
            "daily_calories": cal_goal,
            "protein_g": prot_goal,
            "carbs_g": carbs_goal,
            "fat_g": fat_goal,
            "goal": cls.map_goal_rate_to_internal_goal(goal_rate),
            "weekly_weight_change_goal": goal_rate
        }


# Global client instance (stateless: holds only the base URL and the optional
# service token for the public food search)
macros_calculator_client = MacrosCalculatorClient()
