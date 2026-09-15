import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_export_recipe_json_and_csv():
    # 1. Login
    email = "exportuser@example.com"
    password = "exportpassword123"
    client.post("/api/auth/register", json={"email": email, "password": password})
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 2. Analyze a sample recipe
    analyze_res = client.post(
        "/api/recipes/analyze",
        headers=headers,
        json={
            "name": "Grilled Lemon Salmon",
            "servings": 1,
            "raw_ingredients_text": [
                "200g salmon",
                "1 tbsp olive oil",
                "100g broccoli"
            ]
        }
    )
    assert analyze_res.status_code == 200
    recipe_id = analyze_res.json()["recipe_id"]
    
    # 3. Export JSON - Verify schema conforms to specification
    json_export = client.get(f"/api/recipes/{recipe_id}/export?format=json", headers=headers)
    assert json_export.status_code == 200
    assert "application/json" in json_export.headers["content-type"]
    exported_json = json_export.json()
    
    # Required keys: recipe, ingredients, instructions, nutrition, personalized_analysis
    assert "recipe" in exported_json
    assert exported_json["recipe"]["name"] == "Grilled Lemon Salmon"
    assert "ingredients" in exported_json
    assert len(exported_json["ingredients"]) == 3
    assert "instructions" in exported_json
    assert "nutrition" in exported_json
    assert exported_json["nutrition"]["calories"] > 0
    assert "protein" in exported_json["nutrition"]
    assert "carbs" in exported_json["nutrition"]
    assert "fat" in exported_json["nutrition"]
    assert "personalized_analysis" in exported_json
    assert "score" in exported_json["personalized_analysis"]
    assert "level" in exported_json["personalized_analysis"]
    assert "recommendation" in exported_json["personalized_analysis"]
    
    # 4. Export CSV - Verify content and UTF-8 BOM encoding
    csv_export = client.get(f"/api/recipes/{recipe_id}/export?format=csv", headers=headers)
    assert csv_export.status_code == 200
    assert "text/csv" in csv_export.headers["content-type"]
    
    # Check UTF-8 BOM presence in binary content (0xEF, 0xBB, 0xBF)
    assert csv_export.content.startswith(b"\xef\xbb\xbf")
    
    # Decode and check CSV contents
    csv_text = csv_export.content.decode("utf-8-sig")
    assert "Recipe,Ingredient,Quantity,Unit,Calories,Protein,Carbs,Fat" in csv_text
    assert "Grilled Lemon Salmon" in csv_text
    assert "salmon" in csv_text.lower()
    assert "Compatibility Score" in csv_text
    assert "Recommendation" in csv_text
