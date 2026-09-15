import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_metadata_endpoints():
    # Activity levels
    act_res = client.get("/api/users/metadata/activity-levels")
    assert act_res.status_code == 200
    act_data = act_res.json()
    assert len(act_data) == 5
    keys = [a["key"] for a in act_data]
    assert "sedentary" in keys
    assert "extra_active" in keys
    assert "name_vn" in act_data[0]

    # Goals
    goal_res = client.get("/api/users/metadata/goals")
    assert goal_res.status_code == 200
    goal_data = goal_res.json()
    assert len(goal_data) >= 7
    g_keys = [g["key"] for g in goal_data]
    assert "slow_weight_loss" in g_keys
    assert "muscle_gain" in g_keys

def test_register_and_login_flow():
    email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    password = "secretpassword123"
    
    # Register
    reg_res = client.post("/api/auth/register", json={"email": email, "password": password})
    assert reg_res.status_code == 200
    
    # Login
    login_res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Get Profile
    profile_res = client.get("/api/users/me/profile", headers=headers)
    assert profile_res.status_code == 200
    profile_data = profile_res.json()
    assert profile_data["age"] == 22
    
    # Update Profile with extended fields
    update_res = client.put(
        "/api/users/me/profile",
        headers=headers,
        json={
            "age": 23,
            "sex": "male",
            "height_cm": 178,
            "weight_kg": 75,
            "activity_level": "extra_active",
            "goal": "muscle_gain",
            "target_weight": 80.0,
            "weekly_weight_change_goal": 0.3,
            "meal_frequency": 4,
            "dietary_preferences": ["high_protein"],
            "allergies": ["peanuts"],
            "food_restrictions": [],
            "disliked_foods": [],
            "preferred_foods": ["chicken breast", "salmon"]
        }
    )
    assert update_res.status_code == 200
    updated_data = update_res.json()
    assert updated_data["age"] == 23
    assert updated_data["activity_level"] == "extra_active"
    assert updated_data["target_weight"] == 80.0
    assert updated_data["weekly_weight_change_goal"] == 0.3
    
    # Get Nutrition Profile
    nut_res = client.get("/api/users/me/nutrition-profile", headers=headers)
    assert nut_res.status_code == 200
    nut_data = nut_res.json()
    assert nut_data["protein_g"] == round(2.0 * 75, 1)  # 150g for muscle_gain
    assert nut_data["tdee"] > 2500

def test_unauthorized_access():
    res = client.get("/api/users/me/profile")
    assert res.status_code in [401, 403]
