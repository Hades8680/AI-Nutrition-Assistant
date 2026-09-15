from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Optional
from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.user import User
from app.models.profile import UserProfile, NutritionProfile
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory
from app.schemas.recipe import (
    RecipeAnalyzeRequest, RecipeAnalyzeResponse, RecipeNutritionBreakdown,
    IngredientItem, RecipeHistoryItem
)
from app.schemas.nutrition import NutritionSummary, CompatibilityMetric, PersonalizedAnalysis
from app.services.nutrition_calculator import NutritionCalculator
from app.services.nutrition_provider import nutrition_provider
from app.services.recipe_extractor import RecipeExtractor
from app.services.ai_service import ai_service
from app.services.export_service import ExportService

router = APIRouter(prefix="/recipes", tags=["Recipes & Nutrition Analysis"])

@router.post("/analyze", response_model=RecipeAnalyzeResponse)
async def analyze_recipe(
    req: RecipeAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Recipe Extraction (from raw HTML, raw text, or structured ingredients)
    extracted_data = {}
    if req.raw_html:
        extracted_data = RecipeExtractor.extract_from_html(req.raw_html, req.source_url or "https://example.com/recipe")
        recipe_name = req.name or extracted_data.get("name", "Món ăn phát hiện được")
        servings = req.servings or extracted_data.get("servings", 1)
        ingredients_list = req.ingredients or extracted_data.get("ingredients", [])
        instructions = req.instructions or extracted_data.get("instructions", [])
    elif req.raw_ingredients_text:
        recipe_name = req.name or "Công thức tùy chỉnh"
        servings = req.servings or 1
        ingredients_list = [RecipeExtractor.parse_ingredient_line(line) for line in req.raw_ingredients_text]
        instructions = req.instructions or []
    else:
        recipe_name = req.name or "Công thức phân tích"
        servings = req.servings or 1
        ingredients_list = req.ingredients or []
        instructions = req.instructions or []

    if not ingredients_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không tìm thấy danh sách nguyên liệu để phân tích dinh dưỡng."
        )

    # 2. Calculate Nutrition for each ingredient
    detailed_ingredients: List[IngredientItem] = []
    total_cal, total_prot, total_carb, total_fat, total_fiber = 0.0, 0.0, 0.0, 0.0, 0.0

    for item in ingredients_list:
        nut = await nutrition_provider.get_ingredient_nutrition(
            name=item.name,
            quantity=item.quantity,
            unit=item.unit
        )
        ing_item = IngredientItem(
            raw_text=item.raw_text or f"{item.quantity} {item.unit} {item.name}",
            name=item.name,
            quantity=item.quantity,
            unit=item.unit,
            calories=nut["calories"],
            protein=nut["protein"],
            carbs=nut["carbs"],
            fat=nut["fat"]
        )
        detailed_ingredients.append(ing_item)
        total_cal += nut["calories"]
        total_prot += nut["protein"]
        total_carb += nut["carbs"]
        total_fat += nut["fat"]
        total_fiber += nut.get("fiber", 0.0)

    # 3. Calculate Per-Serving & Selected Serving Nutrition
    servings_count = max(1, servings)
    selected_serving = max(0.1, req.selected_serving or 1.0)
    
    per_serving_cal = round(total_cal / servings_count, 1)
    per_serving_prot = round(total_prot / servings_count, 1)
    per_serving_carb = round(total_carb / servings_count, 1)
    per_serving_fat = round(total_fat / servings_count, 1)
    per_serving_fiber = round(total_fiber / servings_count, 1)

    # Multiplied by selected serving
    serving_analyzed_cal = round(per_serving_cal * selected_serving, 1)
    serving_analyzed_prot = round(per_serving_prot * selected_serving, 1)
    serving_analyzed_carb = round(per_serving_carb * selected_serving, 1)
    serving_analyzed_fat = round(per_serving_fat * selected_serving, 1)
    serving_analyzed_fiber = round(per_serving_fiber * selected_serving, 1)

    # 4. Load User Profile & Nutrition Target
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    nut_profile = db.query(NutritionProfile).filter(NutritionProfile.user_id == current_user.id).first()
    
    user_goal = profile.goal if profile else "maintenance"
    daily_cal_target = nut_profile.daily_calories if nut_profile else 2000.0
    daily_prot_target = nut_profile.protein_g if nut_profile else 120.0
    daily_carb_target = nut_profile.carbs_g if nut_profile else 250.0
    daily_fat_target = nut_profile.fat_g if nut_profile else 65.0

    # 5. Deterministic Personalized Compatibility
    compatibility = NutritionCalculator.calculate_compatibility(
        serving_nutrition={
            "calories": serving_analyzed_cal,
            "protein": serving_analyzed_prot,
            "carbs": serving_analyzed_carb,
            "fat": serving_analyzed_fat
        },
        user_nutrition_profile={
            "daily_calories": daily_cal_target,
            "protein_g": daily_prot_target,
            "carbs_g": daily_carb_target,
            "fat_g": daily_fat_target
        },
        user_goal=user_goal
    )

    cal_pct = round((serving_analyzed_cal / max(1.0, daily_cal_target)) * 100.0, 1)
    prot_pct = round((serving_analyzed_prot / max(1.0, daily_prot_target)) * 100.0, 1)
    carb_pct = round((serving_analyzed_carb / max(1.0, daily_carb_target)) * 100.0, 1)
    fat_pct = round((serving_analyzed_fat / max(1.0, daily_fat_target)) * 100.0, 1)

    # 6. AI Explanation & Suggestions (Diễn giải dựa trên số liệu đã tính - AI KHÔNG TỰ TÍNH)
    ai_result = await ai_service.generate_personalized_explanation(
        recipe_name=recipe_name,
        user_goal=user_goal,
        user_profile_summary={"daily_calories": daily_cal_target, "protein_g": daily_prot_target},
        calculated_nutrition={
            "calories": serving_analyzed_cal,
            "protein": serving_analyzed_prot,
            "carbs": serving_analyzed_carb,
            "fat": serving_analyzed_fat,
            "calories_percentage": cal_pct,
            "protein_percentage": prot_pct
        },
        compatibility_score=compatibility.score,
        compatibility_tier=compatibility.tier
    )

    # 7. Save to Database (Recipe & User Recipe History)
    recipe_record = Recipe(
        name=recipe_name,
        source_url=req.source_url,
        servings=servings_count,
        instructions=instructions,
        total_calories=round(total_cal, 1),
        total_protein=round(total_prot, 1),
        total_carbs=round(total_carb, 1),
        total_fat=round(total_fat, 1)
    )
    db.add(recipe_record)
    db.flush()

    for item in detailed_ingredients:
        ing_record = RecipeIngredient(
            recipe_id=recipe_record.id,
            raw_text=item.raw_text,
            normalized_name=item.name,
            quantity=item.quantity,
            unit=item.unit,
            calories=item.calories,
            protein=item.protein,
            carbs=item.carbs,
            fat=item.fat
        )
        db.add(ing_record)

    personalized_dict = {
        "calories": {"value": serving_analyzed_cal, "daily_target": daily_cal_target, "percentage": cal_pct},
        "protein": {"value": serving_analyzed_prot, "daily_target": daily_prot_target, "percentage": prot_pct},
        "carbs": {"value": serving_analyzed_carb, "daily_target": daily_carb_target, "percentage": carb_pct},
        "fat": {"value": serving_analyzed_fat, "daily_target": daily_fat_target, "percentage": fat_pct},
        "breakdown": compatibility.breakdown,
        "user_targets": {
            "daily_calories": daily_cal_target,
            "daily_protein": daily_prot_target
        }
    }

    history_record = UserRecipeHistory(
        user_id=current_user.id,
        recipe_id=recipe_record.id,
        servings_analyzed=selected_serving,
        compatibility_score=compatibility.score,
        compatibility_tier=compatibility.tier,
        personalized_metrics=personalized_dict,
        ai_explanation=ai_result["explanation"]
    )
    db.add(history_record)
    db.commit()

    return RecipeAnalyzeResponse(
        recipe_id=recipe_record.id,
        name=recipe_name,
        source_url=req.source_url,
        servings=servings_count,
        selected_serving=selected_serving,
        instructions=instructions,
        nutrition=RecipeNutritionBreakdown(
            total=NutritionSummary(
                calories=round(total_cal, 1),
                protein=round(total_prot, 1),
                carbs=round(total_carb, 1),
                fat=round(total_fat, 1),
                fiber=round(total_fiber, 1)
            ),
            per_serving=NutritionSummary(
                calories=serving_analyzed_cal,
                protein=serving_analyzed_prot,
                carbs=serving_analyzed_carb,
                fat=serving_analyzed_fat,
                fiber=serving_analyzed_fiber
            ),
            ingredients_detail=detailed_ingredients
        ),
        personalized_analysis=PersonalizedAnalysis(
            servings=selected_serving,
            calories=CompatibilityMetric(value=serving_analyzed_cal, daily_target=daily_cal_target, percentage=cal_pct),
            protein=CompatibilityMetric(value=serving_analyzed_prot, daily_target=daily_prot_target, percentage=prot_pct),
            carbs=CompatibilityMetric(value=serving_analyzed_carb, daily_target=daily_carb_target, percentage=carb_pct),
            fat=CompatibilityMetric(value=serving_analyzed_fat, daily_target=daily_fat_target, percentage=fat_pct),
            compatibility=compatibility,
            ai_explanation=ai_result["explanation"],
            ai_recommendations=ai_result["recommendations"]
        ),
        analyzed_at=datetime.now(timezone.utc)
    )

@router.get("/me", response_model=List[RecipeHistoryItem])
@router.get("/history", response_model=List[RecipeHistoryItem])
def get_user_recipe_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    """Retrieve history of recipes analyzed by the authenticated user"""
    history_entries = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .all()
    )
    result = []
    for h in history_entries:
        recipe = h.recipe
        pers_cal = h.personalized_metrics.get("calories", {}).get("value", 0.0) if h.personalized_metrics else 0.0
        pers_prot = h.personalized_metrics.get("protein", {}).get("value", 0.0) if h.personalized_metrics else 0.0
        result.append(
            RecipeHistoryItem(
                id=h.id,
                recipe_id=recipe.id if recipe else "",
                recipe_name=recipe.name if recipe else "Chưa xác định",
                source_url=recipe.source_url if recipe else None,
                servings_analyzed=h.servings_analyzed,
                compatibility_score=h.compatibility_score,
                compatibility_tier=h.compatibility_tier,
                calories_per_serving=pers_cal,
                protein_per_serving=pers_prot,
                analyzed_at=h.analyzed_at
            )
        )
    return result

@router.delete("/history/{history_id}", status_code=status.HTTP_200_OK)
def delete_user_recipe_history_item(
    history_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a specific recipe history item for the authenticated user"""
    item = db.query(UserRecipeHistory).filter(
        UserRecipeHistory.id == history_id,
        UserRecipeHistory.user_id == current_user.id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục lịch sử cần xóa.")
    
    db.delete(item)
    db.commit()
    return {"message": "Đã xóa mục lịch sử thành công.", "id": history_id}

@router.delete("/history", status_code=status.HTTP_200_OK)
def clear_all_user_recipe_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clear all recipe analysis history for the authenticated user"""
    db.query(UserRecipeHistory).filter(UserRecipeHistory.user_id == current_user.id).delete()
    db.commit()
    return {"message": "Đã xóa toàn bộ lịch sử thành công."}

@router.get("/{id}")

def get_recipe_details(id: str, db: Session = Depends(get_db)):
    recipe = db.query(Recipe).filter(Recipe.id == id).first()
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")
    
    return {
        "id": recipe.id,
        "name": recipe.name,
        "source_url": recipe.source_url,
        "servings": recipe.servings,
        "instructions": recipe.instructions,
        "total_calories": recipe.total_calories,
        "total_protein": recipe.total_protein,
        "total_carbs": recipe.total_carbs,
        "total_fat": recipe.total_fat,
        "ingredients": [
            {
                "name": ing.normalized_name,
                "raw_text": ing.raw_text,
                "quantity": ing.quantity,
                "unit": ing.unit,
                "calories": ing.calories,
                "protein": ing.protein,
                "carbs": ing.carbs,
                "fat": ing.fat
            }
            for ing in recipe.ingredients
        ]
    }

@router.get("/{id}/export")
def export_recipe(
    id: str,
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export recipe with full nutrition & personalized analysis (Phần 2)"""
    recipe = db.query(Recipe).filter(Recipe.id == id).first()
    if not recipe:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")
        
    history = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.recipe_id == id, UserRecipeHistory.user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .first()
    )
    
    nut_profile = db.query(NutritionProfile).filter(NutritionProfile.user_id == current_user.id).first()
    user_targets = {
        "daily_calories": nut_profile.daily_calories if nut_profile else 2000.0,
        "daily_protein": nut_profile.protein_g if nut_profile else 120.0
    }
    
    export_payload = {
        "recipe_id": recipe.id,
        "name": recipe.name,
        "source_url": recipe.source_url,
        "servings": recipe.servings,
        "instructions": recipe.instructions or [],
        "ingredients": [
            {
                "name": ing.normalized_name,
                "quantity": ing.quantity,
                "unit": ing.unit,
                "calories": ing.calories,
                "protein": ing.protein,
                "carbs": ing.carbs,
                "fat": ing.fat
            }
            for ing in recipe.ingredients
        ],
        "nutrition": {
            "calories": round(recipe.total_calories / max(1, recipe.servings), 1),
            "protein": round(recipe.total_protein / max(1, recipe.servings), 1),
            "carbs": round(recipe.total_carbs / max(1, recipe.servings), 1),
            "fat": round(recipe.total_fat / max(1, recipe.servings), 1)
        },
        "personalized_analysis": {
            "score": history.compatibility_score if history else 0.0,
            "level": history.compatibility_tier if history else "Chưa xếp hạng",
            "recommendation": history.ai_explanation if history else "",
            "user_targets": user_targets
        }
    }
    
    import urllib.parse
    import re
    # Create safe ascii filename and utf-8 encoded filename for RFC 5987
    safe_ascii_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', recipe.name)[:40] or "recipe"
    quoted_name = urllib.parse.quote(recipe.name)

    
    if format.lower() == "csv":
        csv_bytes = ExportService.to_csv(export_payload)
        return Response(
            content=csv_bytes,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_ascii_name}_nutrition.csv"; filename*=UTF-8\'\'{quoted_name}_nutrition.csv'
            }
        )
    else:
        json_content = ExportService.to_json(export_payload)
        return Response(
            content=json_content,
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{safe_ascii_name}_nutrition.json"; filename*=UTF-8\'\'{quoted_name}_nutrition.json'
            }
        )

