import pytest
from app.services.nutrition_calculator import NutritionCalculator, ACTIVITY_LEVELS, GOALS

def test_mifflin_st_jeor_bmr_male():
    # User: Male, 22 years, 175 cm, 74 kg
    # BMR = (10 * 74) + (6.25 * 175) - (5 * 22) + 5 = 740 + 1093.75 - 110 + 5 = 1728.8
    bmr = NutritionCalculator.calculate_bmr(weight_kg=74, height_cm=175, age=22, sex="male")
    assert bmr == 1728.8

def test_mifflin_st_jeor_bmr_female():
    # User: Female, 25 years, 160 cm, 55 kg
    # BMR = (10 * 55) + (6.25 * 160) - (5 * 25) - 161 = 550 + 1000 - 125 - 161 = 1264.0
    bmr = NutritionCalculator.calculate_bmr(weight_kg=55, height_cm=160, age=25, sex="female")
    assert bmr == 1264.0

def test_all_five_activity_levels():
    bmr = 1500.0
    assert NutritionCalculator.calculate_tdee(bmr, "sedentary") == round(1500.0 * 1.2, 1)
    assert NutritionCalculator.calculate_tdee(bmr, "lightly_active") == round(1500.0 * 1.375, 1)
    assert NutritionCalculator.calculate_tdee(bmr, "moderately_active") == round(1500.0 * 1.55, 1)
    assert NutritionCalculator.calculate_tdee(bmr, "very_active") == round(1500.0 * 1.725, 1)
    assert NutritionCalculator.calculate_tdee(bmr, "extra_active") == round(1500.0 * 1.9, 1)

def test_goals_and_daily_targets():
    # Moderate weight loss
    targets_loss = NutritionCalculator.calculate_daily_targets(
        weight_kg=74, height_cm=175, age=22, sex="male",
        activity_level="very_active", goal="moderate_weight_loss"
    )
    assert targets_loss["daily_calories"] == round(targets_loss["tdee"] - 500.0, 1)
    assert targets_loss["protein_g"] == round(1.8 * 74, 1)

    # Muscle gain
    targets_muscle = NutritionCalculator.calculate_daily_targets(
        weight_kg=74, height_cm=175, age=22, sex="male",
        activity_level="very_active", goal="muscle_gain"
    )
    assert targets_muscle["daily_calories"] == round(targets_muscle["tdee"] + 300.0, 1)
    assert targets_muscle["protein_g"] == round(2.0 * 74, 1)

    # Slow weight gain
    targets_gain = NutritionCalculator.calculate_daily_targets(
        weight_kg=74, height_cm=175, age=22, sex="male",
        activity_level="sedentary", goal="slow_weight_gain"
    )
    assert targets_gain["daily_calories"] == round(targets_gain["tdee"] + 250.0, 1)

def test_vietnamese_compatibility_scoring():
    # Recipe: 548 kcal, 42g protein, 31g carbs, 22g fat
    # User: 2300 kcal, 160g protein, 250g carbs, 70g fat
    score_result = NutritionCalculator.calculate_compatibility(
        serving_nutrition={"calories": 548, "protein": 42, "carbs": 31, "fat": 22},
        user_nutrition_profile={"daily_calories": 2300, "protein_g": 160, "carbs_g": 250, "fat_g": 70},
        user_goal="moderate_weight_loss"
    )
    assert 70.0 <= score_result.score <= 100.0
    assert score_result.tier in ["Phù hợp", "Rất phù hợp"]
    assert "tối ưu" in score_result.calorie_fit or "calo" in score_result.calorie_fit
    assert "protein" in score_result.protein_fit.lower()
