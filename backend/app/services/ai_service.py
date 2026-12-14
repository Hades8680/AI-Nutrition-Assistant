import os
import json
from typing import Dict, Any, List, Optional
import httpx
from app.core.config import settings

class AIService:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.base_url = settings.OPENAI_BASE_URL
        self.model = settings.AI_MODEL

    async def _call_llm(self, prompt: str, system_message: str) -> Optional[str]:
        if not self.api_key or self.api_key == "":
            return None
            
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_message},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.4
                    }
                )
                if res.status_code == 200:
                    data = res.json()
                    return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    def _generate_deterministic_fallback(
        self,
        recipe_name: str,
        user_goal: str,
        user_profile_summary: Dict[str, Any],
        calculated_nutrition: Dict[str, Any],
        compatibility_score: float,
        compatibility_tier: str
    ) -> Dict[str, Any]:
        """
        Produce high-quality, highly personalized Vietnamese fallback response
        tailored specifically to user's goal and pre-calculated numbers.
        """
        meal_cal = calculated_nutrition.get("calories", 0.0)
        meal_prot = calculated_nutrition.get("protein", 0.0)
        meal_carb = calculated_nutrition.get("carbs", 0.0)
        meal_fat = calculated_nutrition.get("fat", 0.0)
        cal_pct = calculated_nutrition.get("calories_percentage", 0.0)
        prot_pct = calculated_nutrition.get("protein_percentage", 0.0)
        
        goal_labels = {
            "slow_weight_loss": "giảm cân từ từ",
            "moderate_weight_loss": "giảm cân vừa",
            "aggressive_weight_loss": "giảm cân nhanh",
            "weight_loss": "giảm cân",
            "lose_weight": "giảm cân",
            "maintenance": "duy trì vóc dáng",
            "maintain_weight": "duy trì cân nặng",
            "slow_weight_gain": "tăng cân chậm",
            "moderate_weight_gain": "tăng cân vừa",
            "weight_gain": "tăng cân",
            "gain_weight": "tăng cân",
            "muscle_gain": "tăng cơ bắp"
        }
        goal_vn = goal_labels.get(user_goal.lower(), "dinh dưỡng cá nhân")

        # Context-specific explanation based on goal
        if "loss" in user_goal.lower() or "lose" in user_goal.lower():
            explanation = (
                f"Dựa trên mục tiêu {goal_vn} của bạn, món '{recipe_name}' đạt mức '{compatibility_tier}' ({compatibility_score}/100). "
                f"Mỗi khẩu phần cung cấp {meal_cal} kcal (chiếm {cal_pct:.1f}% ngân sách calo ngày) và {meal_prot}g protein "
                f"(đáp ứng {prot_pct:.1f}% mục tiêu protein), hỗ trợ kiểm soát calo tốt và duy trì cơ bắp."
            )
            recommendations = []
            if cal_pct > 32:
                recommendations.append("Giảm 1 thìa dầu ăn hoặc bơ khi xào nấu để tiết kiệm ~100-120 kcal.")
            if prot_pct < 25:
                recommendations.append("Bổ sung thêm 50g ức gà, tôm hoặc đậu phụ để tăng lượng protein cho bữa ăn.")
            if not recommendations:
                recommendations.append("Khẩu phần ăn cân đối, phù hợp làm bữa chính lành mạnh trong thực đơn giảm cân.")
                
        elif "muscle" in user_goal.lower():
            explanation = (
                f"Dựa trên mục tiêu {goal_vn} của bạn, món '{recipe_name}' được đánh giá '{compatibility_tier}' ({compatibility_score}/100). "
                f"Món ăn cung cấp {meal_prot}g protein ({prot_pct:.1f}% mục tiêu ngày) cùng {meal_cal} kcal ({cal_pct:.1f}% calo ngày), "
                f"rất phù hợp để phục hồi và tổng hợp cơ bắp sau khi tập luyện."
            )
            recommendations = []
            if prot_pct < 30:
                recommendations.append("Có thể thêm 1 quả trứng hoặc 50g thịt nạc để tối ưu hóa lượng protein tổng hợp cơ.")
            if cal_pct < 25:
                recommendations.append("Kết hợp thêm 1 phần tinh bột phức như yến mạch, khoai lang hoặc gạo lứt để nạp đủ năng lượng tập luyện.")
            if not recommendations:
                recommendations.append("Hàm lượng protein và calo xuất sắc cho mục tiêu phát triển cơ bắp.")
                
        elif "gain" in user_goal.lower():
            explanation = (
                f"Dựa trên mục tiêu {goal_vn} của bạn, món '{recipe_name}' đạt mức '{compatibility_tier}' ({compatibility_score}/100). "
                f"Khẩu phần mang lại {meal_cal} kcal ({cal_pct:.1f}% nhu cầu ngày) giúp bạn dễ dàng đạt mức thặng dư năng lượng cần thiết."
            )
            recommendations = [
                "Có thể bổ sung thêm một ít hạt dinh dưỡng (hạnh nhân, óc chó) hoặc dầu ô liu để tăng calo lành mạnh mà không làm tăng quá nhiều thể tích thức ăn."
            ]
        else:  # maintenance
            explanation = (
                f"Dựa trên mục tiêu {goal_vn} của bạn, món '{recipe_name}' đạt mức '{compatibility_tier}' ({compatibility_score}/100). "
                f"Khẩu phần cung cấp {meal_cal} kcal ({cal_pct:.1f}% calo ngày) và {meal_prot}g protein ({prot_pct:.1f}% protein ngày), "
                f"tạo sự cân bằng lý tưởng cho năng lượng cả ngày."
            )
            recommendations = [
                "Tăng cường thêm một phần salad rau xanh tươi để bổ sung chất xơ và vi chất dinh dưỡng."
            ]

        return {
            "explanation": explanation,
            "recommendations": recommendations
        }

    async def generate_personalized_explanation(
        self,
        recipe_name: str,
        user_goal: str,
        user_profile_summary: Dict[str, Any],
        calculated_nutrition: Dict[str, Any],
        compatibility_score: float,
        compatibility_tier: str
    ) -> Dict[str, Any]:
        """
        AI generates natural language explanation and recipe adjustment recommendations
        from pre-calculated deterministic numbers. AI NEVER computes or invents calories/macros (Phần 8 & 9).
        """
        fallback = self._generate_deterministic_fallback(
            recipe_name=recipe_name,
            user_goal=user_goal,
            user_profile_summary=user_profile_summary,
            calculated_nutrition=calculated_nutrition,
            compatibility_score=compatibility_score,
            compatibility_tier=compatibility_tier
        )

        meal_cal = calculated_nutrition.get("calories", 0.0)
        meal_prot = calculated_nutrition.get("protein", 0.0)
        meal_carb = calculated_nutrition.get("carbs", 0.0)
        meal_fat = calculated_nutrition.get("fat", 0.0)
        cal_pct = calculated_nutrition.get("calories_percentage", 0.0)
        prot_pct = calculated_nutrition.get("protein_percentage", 0.0)

        system_message = (
            "Bạn là trợ lý dinh dưỡng AI cá nhân hóa chuyên nghiệp. "
            "QUY TẮC BẮT BUỘC: Bạn TUYỆT ĐỐI KHÔNG tự tính toán, thay đổi hay suy đoán số liệu calo, protein, carb, fat. "
            "Mọi số liệu dinh dưỡng đã được hệ thống backend tính toán chính xác và cung cấp sẵn. "
            "Nhiệm vụ của bạn là diễn giải số liệu bằng tiếng Việt tự nhiên và đưa ra gợi ý điều chỉnh thực tế phù hợp với mục tiêu của người dùng."
        )

        prompt = f"""
DỮ LIỆU ĐÃ TÍNH TOÁN TỪ HỆ THỐNG:
- Tên món ăn: {recipe_name}
- Mục tiêu người dùng: {user_goal}
- Mục tiêu ngày của người dùng: {user_profile_summary.get('daily_calories')} kcal, {user_profile_summary.get('protein_g')}g protein
- Dinh dưỡng 1 khẩu phần phân tích: {meal_cal} kcal ({cal_pct:.1f}% ngân sách ngày), {meal_prot}g protein ({prot_pct:.1f}% mục tiêu ngày), {meal_carb}g carbs, {meal_fat}g fat
- Đánh giá phù hợp: {compatibility_score}/100 ({compatibility_tier})

YÊU CẦU:
1. Giải thích ngắn gọn bằng tiếng Việt (2-3 câu), bắt đầu hoặc làm rõ "Dựa trên mục tiêu [mục tiêu] của bạn...", phân tích vì sao món ăn phù hợp hoặc chưa tối ưu theo đúng các số liệu trên.
2. Đưa ra 1-2 gợi ý thực tế để điều chỉnh nguyên liệu (ví dụ: giảm dầu mỡ, tăng rau, tăng đạm nạc, thay đổi gia vị...).
3. Xuất kết quả đúng định dạng JSON: {{"explanation": "...", "recommendations": ["..."]}}
"""
        llm_response = await self._call_llm(prompt, system_message)
        if llm_response:
            try:
                clean_json = llm_response.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(clean_json)
                if "explanation" in parsed and "recommendations" in parsed:
                    return {
                        "explanation": parsed["explanation"],
                        "recommendations": parsed["recommendations"] if isinstance(parsed["recommendations"], list) else [parsed["recommendations"]]
                    }
            except Exception:
                pass
                
        return fallback

    async def normalize_ingredient_name(self, raw_name: str) -> str:
        """AI Task #2: Map colloquial/Vietnamese ingredient names to base nutrition items"""
        clean = raw_name.lower().strip()
        
        # Fast rule-based mapping
        mapping = {
            "ức gà": "chicken breast",
            "thịt gà": "chicken",
            "dầu ô liu": "olive oil",
            "dầu oliu": "olive oil",
            "dầu ăn": "vegetable oil",
            "tỏi": "garlic",
            "hành tây": "onion",
            "cà chua": "tomato",
            "mì ý": "pasta",
            "nui": "pasta",
            "trứng": "egg",
            "trứng gà": "egg",
            "cá hồi": "salmon",
            "thịt bò": "beef",
            "bông cải xanh": "broccoli",
            "súp lơ": "broccoli",
            "bơ": "butter",
            "phô mai": "parmesan cheese",
        }
        for vn_term, en_term in mapping.items():
            if vn_term in clean:
                return en_term
                
        prompt = f"Normalize the food ingredient '{raw_name}' to a standard generic food name in English (e.g., 'chicken breast', 'olive oil', 'pasta'). Output only the single name."
        llm_res = await self._call_llm(prompt, "You are a culinary data normalizer. Output only the normalized ingredient name.")
        if llm_res and len(llm_res) < 50:
            return llm_res.strip().lower()
            
        return raw_name

    async def generate_smart_substitutions(
        self,
        recipe_name: str,
        ingredients: List[str],
        user_goal: str = "maintenance"
    ) -> List[Dict[str, Any]]:
        """
        AI & Deterministic Rule Engine to suggest healthy, low-calorie, high-protein ingredient substitutions
        without sacrificing flavor and texture.
        """
        rules = [
            {
                "pattern": r"(đường|sugar|sữa đặc|sirô|siro)",
                "substitute": "Cỏ ngọt Stevia, La Hán Quả hoặc Mật ong nguyên chất",
                "calorie_delta": "-60 đến -100 kcal",
                "benefit": "Chỉ số đường huyết (GI) thấp, hạn chế tích mỡ bụng và tránh tăng vọt insulin."
            },
            {
                "pattern": r"(ba chỉ|thịt mỡ|thịt ba rọi|mỡ heo|mỡ lợn|da gà)",
                "substitute": "Thịt nạc thăn heo, ức gà bỏ da hoặc bắp bò nạc",
                "calorie_delta": "-120 đến -180 kcal",
                "benefit": "Cắt giảm 60% chất béo bão hòa có hại, bổ sung lượng protein tinh khiết giúp săn chắc cơ."
            },
            {
                "pattern": r"(dầu ăn|dầu chiên|bơ|shortening|mỡ)",
                "substitute": "Dầu ô liu xịt lớp mỏng hoặc chế biến bằng Nồi chiên không dầu",
                "calorie_delta": "-90 đến -130 kcal",
                "benefit": "Bổ sung chất béo không bão hòa đơn tốt cho tim mạch và giảm tải calo dư thừa."
            },
            {
                "pattern": r"(mayonnaise|sốt béo|sốt phô mai)",
                "substitute": "Sốt Sữa chua Hy Lạp (Greek Yogurt) trộn mù tạt vàng và nước cốt chanh",
                "calorie_delta": "-80 đến -120 kcal",
                "benefit": "Cung cấp lợi khuẩn đường ruột (probiotic) và tăng lượng protein hấp thụ."
            },
            {
                "pattern": r"(cơm trắng|gạo trắng|mì tôm|mì gói|bún tươi)",
                "substitute": "Gạo lứt tím/huyết rồng, bún lứt, mì soba kiều mạch hoặc khoai lang luộc",
                "calorie_delta": "-40 kcal / Giàu chất xơ",
                "benefit": "Chỉ số no (Satiety Index) cao, giữ cảm giác no lâu hơn 3-4 tiếng, ổn định tiêu hóa."
            },
            {
                "pattern": r"(muối|nước mắm|bột nêm|mì chính|hạt nêm)",
                "substitute": "Nước mắm giảm mặn 50%, bột tỏi sấy, tiêu đen, ớt bột và thảo mộc hương thảo",
                "calorie_delta": "Giảm 60% Natri",
                "benefit": "Ngăn chặn tình trạng tích nước dưới da, tốt cho huyết áp và sức khỏe tim mạch."
            },
            {
                "pattern": r"(nước cốt dừa|kem tươi|whipping cream)",
                "substitute": "Sữa đậu nành nguyên chất không đường hoặc sữa tươi tách béo",
                "calorie_delta": "-80 đến -110 kcal",
                "benefit": "Thơm béo thanh nhẹ, giảm calo đặc và hạn chế cholesterol xấu."
            }
        ]

        substitutions: List[Dict[str, Any]] = []
        matched_patterns = set()

        import re
        for ing in ingredients:
            ing_lower = ing.lower()
            for r in rules:
                if re.search(r["pattern"], ing_lower) and r["pattern"] not in matched_patterns:
                    matched_patterns.add(r["pattern"])
                    substitutions.append({
                        "original_ingredient": ing.strip(),
                        "substitute_name": r["substitute"],
                        "calorie_delta": r["calorie_delta"],
                        "benefit": r["benefit"]
                    })
                    if len(substitutions) >= 4:
                        break

        # Fallback if no specific high-calorie pattern found
        if not substitutions:
            substitutions.append({
                "original_ingredient": "Gia vị chế biến tổng hợp",
                "substitute_name": "Tăng cường tỏi tươi đập dập, gừng, sả và ớt tươi",
                "calorie_delta": "Tiết kiệm calo gia vị",
                "benefit": "Kích thích quá trình trao đổi chất tự nhiên (metabolism) và gia tăng hương vị đậm đà."
            })

        return substitutions

# Singleton instance
ai_service = AIService()
