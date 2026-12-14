from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from app.core.database import get_db
from app.core.macros_auth import get_current_user, get_user_context, MacrosUser
from app.services.macros_calculator.profile import UserContext
from app.schemas.allergy import AllergyCheck
from app.services import allergy_detector, allergy_scoring
from app.schemas.substitution import SubstitutionResult
from app.services import substitution_agent, goal_swaps
from app.services.data_hygiene import delete_orphan_recipes
from app.services.recipe_groups import delete_orphan_notes, recipe_key
from app.models.meal_log import UserMealLog
from app.schemas.data_management import BulkDeleteRequest, BulkDeleteResult
from app.api.me import _limit as _rate_limit
from app.services.safety_validator import check_candidate
import logging
import re
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory
from app.schemas.recipe import (
    RecipeAnalyzeRequest, RecipeAnalyzeResponse, RecipeNutritionBreakdown,
    IngredientItem, RecipeHistoryItem
)
from app.schemas.nutrition import NutritionSummary, CompatibilityMetric, PersonalizedAnalysis
from app.services.nutrition_calculator import NutritionCalculator
from app.services.nutrition_provider import nutrition_provider, UnitConversionService
from app.services.gemini_nutrition_service import gemini_nutrition_service
from app.services.recipe_extractor import RecipeExtractor
from app.services.ai_service import ai_service
from app.services.export_service import ExportService
from app.services.macros_calculator.client import macros_calculator_client
from datetime import date

router = APIRouter(prefix="/recipes", tags=["Recipes & Nutrition Analysis"])
logger = logging.getLogger(__name__)


def _owned_recipe(db: Session, recipe_id: str, user: MacrosUser) -> Recipe:
    """The recipe, if THIS user has analysed it; otherwise a 404.

    A recipe has no owner column: ownership is a history row linking the user to
    it. Anyone holding a recipe id used to be able to read, export or log it.
    Missing and not-yours give the same answer on purpose, so the response does
    not confirm which ids exist.
    """
    recipe = (
        db.query(Recipe)
        .join(UserRecipeHistory, UserRecipeHistory.recipe_id == Recipe.id)
        .filter(Recipe.id == recipe_id, UserRecipeHistory.macros_user_id == user.id)
        .first()
    )
    if recipe is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")
    return recipe

def _reanalysed_entry(db: Session, history_id: Optional[str], user: MacrosUser,
                      name: str, source_url: Optional[str]) -> Optional[UserRecipeHistory]:
    """The caller's history entry that this analysis re-runs, or None.

    Only an entry of the caller, for a recipe with the same name and source URL,
    qualifies; anything else (unknown id, someone else's, another recipe) quietly
    falls back to adding a new entry, so a stale or forged id cannot overwrite
    unrelated history.
    """
    if not history_id:
        return None
    entry = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.id == history_id, UserRecipeHistory.macros_user_id == user.id)
        .first()
    )
    if entry is None or entry.recipe is None:
        return None
    if entry.recipe.name != name or (entry.recipe.source_url or None) != (source_url or None):
        return None
    # A recipe shared by several history rows (imported data) is not rewritten in place.
    if db.query(UserRecipeHistory).filter(UserRecipeHistory.recipe_id == entry.recipe_id).count() > 1:
        return None
    return entry


@router.post("/analyze", response_model=RecipeAnalyzeResponse)
async def analyze_recipe(
    req: RecipeAnalyzeRequest,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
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

    if not ingredients_list and not req.raw_ingredients_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không tìm thấy danh sách nguyên liệu để phân tích dinh dưỡng."
        )

    # 2. Calculate Nutrition using Gemini AI / Smart Nutrition Service
    detailed_ingredients: List[IngredientItem] = []
    total_cal, total_prot, total_carb, total_fat, total_fiber = 0.0, 0.0, 0.0, 0.0, 0.0

    raw_lines = req.raw_ingredients_text or [ing.raw_text or f"{ing.quantity} {ing.unit} {ing.name}" for ing in ingredients_list]

    # Deterministic first: every line is looked up in the food tables (internal DB ->
    # Macros-Calculator -> USDA). Only the lines no table could price go to the
    # estimator (LLM, or the Vietnamese keyword fallback without a key), so the
    # numbers stay reproducible wherever the data exists.
    looked_up = []
    for item in ingredients_list:
        nut = await nutrition_provider.get_ingredient_nutrition(
            name=item.name, quantity=item.quantity, unit=item.unit
        )
        looked_up.append((item, nut))

    unresolved = [
        idx for idx, (item, nut) in enumerate(looked_up)
        if nut["calories"] <= 0 and (item.unit or "").lower() != "pinch"
        and not UnitConversionService.is_vague(item.raw_text or "")
    ]
    estimates: Dict[int, Dict[str, Any]] = {}
    if unresolved:
        unresolved_lines = [
            looked_up[i][0].raw_text or f"{looked_up[i][0].quantity} {looked_up[i][0].unit} {looked_up[i][0].name}"
            for i in unresolved
        ]
        ai_result = await gemini_nutrition_service.analyze_recipe_ingredients(
            recipe_name=recipe_name,
            raw_ingredients=unresolved_lines,
            servings=servings
        )
        returned = (ai_result or {}).get("ingredients") or []
        by_text = {" ".join(str(r.get("raw_text") or "").lower().split()): r for r in returned}
        for pos, idx in enumerate(unresolved):
            key = " ".join(unresolved_lines[pos].lower().split())
            estimate = by_text.get(key)
            if estimate is None and len(returned) == len(unresolved):
                estimate = returned[pos]          # same order, reworded raw_text
            if estimate is not None and float(estimate.get("calories") or 0) > 0:
                estimates[idx] = estimate

    for idx, (item, nut) in enumerate(looked_up):
        values = estimates.get(idx, nut)
        ing_item = IngredientItem(
            raw_text=item.raw_text or f"{item.quantity} {item.unit} {item.name}",
            name=item.name,
            quantity=item.quantity,
            unit=item.unit,
            calories=round(float(values.get("calories") or 0.0), 1),
            protein=round(float(values.get("protein") or 0.0), 1),
            carbs=round(float(values.get("carbs") or 0.0), 1),
            fat=round(float(values.get("fat") or 0.0), 1)
        )
        detailed_ingredients.append(ing_item)
        total_cal += float(values.get("calories") or 0.0)
        total_prot += float(values.get("protein") or 0.0)
        total_carb += float(values.get("carbs") or 0.0)
        total_fat += float(values.get("fat") or 0.0)
        total_fiber += float(values.get("fiber") or 0.0)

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
    # The profile and daily targets come from Macros-Calculator (see ctx).
    user_goal = ctx.goal
    daily_cal_target = ctx.daily_calories
    daily_prot_target = ctx.protein_g
    daily_carb_target = ctx.carbs_g
    daily_fat_target = ctx.fat_g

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

    # 5b. Allergy & Health Guard. The ingredient lines are checked against the
    # allergies / conditions / restrictions held in Macros-Calculator, and the
    # score is lowered accordingly. A failure here must never read as "safe".
    try:
        # Check what the page said as well as what the nutrition step returned: that step
        # (an LLM, or the keyword fallback) can merge, reword or drop lines, and a dropped
        # line is exactly one nobody would otherwise have looked at for allergens.
        allergy_lines = []
        seen_lines = set()
        for line in [*raw_lines, *[i.raw_text or i.name for i in detailed_ingredients]]:
            key = " ".join(str(line).lower().split())
            if key and key not in seen_lines:
                seen_lines.add(key)
                allergy_lines.append(str(line))
        allergy_check = await allergy_detector.check_recipe(allergy_lines, ctx)
    except Exception:
        logger.exception("Allergy check crashed")
        allergy_check = AllergyCheck(status="PARTIAL", partial_reason="INTERNAL_ERROR")
    compatibility = allergy_scoring.apply_penalty(compatibility, allergy_check)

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

    # The safety warning is put in front by code, not left for the LLM to remember.
    warning = allergy_scoring.build_warning_prefix(allergy_check)
    explanation_text = (
        warning + "\n\n" + ai_result["explanation"] if warning else ai_result["explanation"]
    )

    # 7. Save to Database (Recipe & User Recipe History)
    # A re-analysis of an entry (other serving size, reopened from history) updates
    # that entry: one click on [+] used to add a whole new analysis to the history.
    existing_history = _reanalysed_entry(db, req.update_history_id, current_user, recipe_name, req.source_url)
    recipe_values = dict(
        name=recipe_name,
        source_url=req.source_url,
        servings=servings_count,
        instructions=instructions,
        total_calories=round(total_cal, 1),
        total_protein=round(total_prot, 1),
        total_carbs=round(total_carb, 1),
        total_fat=round(total_fat, 1)
    )
    if existing_history is not None:
        recipe_record = existing_history.recipe
        for field, value in recipe_values.items():
            setattr(recipe_record, field, value)
        recipe_record.ingredients.clear()
        db.flush()
    else:
        recipe_record = Recipe(**recipe_values)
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
        "allergy_check": allergy_check.model_dump(mode="json"),
        "score_before_penalty": compatibility.score_before_penalty,
        "penalties": compatibility.penalties,
        "user_targets": {
            "daily_calories": daily_cal_target,
            "daily_protein": daily_prot_target
        }
    }

    history_values = dict(
        servings_analyzed=selected_serving,
        compatibility_score=compatibility.score,
        compatibility_tier=compatibility.tier,
        personalized_metrics=personalized_dict,
        ai_explanation=explanation_text
    )
    if existing_history is not None:
        history_record = existing_history
        for field, value in history_values.items():
            setattr(history_record, field, value)
        history_record.analyzed_at = datetime.now(timezone.utc)
    else:
        history_record = UserRecipeHistory(
            macros_user_id=current_user.id, recipe_id=recipe_record.id, **history_values
        )
        db.add(history_record)
    db.commit()

    return RecipeAnalyzeResponse(
        recipe_id=recipe_record.id,
        history_id=history_record.id,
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
            ai_explanation=explanation_text,
            ai_recommendations=ai_result["recommendations"],
            allergy_check=allergy_check
        ),
        analyzed_at=datetime.now(timezone.utc)
    )

@router.get("/me", response_model=List[RecipeHistoryItem])
@router.get("/history", response_model=List[RecipeHistoryItem])
def get_user_recipe_history(
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    """Retrieve history of recipes analyzed by the authenticated user"""
    history_entries = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.macros_user_id == current_user.id)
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
                # The database keeps naive UTC. Sent without a zone, clients read it
                # as local time (7 hours off in Vietnam).
                analyzed_at=(h.analyzed_at.replace(tzinfo=timezone.utc)
                             if h.analyzed_at and h.analyzed_at.tzinfo is None else h.analyzed_at)
            )
        )
    return result

@router.post("/history/bulk-delete", response_model=BulkDeleteResult)
def bulk_delete_history(
    body: BulkDeleteRequest,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete several of the caller's history items at once.

    Ids that are not the caller's, or do not exist, are skipped without saying
    which: the answer is the number actually deleted.
    """
    _rate_limit(current_user, "bulk_delete")
    ids = list(dict.fromkeys(body.ids))
    rows = db.query(UserRecipeHistory).filter(
        UserRecipeHistory.macros_user_id == current_user.id, UserRecipeHistory.id.in_(ids)
    ).all()
    recipe_ids = {r.recipe_id for r in rows}
    for row in rows:
        db.delete(row)
    db.flush()
    removed = delete_orphan_recipes(db, recipe_ids)
    delete_orphan_notes(db, current_user.id)
    db.commit()
    return BulkDeleteResult(deleted=len(rows), recipes_removed=removed)


@router.delete("/history/{history_id}", status_code=status.HTTP_200_OK)
def delete_user_recipe_history_item(
    history_id: str,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a specific recipe history item for the authenticated user"""
    item = db.query(UserRecipeHistory).filter(
        UserRecipeHistory.id == history_id,
        UserRecipeHistory.macros_user_id == current_user.id
    ).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục lịch sử cần xóa.")
    
    recipe_id = item.recipe_id
    db.delete(item)
    db.flush()
    # The recipe goes too if this was the last history row pointing at it.
    removed = delete_orphan_recipes(db, [recipe_id])
    delete_orphan_notes(db, current_user.id)
    db.commit()
    return {"message": "Đã xóa mục lịch sử thành công.", "id": history_id, "recipes_removed": removed}

@router.delete("/history", status_code=status.HTTP_200_OK)
def clear_all_user_recipe_history(
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clear all recipe analysis history for the authenticated user"""
    mine = db.query(UserRecipeHistory).filter(UserRecipeHistory.macros_user_id == current_user.id)
    recipe_ids = [r[0] for r in mine.with_entities(UserRecipeHistory.recipe_id).distinct().all()]
    deleted = mine.delete(synchronize_session=False)
    removed = delete_orphan_recipes(db, recipe_ids)
    delete_orphan_notes(db, current_user.id)
    db.commit()
    return {"message": "Đã xóa toàn bộ lịch sử thành công.", "history_removed": deleted, "recipes_removed": removed}

@router.get("/{id}")
def get_recipe_details(
    id: str,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    recipe = _owned_recipe(db, id, current_user)
    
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
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db)
):
    """Export recipe with full nutrition & personalized analysis (Phần 2)"""
    recipe = _owned_recipe(db, id, current_user)
        
    history = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.recipe_id == id, UserRecipeHistory.macros_user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .first()
    )
    
    user_targets = {
        "daily_calories": ctx.daily_calories,
        "daily_protein": ctx.protein_g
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


class LogMealRequest(BaseModel):
    servings: float = Field(1.0, ge=0.1, le=20.0)
    meal_type: Optional[str] = "lunch"  # breakfast, lunch, dinner, snack
    date_str: Optional[str] = None      # Defaults to today's date
    # Sent after the person has seen the warnings (409 CONFIRM_NEEDED) and still wants it logged.
    force: bool = False


# One logged portion above this is almost always a whole pot logged as one serving,
# or a recipe whose nutrition was read wrongly; ask before sending it to Macros.
IMPLAUSIBLE_MEAL_KCAL = 3000
_LOGGED_NAME = re.compile(r"^\[[^\]]*\]\s*(.*?)\s*\([\d.,]+ phần\)$")


def _base_meal_name(name: str) -> str:
    """'[Bữa tối] Phở bò (1.0 phần)' -> 'phở bò': the recipe name as log-meal wrote it."""
    text = " ".join((name or "").split())
    m = _LOGGED_NAME.match(text)
    return (m.group(1) if m else text).casefold()


async def _log_meal_warnings(db: Session, recipe: Recipe, user: MacrosUser, meal_day: date, calories: float,
                             base_servings: int, servings: float) -> List[Dict[str, Any]]:
    """What the person should confirm before this meal goes to Macros. Empty = log it."""
    warnings: List[Dict[str, Any]] = []
    if calories > IMPLAUSIBLE_MEAL_KCAL:
        warnings.append({
            "code": "IMPLAUSIBLE",
            "message": (f"{servings:g} phần = {calories:,.0f} kcal, rất cao cho một bữa. Công thức này tính cho "
                        f"{base_servings} phần; nếu bạn chỉ ăn một phần, hãy kiểm tra lại số phần.").replace(",", "."),
        })

    # Already logged that day: through this service (known for sure), or straight in Macros
    # with the same "[Bữa …] name (N phần)" name (meals logged before the "đã ăn" list existed).
    key = recipe_key(recipe.source_url, recipe.name)
    same_day = db.query(UserMealLog).filter(
        UserMealLog.macros_user_id == user.id, UserMealLog.recipe_key == key, UserMealLog.meal_date == meal_day
    ).count()
    if not same_day:
        try:
            meals = await macros_calculator_client.get_meals(meal_day.isoformat(), token=user.token)
        except Exception:
            meals = []
        wanted = " ".join(recipe.name.split()).casefold()
        same_day = sum(1 for m in meals or []
                       if isinstance(m, dict) and str(m.get("date", ""))[:10] == meal_day.isoformat()
                       and _base_meal_name(str(m.get("name", ""))) == wanted)
    if same_day:
        warnings.append({
            "code": "DUPLICATE",
            "message": f"Món này đã được ghi {same_day} lần vào ngày {meal_day.strftime('%d/%m/%Y')}. Ghi thêm một lần nữa?",
        })
    return warnings


@router.post("/{id}/log-meal", status_code=status.HTTP_200_OK)
async def log_recipe_to_macros(
    id: str,
    req: LogMealRequest,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Log an analyzed recipe directly into Macros Calculator (Phase 2 - 1-Click Integration)
    """
    recipe = _owned_recipe(db, id, current_user)

    # Calculate proportional nutrition for requested servings
    base_servings = max(1, recipe.servings)
    multiplier = req.servings / base_servings
    cal = round(recipe.total_calories * multiplier, 1)
    prot = round(recipe.total_protein * multiplier, 1)
    carb = round(recipe.total_carbs * multiplier, 1)
    fat = round(recipe.total_fat * multiplier, 1)

    meal_type_vn = {
        "breakfast": "Bữa sáng",
        "lunch": "Bữa trưa",
        "dinner": "Bữa tối",
        "snack": "Bữa phụ"
    }.get((req.meal_type or "lunch").lower(), "Bữa ăn")

    meal_name = f"[{meal_type_vn}] {recipe.name} ({req.servings} phần)"
    try:
        meal_day = date.fromisoformat(req.date_str) if req.date_str else date.today()
    except ValueError:
        raise HTTPException(status_code=422, detail="Ngày không hợp lệ (cần dạng YYYY-MM-DD).")
    target_date = meal_day.isoformat()

    if not req.force:
        warnings = await _log_meal_warnings(db, recipe, current_user, meal_day, cal, base_servings, req.servings)
        if warnings:
            # Nothing has been sent. The client shows the messages and sends again with force=true.
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail={
                "code": "CONFIRM_NEEDED",
                "message": " ".join(w["message"] for w in warnings),
                "warnings": warnings,
            })

    # The caller's own Macros token: the meal is logged to their account, and
    # no password is needed or stored.
    token = current_user.token
    meal_payload = {
        "date": target_date,
        "name": meal_name,
        "calories": int(cal),
        "protein": int(prot),
        "carbs": int(carb),
        "fat": int(fat)
    }

    created = await macros_calculator_client.create_meal(meal_payload, token=token)
    if not created:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Macros Calculator từ chối ghi nhận bữa ăn. Vui lòng kiểm tra lại trạng thái máy chủ nguồn."
        )

    # Remember that this was eaten, apart from the analysis history: scanning a
    # page is not eating it. The analysis it came from is the caller's latest one
    # of this recipe (every analysis creates its own Recipe row).
    history = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.recipe_id == recipe.id, UserRecipeHistory.macros_user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .first()
    )
    macros_meal_id = created.get("id") if isinstance(created, dict) else None
    log = UserMealLog(
        macros_user_id=current_user.id,
        history_id=history.id if history else None,
        recipe_id=recipe.id,
        recipe_key=recipe_key(recipe.source_url, recipe.name),
        recipe_name=recipe.name[:255],
        source_url=recipe.source_url,
        meal_date=meal_day,
        meal_type=(req.meal_type or "lunch").lower()[:20],
        servings=req.servings,
        calories=meal_payload["calories"], protein=meal_payload["protein"],
        carbs=meal_payload["carbs"], fat=meal_payload["fat"],
        macros_meal_id=macros_meal_id if isinstance(macros_meal_id, int) else None,
    )
    try:
        db.add(log)
        db.commit()
    except Exception:
        # The meal IS in Macros; failing to remember it here must not report the
        # whole thing as failed (the person would log it twice).
        db.rollback()
        logger.exception("Could not record the eaten meal for user %s", current_user.id)
        log = None

    return {
        "success": True,
        "message": f"Đã ghi nhận thành công {cal} kcal vào {meal_type_vn} trên Macros Calculator!",
        "meal_log_id": log.id if log else None,
        "logged_meal": created,
        "recipe_name": recipe.name,
        "servings": req.servings
    }


@router.get("/{id}/substitutions")
async def get_recipe_substitutions(
    id: str,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db)
):
    """
    Get healthy, low-calorie, high-protein ingredient substitutions for this recipe (Phase 3)
    """
    recipe = _owned_recipe(db, id, current_user)

    user_goal = ctx.goal

    raw_ingredients = [ing.raw_text or f"{ing.quantity} {ing.unit} {ing.normalized_name}" for ing in recipe.ingredients]
    substitutions = await ai_service.generate_smart_substitutions(
        recipe_name=recipe.name,
        ingredients=raw_ingredients,
        user_goal=user_goal
    )

    # These rules know nothing about the user's allergies: drop any suggestion
    # that conflicts with the profile (e.g. soy milk for someone allergic to soy).
    substitutions = [s for s in substitutions if not check_candidate(s["substitute_name"], ctx)]

    return {
        "recipe_id": recipe.id,
        "recipe_name": recipe.name,
        "user_goal": user_goal,
        "substitutions": substitutions
    }


@router.post("/{id}/substitution-agent", response_model=SubstitutionResult)
async def run_substitution_agent(
    id: str,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db)
):
    """
    Propose replacements for the ingredients of an analysed recipe that conflict
    with the caller's profile (allergies, conditions, restrictions, dislikes).
    Every proposal has been validated against that profile; see
    services/substitution_agent.py.
    """
    recipe = db.query(Recipe).filter(Recipe.id == id).first()
    history = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.recipe_id == id, UserRecipeHistory.macros_user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .first()
    )
    # Same answer for "no such recipe" and "not yours": recipe ids are not secrets worth confirming.
    if not recipe or not history:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")

    try:
        substitution_agent.consume_run(db, current_user.id)
    except substitution_agent.RateLimitExceeded as e:
        db.rollback()
        detail = ("Hệ thống đã đạt giới hạn gợi ý thay thế trong ngày. Vui lòng thử lại vào ngày mai."
                  if e.scope == "global" else
                  "Bạn đã dùng hết lượt gợi ý thay thế hôm nay. Vui lòng thử lại vào ngày mai.")
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=detail)
    db.commit()  # the run is counted even if it later fails

    rows = sorted(
        ({"raw_text": i.raw_text, "name": i.normalized_name, "quantity": i.quantity, "unit": i.unit,
          "calories": i.calories, "protein": i.protein, "carbs": i.carbs, "fat": i.fat}
         for i in recipe.ingredients),
        key=lambda r: r["raw_text"],
    )
    saved = ((history.personalized_metrics or {}).get("allergy_check") or {}).get("conflicts", [])
    result = await substitution_agent.run_agent(
        db, recipe_servings=recipe.servings, servings_analyzed=history.servings_analyzed or 1.0,
        rows=rows, profile=ctx, token=current_user.token, saved_findings=saved,
    )
    db.commit()  # cache entries
    return result



@router.get("/{id}/goal-swaps")
def get_goal_swaps(
    id: str,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db)
):
    """
    Quantified swaps toward the caller's goal: for each ingredient, the safe
    replacement that raises the compatibility score (or moves calories/protein
    the right way) the most, with the new score and per-serving deltas.
    Deterministic; see services/goal_swaps.py.
    """
    recipe = db.query(Recipe).filter(Recipe.id == id).first()
    history = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.recipe_id == id, UserRecipeHistory.macros_user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.desc())
        .first()
    )
    if not recipe or not history:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")

    rows = sorted(
        ({"raw_text": i.raw_text, "name": i.normalized_name, "quantity": i.quantity, "unit": i.unit,
          "calories": i.calories, "protein": i.protein, "carbs": i.carbs, "fat": i.fat}
         for i in recipe.ingredients),
        key=lambda r: r["raw_text"] or "",
    )
    saved = ((history.personalized_metrics or {}).get("allergy_check") or {}).get("conflicts", [])
    result = goal_swaps.suggest(
        recipe_servings=recipe.servings, servings_analyzed=history.servings_analyzed or 1.0,
        rows=rows, profile=ctx, saved_findings=saved,
    )
    result.update({"recipe_id": recipe.id, "recipe_name": recipe.name, "history_id": history.id,
                   "analysis_score": history.compatibility_score})
    return result
