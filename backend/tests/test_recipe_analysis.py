import pytest
import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture
def auth_token():
    email = f"testrecipe_{uuid.uuid4().hex[:8]}@example.com"
    password = "password123"
    client.post("/api/auth/register", json={"email": email, "password": password})
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]

def test_analyze_recipe_jsonld_html(auth_token):
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <script type="application/ld+json">
        {
          "@context": "https://schema.org/",
          "@type": "Recipe",
          "name": "Mediterranean Chicken Pasta",
          "recipeYield": "2 servings",
          "recipeIngredient": [
            "200g chicken breast",
            "100g pasta",
            "1 tbsp olive oil",
            "2 cloves garlic"
          ],
          "recipeInstructions": [
            "Cook pasta in salted water.",
            "Pan fry chicken breast with olive oil and garlic.",
            "Combine pasta with chicken."
          ]
        }
        </script>
    </head>
    <body>
        <h1>Mediterranean Chicken Pasta</h1>
    </body>
    </html>
    """
    
    headers = {"Authorization": f"Bearer {auth_token}"}
    response = client.post(
        "/api/recipes/analyze",
        headers=headers,
        json={
            "raw_html": html_content,
            "source_url": "https://recipe-example.com/chicken-pasta",
            "selected_serving": 1.0
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Mediterranean Chicken Pasta"
    assert data["servings"] == 2
    assert len(data["nutrition"]["ingredients_detail"]) == 4
    
    # Nutrition asserts
    nut_serving = data["nutrition"]["per_serving"]
    assert nut_serving["calories"] > 200
    assert nut_serving["protein"] > 20
    
    # Personalized analysis asserts (Vietnamese)
    pers = data["personalized_analysis"]
    assert "score" in pers["compatibility"]
    assert pers["compatibility"]["tier"] in ["Rất phù hợp", "Phù hợp", "Khá phù hợp", "Ít phù hợp", "Không phù hợp"]
    assert "ai_explanation" in pers
    assert "mục tiêu" in pers["ai_explanation"].lower() or "bạn" in pers["ai_explanation"].lower()
    assert pers["calories"]["percentage"] > 0
    assert pers["protein"]["percentage"] > 0

def test_different_user_goals_yield_different_personalized_results():
    # User 1: Goal = Moderate Weight Loss
    email_loss = f"loss_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={"email": email_loss, "password": "password123"})
    res1 = client.post("/api/auth/login", json={"email": email_loss, "password": "password123"})
    token1 = res1.json()["access_token"]
    h1 = {"Authorization": f"Bearer {token1}"}
    
    client.put("/api/users/me/profile", headers=h1, json={
        "age": 25, "sex": "female", "height_cm": 160, "weight_kg": 65,
        "activity_level": "sedentary", "goal": "moderate_weight_loss"
    })
    
    # User 2: Goal = Muscle Gain
    email_muscle = f"muscle_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/auth/register", json={"email": email_muscle, "password": "password123"})
    res2 = client.post("/api/auth/login", json={"email": email_muscle, "password": "password123"})
    token2 = res2.json()["access_token"]
    h2 = {"Authorization": f"Bearer {token2}"}
    
    client.put("/api/users/me/profile", headers=h2, json={
        "age": 22, "sex": "male", "height_cm": 180, "weight_kg": 75,
        "activity_level": "very_active", "goal": "muscle_gain"
    })
    
    recipe_payload = {
        "name": "High Protein Salmon Rice Bowl",
        "servings": 1,
        "raw_ingredients_text": [
            "200g salmon",
            "150g rice",
            "100g broccoli",
            "1 tbsp olive oil"
        ]
    }
    
    resp_loss = client.post("/api/recipes/analyze", headers=h1, json=recipe_payload)
    resp_muscle = client.post("/api/recipes/analyze", headers=h2, json=recipe_payload)
    
    assert resp_loss.status_code == 200
    assert resp_muscle.status_code == 200
    
    data_loss = resp_loss.json()
    data_muscle = resp_muscle.json()
    
    # Check that calorie & protein numbers are identical (deterministic)
    assert data_loss["nutrition"]["per_serving"]["calories"] == data_muscle["nutrition"]["per_serving"]["calories"]
    assert data_loss["nutrition"]["per_serving"]["protein"] == data_muscle["nutrition"]["per_serving"]["protein"]
    
    # Check that personalized percentage and explanation are DIFFERENT!
    pct_loss = data_loss["personalized_analysis"]["calories"]["percentage"]
    pct_muscle = data_muscle["personalized_analysis"]["calories"]["percentage"]
    assert pct_loss != pct_muscle
    
    exp_loss = data_loss["personalized_analysis"]["ai_explanation"]
    exp_muscle = data_muscle["personalized_analysis"]["ai_explanation"]
    assert exp_loss != exp_muscle
    assert "giảm cân" in exp_loss.lower()
    assert "tăng cơ" in exp_muscle.lower()

def test_user_recipe_history(auth_token):
    headers = {"Authorization": f"Bearer {auth_token}"}
    res_me = client.get("/api/recipes/me", headers=headers)
    assert res_me.status_code == 200
    assert isinstance(res_me.json(), list)

    res_history = client.get("/api/recipes/history", headers=headers)
    assert res_history.status_code == 200
    assert isinstance(res_history.json(), list)

    # Test clear history
    del_all = client.delete("/api/recipes/history", headers=headers)
    assert del_all.status_code == 200
    res_after = client.get("/api/recipes/history", headers=headers)
    assert res_after.status_code == 200
    assert len(res_after.json()) == 0

