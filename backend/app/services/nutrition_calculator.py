"""
Deterministic Nutrition Calculator Service.
Implements scientific equations for BMR (Mifflin-St Jeor), TDEE, Daily Calorie / Macro targets,
and Recipe Compatibility Scoring.
No AI hallucination - all calculations are 100% deterministic code.
"""

from typing import Dict, Any, List, Optional
from app.schemas.nutrition import PersonalizedScore, CompatibilityMetric

# Backend single source of truth for Activity Levels (Phần 4)
ACTIVITY_LEVELS: Dict[str, Dict[str, Any]] = {
    "sedentary": {
        "key": "sedentary",
        "name_vn": "Ít vận động",
        "multiplier": 1.2,
        "description_vn": "Ít hoặc không tập luyện thể dục thể thao.",
        "example_vn": "Công việc văn phòng, ngồi nhiều, chủ yếu sinh hoạt nhẹ tại nhà."
    },
    "lightly_active": {
        "key": "lightly_active",
        "name_vn": "Vận động nhẹ",
        "multiplier": 1.375,
        "description_vn": "Tập luyện nhẹ khoảng 1–3 ngày/tuần.",
        "example_vn": "Đi bộ hàng ngày, yoga nhẹ hoặc thể dục nhịp điệu 20-30 phút."
    },
    "moderately_active": {
        "key": "moderately_active",
        "name_vn": "Vận động vừa",
        "multiplier": 1.55,
        "description_vn": "Tập luyện vừa phải 3–5 ngày/tuần.",
        "example_vn": "Chạy bộ, bơi lội, tập gym hoặc đạp xe 45-60 phút mỗi buổi."
    },
    "very_active": {
        "key": "very_active",
        "name_vn": "Vận động nhiều",
        "multiplier": 1.725,
        "description_vn": "Tập luyện cường độ cao 6–7 ngày/tuần.",
        "example_vn": "Chơi thể thao nặng, rèn luyện thể lực chuyên sâu hầu hết các ngày."
    },
    "extra_active": {
        "key": "extra_active",
        "name_vn": "Vận động rất nhiều",
        "multiplier": 1.9,
        "description_vn": "Vận động viên hoặc lao động thể lực rất nặng.",
        "example_vn": "Tập luyện cường độ cao 2 lần/ngày hoặc công việc thể lực liên tục."
    }
}

# Backend single source of truth for Goals (Phần 5)
GOALS: Dict[str, Dict[str, Any]] = {
    "slow_weight_loss": {
        "key": "slow_weight_loss",
        "name_vn": "Giảm cân chậm",
        "category": "weight_loss",
        "calorie_adjustment_description": "-250 kcal/ngày (~0.25 kg/tuần)",
        "explanation_vn": "Phù hợp nếu muốn giảm cân từ từ, bền vững, giữ tối đa khối lượng cơ bắp."
    },
    "moderate_weight_loss": {
        "key": "moderate_weight_loss",
        "name_vn": "Giảm cân vừa",
        "category": "weight_loss",
        "calorie_adjustment_description": "-500 kcal/ngày (~0.5 kg/tuần)",
        "explanation_vn": "Tạo mức thâm hụt vừa phải, tốc độ giảm mỡ tiêu chuẩn và an toàn."
    },
    "aggressive_weight_loss": {
        "key": "aggressive_weight_loss",
        "name_vn": "Giảm cân nhanh",
        "category": "weight_loss",
        "calorie_adjustment_description": "-750 kcal/ngày (~0.75 kg/tuần)",
        "explanation_vn": "Tạo mức thâm hụt cao, yêu cầu kiểm soát chặt chẽ dinh dưỡng và protein."
    },
    "maintenance": {
        "key": "maintenance",
        "name_vn": "Duy trì cân nặng",
        "category": "maintenance",
        "calorie_adjustment_description": "Cân bằng calo tiêu thụ (0 kcal thâm hụt)",
        "explanation_vn": "Giữ vững chỉ số cơ thể, tập trung vào thói quen ăn uống lành mạnh."
    },
    "slow_weight_gain": {
        "key": "slow_weight_gain",
        "name_vn": "Tăng cân chậm",
        "category": "weight_gain",
        "calorie_adjustment_description": "+250 kcal/ngày (~0.25 kg/tuần)",
        "explanation_vn": "Tăng cân từ từ, hạn chế tối đa tích trữ mỡ thừa."
    },
    "moderate_weight_gain": {
        "key": "moderate_weight_gain",
        "name_vn": "Tăng cân vừa",
        "category": "weight_gain",
        "calorie_adjustment_description": "+500 kcal/ngày (~0.5 kg/tuần)",
        "explanation_vn": "Bổ sung lượng calo dồi dào giúp cải thiện thể trạng cân nặng."
    },
    "muscle_gain": {
        "key": "muscle_gain",
        "name_vn": "Tăng cơ",
        "category": "muscle_gain",
        "calorie_adjustment_description": "+300 kcal/ngày + Protein cao",
        "explanation_vn": "Ưu tiên đủ protein và calo thặng dư nhẹ để tối ưu tổng hợp cơ bắp."
    }
}

class NutritionCalculator:
    
    @staticmethod
    def get_activity_metadata() -> List[Dict[str, Any]]:
        return list(ACTIVITY_LEVELS.values())

    @staticmethod
    def get_goal_metadata() -> List[Dict[str, Any]]:
        return list(GOALS.values())

    @staticmethod
    def calculate_bmr(weight_kg: float, height_cm: float, age: int, sex: str) -> float:
        """
        Calculate Basal Metabolic Rate (BMR) using Mifflin-St Jeor equation.
        Men: BMR = (10 * weight in kg) + (6.25 * height in cm) - (5 * age) + 5
        Women: BMR = (10 * weight in kg) + (6.25 * height in cm) - (5 * age) - 161
        """
        base = (10.0 * float(weight_kg)) + (6.25 * float(height_cm)) - (5.0 * float(age))
        if sex.lower() == "male":
            return round(base + 5.0, 1)
        else:
            return round(base - 161.0, 1)
    
    @staticmethod
    def calculate_tdee(bmr: float, activity_level: str) -> float:
        """Calculate Total Daily Energy Expenditure (TDEE) with 5 activity tiers."""
        act_info = ACTIVITY_LEVELS.get(activity_level.lower())
        factor = act_info["multiplier"] if act_info else 1.55
        return round(bmr * factor, 1)
    
    @staticmethod
    def calculate_daily_targets(
        weight_kg: float,
        height_cm: float,
        age: int,
        sex: str, 
        activity_level: str,
        goal: str,
        weekly_weight_change_goal: Optional[float] = None
    ) -> Dict[str, float]:
        """
        Calculate full nutrition profile targets deterministically:
        - BMR
        - TDEE
        - Daily Calories adjusted by Goal or specific weekly target
        - Protein Target (g)
        - Fat Target (g)
        - Carb Target (g)
        """
        bmr = NutritionCalculator.calculate_bmr(weight_kg, height_cm, age, sex)
        tdee = NutritionCalculator.calculate_tdee(bmr, activity_level)
        
        # 1. Calorie Adjustment
        normalized_goal = goal.lower()
        if weekly_weight_change_goal is not None and weekly_weight_change_goal != 0:
            # 1 kg body fat ≈ 7700 kcal -> daily change = (kg_week * 7700) / 7
            daily_adj = (float(weekly_weight_change_goal) * 7700.0) / 7.0
            daily_calories = tdee + daily_adj
        else:
            # Goal-based standard adjustments
            if normalized_goal in ["slow_weight_loss"]:
                daily_calories = tdee - 250.0
            elif normalized_goal in ["moderate_weight_loss", "weight_loss", "lose_weight"]:
                daily_calories = tdee - 500.0
            elif normalized_goal in ["aggressive_weight_loss"]:
                daily_calories = tdee - 750.0
            elif normalized_goal in ["slow_weight_gain"]:
                daily_calories = tdee + 250.0
            elif normalized_goal in ["moderate_weight_gain", "weight_gain", "gain_weight"]:
                daily_calories = tdee + 500.0
            elif normalized_goal in ["muscle_gain"]:
                daily_calories = tdee + 300.0
            else:  # maintenance / maintain_weight
                daily_calories = tdee
                
        # Safety floor for calories
        min_cal = 1500.0 if sex.lower() == "male" else 1200.0
        daily_calories = max(min_cal, round(daily_calories, 1))
        
        # 2. Protein calculation (g/kg bodyweight based on goal)
        if normalized_goal in ["muscle_gain"]:
            protein_g = round(2.0 * float(weight_kg), 1)
        elif normalized_goal in ["slow_weight_loss", "moderate_weight_loss", "aggressive_weight_loss", "weight_loss", "lose_weight"]:
            protein_g = round(1.8 * float(weight_kg), 1)  # Higher protein to preserve lean muscle during deficit
        else:
            protein_g = round(1.5 * float(weight_kg), 1)
            
        # 3. Fat calculation: ~25% to 30% of total calories (9 kcal/g)
        fat_calories = daily_calories * 0.25
        fat_g = round(fat_calories / 9.0, 1)
        
        # 4. Carbohydrates: Remaining calories divided by 4 kcal/g
        used_calories = (protein_g * 4.0) + (fat_g * 9.0)
        remaining_calories = max(0.0, daily_calories - used_calories)
        carbs_g = round(remaining_calories / 4.0, 1)
        
        return {
            "bmr": bmr,
            "tdee": tdee,
            "daily_calories": daily_calories,
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g
        }
        
    @staticmethod
    def tier_for(total_score: float) -> tuple:
        """Vietnamese tier name and colour for a 0-100 score (Phần 10)."""
        if total_score >= 86.0:
            return "Rất phù hợp", "#10B981"  # Emerald Green
        if total_score >= 71.0:
            return "Phù hợp", "#3B82F6"  # Blue
        if total_score >= 51.0:
            return "Khá phù hợp", "#F59E0B"  # Amber
        if total_score >= 31.0:
            return "Ít phù hợp", "#F97316"  # Orange
        return "Không phù hợp", "#EF4444"  # Red

    @staticmethod
    def calculate_compatibility(
        serving_nutrition: Dict[str, float],
        user_nutrition_profile: Dict[str, float],
        user_goal: str = "maintenance"
    ) -> PersonalizedScore:
        """
        Compute Vietnamese Recipe Compatibility Score (0 to 100):
        Tiers (Phần 10 & 11):
        - 0–30: Không phù hợp
        - 31–50: Ít phù hợp
        - 51–70: Khá phù hợp
        - 71–85: Phù hợp
        - 86–100: Rất phù hợp
        """
        cal_val = float(serving_nutrition.get("calories", 0.0))
        prot_val = float(serving_nutrition.get("protein", 0.0))
        carb_val = float(serving_nutrition.get("carbs", 0.0))
        fat_val = float(serving_nutrition.get("fat", 0.0))
        
        target_cal = max(1.0, float(user_nutrition_profile.get("daily_calories", 2000.0)))
        target_prot = max(1.0, float(user_nutrition_profile.get("protein_g", 120.0)))
        
        cal_pct = (cal_val / target_cal) * 100.0
        prot_pct = (prot_val / target_prot) * 100.0
        
        # 1. Calorie Budget Sub-Score (max 40 pts)
        if 20.0 <= cal_pct <= 35.0:
            cal_score = 40.0
            cal_fit = "Lượng calo tối ưu cho một bữa ăn (20% - 35% mục tiêu ngày)"
        elif 15.0 <= cal_pct < 20.0 or 35.0 < cal_pct <= 42.0:
            cal_score = 32.0
            cal_fit = "Hơi nhẹ hoặc hơi nhiều calo cho một bữa"
        elif 10.0 <= cal_pct < 15.0 or 42.0 < cal_pct <= 50.0:
            cal_score = 22.0
            cal_fit = "Lệch đáng kể so với mức calo khuyến nghị một bữa"
        else:
            cal_score = max(5.0, 40.0 - abs(cal_pct - 30.0) * 1.2)
            cal_fit = "Khẩu phần calo quá thấp hoặc quá cao cho một bữa"
            
        # 2. Protein Adequacy Sub-Score (max 30 pts)
        if prot_pct >= 25.0:
            prot_score = 30.0
            prot_fit = "Lượng protein dồi dào, xuất sắc"
        elif 18.0 <= prot_pct < 25.0:
            prot_score = 24.0
            prot_fit = "Lượng protein vừa phải"
        elif 10.0 <= prot_pct < 18.0:
            prot_score = 16.0
            prot_fit = "Lượng protein thấp"
        else:
            prot_score = max(5.0, prot_pct * 1.5)
            prot_fit = "Lượng protein rất thấp"
            
        # 3. Macro Balance Sub-Score (max 20 pts)
        meal_total_cal = max(1.0, (prot_val * 4.0) + (carb_val * 4.0) + (fat_val * 9.0))
        fat_cal_ratio = (fat_val * 9.0) / meal_total_cal
        
        if fat_cal_ratio <= 0.35:
            macro_score = 20.0
            macro_fit = "Tỷ lệ dưỡng chất Macro cân đối lành mạnh"
        elif fat_cal_ratio <= 0.45:
            macro_score = 14.0
            macro_fit = "Tỷ lệ chất béo hơi cao"
        else:
            macro_score = 8.0
            macro_fit = "Tỷ lệ chất béo cao"
            
        # 4. Goal Alignment Sub-Score (max 10 pts)
        goal_score = 10.0
        normalized_goal = user_goal.lower()
        if "loss" in normalized_goal or "lose" in normalized_goal:
            if cal_pct <= 32.0 and prot_pct >= 25.0:
                goal_score = 10.0
            elif cal_pct > 40.0:
                goal_score = 4.0
            else:
                goal_score = 7.0
        elif "muscle" in normalized_goal:
            if prot_pct >= 28.0:
                goal_score = 10.0
            else:
                goal_score = 6.0
        elif "gain" in normalized_goal:
            if cal_pct >= 28.0:
                goal_score = 10.0
            else:
                goal_score = 7.0
                
        total_score = round(min(100.0, max(0.0, cal_score + prot_score + macro_score + goal_score)), 1)
        
        tier, color = NutritionCalculator.tier_for(total_score)

        return PersonalizedScore(
            score=total_score,
            tier=tier,
            color=color,
            breakdown={
                "calorie_subscore": round(cal_score, 1),
                "protein_subscore": round(prot_score, 1),
                "macro_subscore": round(macro_score, 1),
                "goal_subscore": round(goal_score, 1)
            },
            calorie_fit=cal_fit,
            protein_fit=prot_fit,
            macro_balance_fit=macro_fit
        )
