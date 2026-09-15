import pytest
from unittest.mock import AsyncMock, patch
from app.services.macros_calculator.client import MacrosCalculatorClient, macros_calculator_client
from app.services.macros_calculator.provider import MacrosCalculatorNutritionProvider
from fastapi.testclient import TestClient
from app.main import app
import uuid

client = TestClient(app)

def test_macros_calculator_age_and_goal_mappings():
    # 1. Test age calculation
    assert MacrosCalculatorClient.calculate_age_from_birth_date("2000-01-01") >= 24
    assert MacrosCalculatorClient.calculate_age_from_birth_date(None) == 25

    # 2. Test goal rate mappings
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(-0.6) == "aggressive_weight_loss"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(-0.35) == "moderate_weight_loss"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(-0.1) == "slow_weight_loss"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(0.0) == "maintenance"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(0.1) == "slow_weight_gain"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(0.3) == "moderate_weight_gain"
    assert MacrosCalculatorClient.map_goal_rate_to_internal_goal(0.6) == "muscle_gain"

    # 3. Test settings mapping
    settings_payload = {
        "calorie_goal": 2400.0,
        "protein_goal": 160.0,
        "carbs_goal": 280.0,
        "fat_goal": 70.0,
        "goal_rate_kg_per_week": 0.4
    }
    targets = MacrosCalculatorClient.map_settings_to_nutrition_targets(settings_payload)
    assert targets["daily_calories"] == 2400.0
    assert targets["protein_g"] == 160.0
    assert targets["goal"] == "moderate_weight_gain"

@pytest.mark.asyncio
async def test_macros_calculator_nutrition_provider_with_mock():
    provider = MacrosCalculatorNutritionProvider()
    
    mock_food_results = [
        {
            "id": 1,
            "name": "Grilled Chicken Breast",
            "calories": 165.0,
            "protein": 31.0,
            "carbs": 0.0,
            "fat": 3.6,
            "serving_size": 100.0,
            "serving_unit": "g"
        }
    ]
    
    with patch.object(provider.client, "search_foods", new=AsyncMock(return_value=mock_food_results)):
        nut = await provider.get_ingredient_nutrition("chicken breast", 200.0, "g")
        assert nut["calories"] == 330.0
        assert nut["protein"] == 62.0
        assert nut["fat"] == 7.2

def test_sync_macros_calculator_endpoint():
    # Register & Login user in middleware
    email = f"sync_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={"email": email, "password": "password123"})
    res = client.post("/api/auth/login", json={"email": email, "password": "password123"})
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    mock_settings_response = {
        "birth_date": "1998-05-15",
        "height_cm": 178.0,
        "sex": "male",
        "activity_level": "heavy",
        "goal_rate_kg_per_week": -0.5,
        "calorie_goal": 2100.0,
        "protein_goal": 150.0,
        "carbs_goal": 220.0,
        "fat_goal": 60.0
    }
    
    with patch.object(macros_calculator_client, "get_settings", new=AsyncMock(return_value=mock_settings_response)):
        sync_resp = client.post(
            "/api/users/sync-macros-calculator",
            headers=headers,
            json={"macros_token": "fake-jwt-token"}
        )
        assert sync_resp.status_code == 200
        data = sync_resp.json()
        assert data["height_cm"] == 178.0
        assert data["sex"] == "male"
        assert data["activity_level"] == "very_active"
        assert data["goal"] == "aggressive_weight_loss"
        
        # Verify nutrition profile was updated with target macros
        nut_resp = client.get("/api/users/me/nutrition-profile", headers=headers)
        assert nut_resp.status_code == 200
        nut_data = nut_resp.json()
        assert nut_data["daily_calories"] == 2100.0
        assert nut_data["protein_g"] == 150.0
