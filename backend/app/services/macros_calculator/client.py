import httpx
import logging
from datetime import datetime, date
from typing import Dict, Any, Optional, List
from app.core.config import settings

logger = logging.getLogger(__name__)

class MacrosCalculatorClient:
    """
    Client for interacting with the Macros-Calculator REST API (Open-Source Foundation).
    Provides user authentication, profile/settings sync, calorie & macro targets retrieval,
    and food library search.
    """
    def __init__(self, base_url: Optional[str] = None, token: Optional[str] = None):
        self.base_url = (base_url or settings.MACROS_CALCULATOR_BASE_URL).rstrip("/")
        self.token = token or settings.MACROS_CALCULATOR_TOKEN

    def _get_headers(self, custom_token: Optional[str] = None) -> Dict[str, str]:
        auth_token = custom_token or self.token
        headers = {"Content-Type": "application/json"}
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        return headers

    async def login(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Authenticate with Macros-Calculator and retrieve access token & user info.
        Endpoint: POST /api/auth/login
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.base_url}/auth/login",
                    json={"email": email.strip().lower(), "password": password}
                )
                if res.status_code == 200:
                    data = res.json()
                    self.token = data.get("access_token")
                    return data
                logger.warning(f"Macros-Calculator login failed with status {res.status_code}: {res.text}")
                return None
        except Exception as e:
            logger.error(f"Error connecting to Macros-Calculator login: {e}")
            return None

    async def signup(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Register a new user account with Macros-Calculator and retrieve access token & user info.
        Endpoint: POST /api/auth/signup
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.base_url}/auth/signup",
                    json={"email": email.strip().lower(), "password": password}
                )
                if res.status_code in [200, 201]:
                    data = res.json()
                    self.token = data.get("access_token")
                    return data
                logger.warning(f"Macros-Calculator signup returned status {res.status_code}: {res.text}")
                return None
        except Exception as e:
            logger.error(f"Error connecting to Macros-Calculator signup: {e}")
            return None

    async def login_or_signup(self, email: str, password: str = "secretpassword123") -> Optional[Dict[str, Any]]:
        """
        Try to log in; if user doesn't exist yet, automatically register on Macros-Calculator.
        """
        auth_res = await self.login(email, password)
        if auth_res:
            return auth_res
        return await self.signup(email, password)


    async def get_current_user(self, token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get current authenticated user info.
        Endpoint: GET /api/auth/me
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/auth/me",
                    headers=self._get_headers(token)
                )
                if res.status_code == 200:
                    return res.json()
                return None
        except Exception as e:
            logger.error(f"Error fetching current user from Macros-Calculator: {e}")
            return None

    async def get_settings(self, token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Get user profile settings, biometrics, goals, and target macros.
        Endpoint: GET /api/settings
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/settings",
                    headers=self._get_headers(token)
                )
                if res.status_code == 200:
                    return res.json()
                return None
        except Exception as e:
            logger.error(f"Error fetching settings from Macros-Calculator: {e}")
            return None

    async def update_settings(self, settings_payload: Dict[str, Any], token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Update user profile settings on Macros-Calculator (Two-way sync).
        Endpoint: PUT /api/settings
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.put(
                    f"{self.base_url}/settings",
                    headers=self._get_headers(token),
                    json=settings_payload
                )
                if res.status_code == 200:
                    return res.json()
                logger.warning(f"Macros-Calculator update_settings returned {res.status_code}: {res.text}")
                return None
        except Exception as e:
            logger.error(f"Error updating settings on Macros-Calculator: {e}")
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
                    headers=self._get_headers(token)
                )
                if res.status_code == 200:
                    return res.json()
                return None
        except Exception as e:
            logger.error(f"Error fetching plan day from Macros-Calculator: {e}")
            return None

    async def search_foods(self, query: str, token: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Search foods in user library and standard database.
        Endpoint: GET /api/foods/search?q=query
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/foods/search",
                    params={"q": query},
                    headers=self._get_headers(token)
                )
                if res.status_code == 200:
                    return res.json()
                return []
        except Exception as e:
            logger.error(f"Error searching foods in Macros-Calculator: {e}")
            return []

    async def list_foods(self, token: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List all foods for authenticated user.
        Endpoint: GET /api/foods
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(
                    f"{self.base_url}/foods",
                    headers=self._get_headers(token)
                )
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
                    headers=self._get_headers(token)
                )
                if res.status_code == 200:
                    return res.json()
                return []
        except Exception as e:
            logger.error(f"Error fetching meals from Macros-Calculator: {e}")
            return []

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

# Global client instance
macros_calculator_client = MacrosCalculatorClient()
