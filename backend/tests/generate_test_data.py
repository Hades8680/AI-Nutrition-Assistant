import json
import os
import random

def generate_datasets():
    os.makedirs("tests/data", exist_ok=True)
    
    # 1. Generate 60 diverse User Profiles
    goals = [
        "aggressive_weight_loss", "moderate_weight_loss", "slow_weight_loss",
        "maintenance", "slow_weight_gain", "moderate_weight_gain", "muscle_gain"
    ]
    activity_levels = ["sedentary", "lightly_active", "moderately_active", "very_active", "extra_active"]
    dietary_prefs = [[], ["vegetarian"], ["keto"], ["low_carb"], ["high_protein"], ["pescatarian"], ["vegan"]]
    allergy_list = [[], ["peanut"], ["shellfish"], ["dairy"], ["gluten"], ["egg"]]
    
    users = []
    names = [
        ("Nguyen Van An", "male", 22, 175, 68),
        ("Tran Thi Bich", "female", 28, 158, 52),
        ("Le Hoang Nam", "male", 35, 172, 82),
        ("Pham Thu Ha", "female", 24, 165, 59),
        ("Hoang Minh Duc", "male", 30, 180, 88),
        ("Vu Thi Mai", "female", 42, 155, 63),
        ("Dang Quoc Bao", "male", 19, 168, 55),
        ("Bui Thi Lan", "female", 31, 162, 70),
        ("Doan Thanh Tung", "male", 27, 182, 78),
        ("Trinh Ngoc Anh", "female", 26, 167, 54)
    ]
    
    for i in range(60):
        base_name, default_sex, base_age, base_height, base_weight = names[i % len(names)]
        sex = default_sex if i < 30 else ("female" if i % 2 == 0 else "male")
        age = base_age + (i // 10) * 3
        height = base_height + (i % 7) - 3
        weight = base_weight + (i % 9) - 4
        goal = goals[i % len(goals)]
        act = activity_levels[i % len(activity_levels)]
        
        users.append({
            "user_id": f"usr_test_{i+1:03d}",
            "name": f"{base_name} #{i+1}",
            "email": f"user{i+1:03d}@example.com",
            "age": age,
            "sex": sex,
            "height_cm": float(height),
            "weight_kg": float(weight),
            "activity_level": act,
            "goal": goal,
            "target_weight": round(weight - 5.0 if "loss" in goal else (weight + 5.0 if "gain" in goal or "muscle" in goal else weight), 1),
            "weekly_weight_change_goal": -0.5 if "moderate_weight_loss" in goal else (-1.0 if "aggressive" in goal else (0.4 if "muscle" in goal else 0.0)),
            "dietary_preferences": dietary_prefs[i % len(dietary_prefs)],
            "allergies": allergy_list[i % len(allergy_list)]
        })
        
    with open("tests/data/users.json", "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)
        
    # 2. Generate 60 diverse Recipes
    recipe_templates = [
        ("Ức gà áp chảo sốt bơ tỏi", ["200g chicken breast", "1 tbsp olive oil", "2 cloves garlic", "10g butter"]),
        ("Salad cá hồi quả bơ", ["150g salmon", "1/2 avocado", "100g spinach", "1 tbsp olive oil"]),
        ("Bò xào bông cải xanh", ["180g beef", "150g broccoli", "1 tbsp olive oil", "2 cloves garlic"]),
        ("Cơm gạo lứt thịt heo nướng", ["150g brown rice", "150g pork", "100g tomato", "1 tbsp vegetable oil"]),
        ("Tôm hấp sả rau củ", ["200g shrimp", "100g bell pepper", "100g mushroom", "1 tsp olive oil"]),
        ("Đậu hũ sốt cà chua", ["200g tofu", "150g tomato", "1 tbsp vegetable oil", "1 onion"]),
        ("Yến mạch sữa chua hạt chia", ["60g oats", "150g yogurt", "10g chia seeds", "1 banana"]),
        ("Mì Ý hải sản sốt cà chua", ["100g pasta", "100g shrimp", "100g tomato", "1 tbsp olive oil", "2 cloves garlic"]),
        ("Canh rau chân vịt nấu thịt bằm", ["100g pork", "200g spinach", "1 tsp vegetable oil", "1 onion"]),
        ("Trứng ốp la bánh mì nướng", ["2 eggs", "2 slices bread", "10g butter", "1 tomato"])
    ]
    
    recipes = []
    for i in range(60):
        name_base, ings = recipe_templates[i % len(recipe_templates)]
        variant = f"Kiểu {i+1}" if i >= len(recipe_templates) else ""
        recipes.append({
            "recipe_id": f"rec_test_{i+1:03d}",
            "name": f"{name_base} {variant}".strip(),
            "source_url": f"https://example.com/recipes/recipe-{i+1:03d}",
            "servings": 1 if i % 3 != 0 else (2 if i % 2 == 0 else 4),
            "raw_ingredients_text": ings,
            "category": "High Protein" if "gà" in name_base or "hồi" in name_base or "bò" in name_base else ("Healthy" if "rau" in name_base or "yến mạch" in name_base else "Standard")
        })
        
    with open("tests/data/recipes.json", "w", encoding="utf-8") as f:
        json.dump(recipes, f, ensure_ascii=False, indent=2)

    print(f"Generated {len(users)} users and {len(recipes)} recipes successfully.")

if __name__ == "__main__":
    generate_datasets()
