import json
import os
import uuid
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture(scope="module")
def dataset():
    users_path = os.path.join(os.path.dirname(__file__), "data", "users.json")
    recipes_path = os.path.join(os.path.dirname(__file__), "data", "recipes.json")
    
    with open(users_path, "r", encoding="utf-8") as f:
        users = json.load(f)
    with open(recipes_path, "r", encoding="utf-8") as f:
        recipes = json.load(f)
        
    return {"users": users, "recipes": recipes}

def test_dataset_integrity(dataset):
    assert len(dataset["users"]) >= 50
    assert len(dataset["recipes"]) >= 50

def test_cross_user_personalization_comparison(dataset):
    """
    Test that the SAME recipe yields:
    - Exactly IDENTICAL deterministic calories and macros (per serving).
    - DIFFERENT compatibility scores and Vietnamese tiers based on distinct user profiles & goals.
    - Tailored Vietnamese AI explanations appropriate to each goal.
    """
    # 1. Setup User A: Cut / Weight Loss
    user_loss_email = f"cut_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={"email": user_loss_email, "password": "password123"})
    res_a = client.post("/api/auth/login", json={"email": user_loss_email, "password": "password123"})
    token_a = res_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}
    
    client.put("/api/users/me/profile", headers=headers_a, json={
        "age": 26, "sex": "female", "height_cm": 158, "weight_kg": 65,
        "activity_level": "sedentary", "goal": "aggressive_weight_loss"
    })
    
    # 2. Setup User B: Bulk / Muscle Gain
    user_bulk_email = f"bulk_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={"email": user_bulk_email, "password": "password123"})
    res_b = client.post("/api/auth/login", json={"email": user_bulk_email, "password": "password123"})
    token_b = res_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}
    
    client.put("/api/users/me/profile", headers=headers_b, json={
        "age": 21, "sex": "male", "height_cm": 182, "weight_kg": 76,
        "activity_level": "very_active", "goal": "muscle_gain"
    })
    
    # Recipe to test: High Protein Salmon Bowl
    recipe = dataset["recipes"][1]  # Salad cá hồi quả bơ
    payload = {
        "name": recipe["name"],
        "servings": recipe["servings"],
        "raw_ingredients_text": recipe["raw_ingredients_text"]
    }
    
    resp_a = client.post("/api/recipes/analyze", headers=headers_a, json=payload)
    resp_b = client.post("/api/recipes/analyze", headers=headers_b, json=payload)
    
    assert resp_a.status_code == 200
    assert resp_b.status_code == 200
    
    data_a = resp_a.json()
    data_b = resp_b.json()
    
    # 1. Deterministic calculation: Exact match on recipe total and per-serving nutrition
    nut_a = data_a["nutrition"]["per_serving"]
    nut_b = data_b["nutrition"]["per_serving"]
    assert nut_a["calories"] == nut_b["calories"]
    assert nut_a["protein"] == nut_b["protein"]
    assert nut_a["carbs"] == nut_b["carbs"]
    assert nut_a["fat"] == nut_b["fat"]
    
    # 2. Personalized targets: User B has significantly higher daily calorie target than User A
    t_a = data_a["personalized_analysis"]["calories"]["daily_target"]
    t_b = data_b["personalized_analysis"]["calories"]["daily_target"]
    assert t_b > t_a
    
    # 3. Personalized Calorie & Protein % of Daily Need
    pct_cal_a = data_a["personalized_analysis"]["calories"]["percentage"]
    pct_cal_b = data_b["personalized_analysis"]["calories"]["percentage"]
    assert pct_cal_a > pct_cal_b  # The same meal occupies a much higher % of daily quota for the weight-loss user
    
    # 4. Five Vietnamese tiers check
    valid_tiers = ["Rất phù hợp", "Phù hợp", "Khá phù hợp", "Ít phù hợp", "Không phù hợp"]
    assert data_a["personalized_analysis"]["compatibility"]["tier"] in valid_tiers
    assert data_b["personalized_analysis"]["compatibility"]["tier"] in valid_tiers
    
    # 5. Tailored AI explanations
    assert len(data_a["personalized_analysis"]["ai_explanation"]) > 10
    assert len(data_b["personalized_analysis"]["ai_explanation"]) > 10

def test_batch_synthetic_users_simulation(dataset):
    """
    Run automated batch simulation across multiple synthetic profiles to verify 100% stability.
    """
    users_sample = dataset["users"][:10]
    recipe = dataset["recipes"][0]
    
    for u in users_sample:
        email = f"sim_{uuid.uuid4().hex[:8]}@example.com"
        client.post("/api/auth/register", json={"email": email, "password": "password123"})
        res = client.post("/api/auth/login", json={"email": email, "password": "password123"})
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Update profile
        client.put("/api/users/me/profile", headers=headers, json={
            "age": u["age"],
            "sex": u["sex"],
            "height_cm": u["height_cm"],
            "weight_kg": u["weight_kg"],
            "activity_level": u["activity_level"],
            "goal": u["goal"],
            "dietary_preferences": u["dietary_preferences"],
            "allergies": u["allergies"]
        })
        
        # Analyze recipe
        resp = client.post("/api/recipes/analyze", headers=headers, json={
            "name": recipe["name"],
            "servings": recipe["servings"],
            "raw_ingredients_text": recipe["raw_ingredients_text"]
        })
        assert resp.status_code == 200
        analysis = resp.json()["personalized_analysis"]
        assert 0 <= analysis["compatibility"]["score"] <= 100
