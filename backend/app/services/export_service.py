import json
import csv
import io
from typing import Dict, Any, List

class ExportService:
    @staticmethod
    def format_export_payload(recipe_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Standardize export payload to match official prompt specification:
        {
          "recipe": { "name": "...", "source_url": "...", "servings": 4 },
          "ingredients": [...],
          "instructions": [...],
          "nutrition": { "calories": 0, "protein": 0, "carbs": 0, "fat": 0 },
          "personalized_analysis": { "score": 0, "level": "...", "recommendation": "..." }
        }
        """
        recipe_info = {
            "name": recipe_data.get("name") or recipe_data.get("recipe", {}).get("name", "Công thức"),
            "source_url": recipe_data.get("source_url") or recipe_data.get("recipe", {}).get("source_url", ""),
            "servings": recipe_data.get("servings") or recipe_data.get("recipe", {}).get("servings", 1)
        }

        # Ingredients normalization
        raw_ingredients = recipe_data.get("ingredients", [])
        ingredients_list = []
        for ing in raw_ingredients:
            ingredients_list.append({
                "name": ing.get("name") or ing.get("normalized_name", ""),
                "quantity": ing.get("quantity", 0),
                "unit": ing.get("unit", ""),
                "calories": round(float(ing.get("calories", 0.0)), 1),
                "protein": round(float(ing.get("protein", 0.0)), 1),
                "carbs": round(float(ing.get("carbs", 0.0)), 1),
                "fat": round(float(ing.get("fat", 0.0)), 1)
            })

        instructions_list = recipe_data.get("instructions", [])

        # Nutrition normalization
        nut_source = recipe_data.get("nutrition") or recipe_data.get("nutrition_per_serving") or recipe_data.get("total_nutrition", {})
        nutrition_dict = {
            "calories": round(float(nut_source.get("calories", 0.0)), 1),
            "protein": round(float(nut_source.get("protein", 0.0)), 1),
            "carbs": round(float(nut_source.get("carbs", 0.0)), 1),
            "fat": round(float(nut_source.get("fat", 0.0)), 1)
        }

        # Personalized analysis normalization
        pers_source = recipe_data.get("personalized_analysis") or recipe_data.get("user_personalized_analysis", {})
        comp = pers_source.get("compatibility", {})
        
        # Recommendations text
        recs = pers_source.get("ai_recommendations", [])
        explanation = pers_source.get("ai_explanation") or pers_source.get("recommendation") or ""
        if recs and isinstance(recs, list):
            rec_text = f"{explanation} Gợi ý: {'; '.join(recs)}" if explanation else "; ".join(recs)
        else:
            rec_text = explanation

        pers_dict = {
            "score": round(float(comp.get("score", pers_source.get("score", 0.0))), 1),
            "level": comp.get("tier", pers_source.get("level", "Chưa xếp hạng")),
            "recommendation": rec_text.strip()
        }

        # Extra metric context if available
        user_targets = pers_source.get("user_targets") or {}
        if not user_targets and "personalized_metrics" in pers_source:
            pm = pers_source["personalized_metrics"]
            user_targets = {
                "daily_calories": pm.get("calories", {}).get("daily_target", 2000.0),
                "daily_protein": pm.get("protein", {}).get("daily_target", 120.0)
            }

        return {
            "recipe": recipe_info,
            "ingredients": ingredients_list,
            "instructions": instructions_list,
            "nutrition": nutrition_dict,
            "personalized_analysis": pers_dict,
            "_user_targets": user_targets
        }

    @staticmethod
    def to_json(recipe_data: Dict[str, Any]) -> str:
        """Export full recipe and personalized nutrition analysis as formatted JSON."""
        formatted = ExportService.format_export_payload(recipe_data)
        # Remove internal helper keys
        formatted.pop("_user_targets", None)
        return json.dumps(formatted, indent=2, ensure_ascii=False)

    @staticmethod
    def to_csv(recipe_data: Dict[str, Any]) -> bytes:
        """
        Export structured recipe and nutrition profile as CSV with UTF-8 BOM.
        Compatible with Microsoft Excel, Google Sheets, and LibreOffice without encoding errors.
        """
        formatted = ExportService.format_export_payload(recipe_data)
        recipe_name = formatted["recipe"]["name"]
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # 1. Ingredients Table
        writer.writerow(["Recipe", "Ingredient", "Quantity", "Unit", "Calories", "Protein", "Carbs", "Fat"])
        for ing in formatted["ingredients"]:
            writer.writerow([
                recipe_name,
                ing["name"],
                ing["quantity"],
                ing["unit"],
                ing["calories"],
                ing["protein"],
                ing["carbs"],
                ing["fat"]
            ])
            
        writer.writerow([])  # Spacer row
        
        # 2. Personalized Result Table
        writer.writerow([
            "Recipe",
            "Calories",
            "Protein",
            "Carbs",
            "Fat",
            "User Target Calories",
            "User Target Protein",
            "Compatibility Score",
            "Compatibility Level",
            "Recommendation"
        ])
        
        user_targets = formatted.get("_user_targets", {})
        writer.writerow([
            recipe_name,
            formatted["nutrition"]["calories"],
            formatted["nutrition"]["protein"],
            formatted["nutrition"]["carbs"],
            formatted["nutrition"]["fat"],
            user_targets.get("daily_calories", "N/A"),
            user_targets.get("daily_protein", "N/A"),
            formatted["personalized_analysis"]["score"],
            formatted["personalized_analysis"]["level"],
            formatted["personalized_analysis"]["recommendation"]
        ])
        
        writer.writerow([])
        
        # 3. Instructions (if present)
        if formatted["instructions"]:
            writer.writerow(["=== HƯỚNG DẪN THỰC HIỆN ==="])
            for idx, step in enumerate(formatted["instructions"], 1):
                writer.writerow([f"Bước {idx}", step])
        
        # Return UTF-8 encoded bytes with BOM (utf-8-sig) for 100% Vietnamese compatibility in Excel
        return output.getvalue().encode("utf-8-sig")
