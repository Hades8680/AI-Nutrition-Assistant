"""
Automated End-to-End Demo Scenario
Demonstrating the full cycle:
User Health Profile (HealthLog) -> Middleware Nutrition Calculation -> Recipe Extraction (Mealie/DOM) -> Deterministic Scoring -> OpenAI Personalized Insights (Vietnamese) -> Export JSON & CSV (UTF-8 BOM)
"""

import sys
import os
import json

# Setup path and encoding
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.services.nutrition_calculator import NutritionCalculator
from app.services.nutrition_provider import DEFAULT_FOOD_DATABASE, CompositeNutritionProvider
from app.services.recipe_extractor import RecipeExtractor
from app.services.export_service import ExportService
from app.services.ai_service import ai_service
import asyncio

async def run_full_demo():
    print("=" * 75)
    print("AI PERSONALIZED NUTRITION & RECIPE ASSISTANT - DEMO TOÀN TRÌNH (END-TO-END)")
    print("=" * 75)

    # 1. USER PROFILE SETUP (Phần 3, 4, 5, 6)
    print("\n[BƯỚC 1] HỒ SƠ SỨC KHỎE NGƯỜI DÙNG (USER HEALTH PROFILE):")
    user_data = {
        "age": 22,
        "sex": "male",
        "height_cm": 175.0,
        "weight_kg": 74.0,
        "activity_level": "very_active",
        "goal": "moderate_weight_loss",
        "target_weight": 68.0,
        "weekly_weight_change_goal": -0.5
    }
    print(f"  • Thông tin cơ bản: {user_data['age']} tuổi, {user_data['sex']}, {user_data['height_cm']}cm, {user_data['weight_kg']}kg")
    print(f"  • Mức vận động: Vận động nhiều (Hệ số: 1.725) | Mục tiêu: Giảm cân vừa (-0.5 kg/tuần)")

    # Calculate Mifflin-St Jeor & TDEE
    nut_targets = NutritionCalculator.calculate_daily_targets(
        weight_kg=user_data["weight_kg"],
        height_cm=user_data["height_cm"],
        age=user_data["age"],
        sex=user_data["sex"],
        activity_level=user_data["activity_level"],
        goal=user_data["goal"],
        weekly_weight_change_goal=user_data["weekly_weight_change_goal"]
    )
    print(f"  • BMR (Mifflin-St Jeor): {nut_targets['bmr']} kcal")
    print(f"  • TDEE (Tổng năng lượng tiêu hao ngày): {nut_targets['tdee']} kcal")
    print(f"  • Ngân sách Calo mục tiêu ngày: {nut_targets['daily_calories']} kcal")
    print(f"  • Chỉ số Macro mục tiêu: Protein={nut_targets['protein_g']}g | Carbs={nut_targets['carbs_g']}g | Fat={nut_targets['fat_g']}g")

    # 2. RECIPE EXTRACTION FROM WEBPAGE (Phần 9, 10, 15)
    print("\n[BƯỚC 2] TRÍCH XUẤT CÔNG THỨC MÓN ĂN (RECIPE EXTRACTION):")
    demo_html_path = os.path.join(os.path.dirname(__file__), "sample_recipe_page.html")
    with open(demo_html_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    extracted = RecipeExtractor.extract_from_html(html_content, "https://culinaryhealth.blog/chicken-pasta")
    print(f"  • Tên món ăn: '{extracted['name']}'")
    print(f"  • Khẩu phần công thức: {extracted['servings']} người")
    print(f"  • Nguồn trích xuất: {extracted['source']}")
    print(f"  • Trích xuất {len(extracted['ingredients'])} nguyên liệu:")
    for ing in extracted['ingredients']:
        print(f"      - {ing.quantity} {ing.unit} {ing.name} (gốc: '{ing.raw_text}')")

    # 3. NUTRITION ENGINE CALCULATION (Phần 8 - AI KHÔNG TỰ TÍNH CALO)
    print("\n[BƯỚC 3] TÍNH TOÁN DINH DƯỠNG ĐỊNH LƯỢNG (NUTRITION ENGINE):")
    provider = CompositeNutritionProvider()
    total_cal, total_prot, total_carb, total_fat = 0.0, 0.0, 0.0, 0.0
    detailed_ingredients = []

    for ing in extracted['ingredients']:
        nut = await provider.get_ingredient_nutrition(ing.name, ing.quantity, ing.unit)
        total_cal += nut["calories"]
        total_prot += nut["protein"]
        total_carb += nut["carbs"]
        total_fat += nut["fat"]
        detailed_ingredients.append({
            "name": ing.name,
            "quantity": ing.quantity,
            "unit": ing.unit,
            **nut
        })

    servings = extracted['servings']
    serving_cal = round(total_cal / servings, 1)
    serving_prot = round(total_prot / servings, 1)
    serving_carb = round(total_carb / servings, 1)
    serving_fat = round(total_fat / servings, 1)

    print(f"  • Tổng dinh dưỡng toàn món: {round(total_cal, 1)} kcal | {round(total_prot, 1)}g Prot | {round(total_carb, 1)}g Carbs | {round(total_fat, 1)}g Fat")
    print(f"  • Mỗi khẩu phần (1/{servings}): {serving_cal} kcal | {serving_prot}g Prot | {serving_carb}g Carbs | {serving_fat}g Fat")

    # 4. DETERMINISTIC PERSONALIZED COMPATIBILITY (Phần 10, 11)
    print("\n[BƯỚC 4] ĐÁNH GIÁ MỨC ĐỘ PHÙ HỢP CÁ NHÂN HÓA (TIẾNG VIỆT):")
    compatibility = NutritionCalculator.calculate_compatibility(
        serving_nutrition={
            "calories": serving_cal,
            "protein": serving_prot,
            "carbs": serving_carb,
            "fat": serving_fat
        },
        user_nutrition_profile=nut_targets,
        user_goal=user_data["goal"]
    )
    cal_pct = round((serving_cal / nut_targets["daily_calories"]) * 100, 1)
    prot_pct = round((serving_prot / nut_targets["protein_g"]) * 100, 1)

    print(f"  • Calo 1 khẩu phần: {serving_cal} kcal ({cal_pct}% ngân sách ngày)")
    print(f"  • Protein 1 khẩu phần: {serving_prot}g ({prot_pct}% mục tiêu ngày)")
    print(f"  • Điểm phù hợp (Compatibility Score): {compatibility.score} / 100")
    print(f"  • Mức độ phù hợp (Tier): {compatibility.tier}")
    print(f"  • Đánh giá calo: {compatibility.calorie_fit}")
    print(f"  • Đánh giá đạm: {compatibility.protein_fit}")
    print(f"  • Đánh giá Macro: {compatibility.macro_balance_fit}")

    # 5. OPENAI PERSONALIZED RECOMMENDATION (Phần 7, 8, 9, 12)
    print("\n[BƯỚC 5] AI DIỄN GIẢI & GỢI Ý ĐIỀU CHỈNH CÁ NHÂN HÓA:")
    ai_result = await ai_service.generate_personalized_explanation(
        recipe_name=extracted["name"],
        user_goal=user_data["goal"],
        user_profile_summary={"daily_calories": nut_targets["daily_calories"], "protein_g": nut_targets["protein_g"]},
        calculated_nutrition={
            "calories": serving_cal,
            "protein": serving_prot,
            "carbs": serving_carb,
            "fat": serving_fat,
            "calories_percentage": cal_pct,
            "protein_percentage": prot_pct
        },
        compatibility_score=compatibility.score,
        compatibility_tier=compatibility.tier
    )
    print(f"  [Nhận xét AI]: \"{ai_result['explanation']}\"")
    for rec in ai_result["recommendations"]:
        print(f"  [AI Gợi ý]: 💡 {rec}")

    # 6. EXPORT RECIPE (Phần 2 - JSON & CSV UTF-8 BOM)
    print("\n[BƯỚC 6] XUẤT DỮ LIỆU ĐỊNH DẠNG JSON VÀ CSV (CHUẨN UTF-8 BOM CHO EXCEL):")
    export_payload = {
        "name": extracted["name"],
        "source_url": "https://culinaryhealth.blog/chicken-pasta",
        "servings": servings,
        "ingredients": detailed_ingredients,
        "instructions": [
            "Luộc mì ý trong 9-10 phút đến khi chín tới.",
            "Áp chảo tỏi và ức gà cùng dầu ô liu thơm.",
            "Trộn đều mì ý cùng bông cải xanh và thưởng thức."
        ],
        "nutrition": {
            "calories": serving_cal,
            "protein": serving_prot,
            "carbs": serving_carb,
            "fat": serving_fat
        },
        "personalized_analysis": {
            "compatibility": {"score": compatibility.score, "tier": compatibility.tier},
            "ai_explanation": ai_result["explanation"],
            "ai_recommendations": ai_result["recommendations"],
            "user_targets": {
                "daily_calories": nut_targets["daily_calories"],
                "daily_protein": nut_targets["protein_g"]
            }
        }
    }
    
    # JSON Export
    json_out = ExportService.to_json(export_payload)
    print("  • JSON Export Sample:")
    print(json_out[:300] + "\n    ...")
    
    # CSV Export
    csv_bytes = ExportService.to_csv(export_payload)
    csv_text = csv_bytes.decode("utf-8-sig")
    print("\n  • CSV Export Preview (10 dòng đầu):")
    for line in csv_text.splitlines()[:10]:
        print(f"    {line}")

    print("\n" + "=" * 75)
    print("🎉 DEMO TOÀN TRÌNH HOÀN THÀNH THÀNH CÔNG VỚI ĐẦY ĐỦ CÁC TIÊU CHÍ YÊU CẦU!")
    print("=" * 75)

if __name__ == "__main__":
    asyncio.run(run_full_demo())
