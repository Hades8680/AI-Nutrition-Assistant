"""Weekly meal plan ("Kế hoạch bữa ăn theo tuần").

The person puts recipes they have analysed into a Monday-to-Sunday grid, or lets
the server fill the empty slots from their own recipes so each day lands near
their calorie target. A plan is only intent: logging a planned meal goes through
the usual POST /recipes/{id}/log-meal, and "đã ăn" on a plan entry is read from
those logs (same recipe, same day).

Everything is scoped to the caller's Macros user id.
"""
from datetime import date, datetime, timedelta, timezone
from datetime import date as DateType  # a field named "date" shadows the type inside the models
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.me import _allergy, _fold, _limit
from app.core.database import get_db
from app.core.macros_auth import MacrosUser, get_current_user, get_user_context
from app.models.meal_log import UserMealLog
from app.models.meal_plan import UserMealPlanEntry
from app.models.recipe import Recipe, UserRecipeHistory
from app.services.goal_swaps import GOAL_VI, goal_kind
from app.services.macros_calculator.profile import UserContext
from app.services.recipe_groups import group_history, user_rows

router = APIRouter(prefix="/me/meal-plan", tags=["Meal plan"])

MealType = Literal["breakfast", "lunch", "dinner", "snack"]
MEAL_ORDER = ("breakfast", "lunch", "dinner", "snack")
MEAL_VI = {"breakfast": "Bữa sáng", "lunch": "Bữa trưa", "dinner": "Bữa tối", "snack": "Bữa phụ"}
WEEKDAY_VI = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")
# Share of the daily calorie target each meal is aimed at when filling the plan.
MEAL_SHARE = {"breakfast": 0.25, "lunch": 0.35, "dinner": 0.30, "snack": 0.10}
MAX_PER_DAY = 12
MAX_DAYS_AWAY = 366
SERVING_STEPS = (0.5, 1.0, 1.5, 2.0)
# A day within ±10 % of the target counts as on target.
ON_TARGET = 0.10
SCAN_CAP = 2000


# ----------------------------------------------------------------------- schemas

class EntryCreate(BaseModel):
    date: DateType
    meal_type: MealType
    # Either the recipe group key (Data Center) or a history id (popup, right after analysing).
    recipe_key: Optional[str] = Field(None, max_length=1100)
    history_id: Optional[str] = Field(None, max_length=36)
    servings: float = Field(1.0, ge=0.25, le=10)


class EntryUpdate(BaseModel):
    date: Optional[DateType] = None
    meal_type: Optional[MealType] = None
    servings: Optional[float] = Field(None, ge=0.25, le=10)


class GenerateRequest(BaseModel):
    start: Optional[date] = None
    meal_types: List[MealType] = Field(default_factory=lambda: ["breakfast", "lunch", "dinner"], min_length=1)
    # Replace what is already planned for the week (not past days) instead of only filling gaps.
    overwrite: bool = False
    # The person's own date (the server runs on UTC; Vietnam is 7 hours ahead).
    today: Optional[date] = None


# ----------------------------------------------------------------------- helpers

def week_start(d: Optional[date]) -> date:
    d = d or datetime.now(timezone.utc).date()
    return d - timedelta(days=d.weekday())


def local_today(claimed: Optional[date]) -> date:
    """The caller's date. Trusted only within a day of UTC, which covers every time zone."""
    utc = datetime.now(timezone.utc).date()
    if claimed is not None and abs((claimed - utc).days) <= 1:
        return claimed
    return utc


def _check_date(d: date) -> None:
    today = datetime.now(timezone.utc).date()
    if abs((d - today).days) > MAX_DAYS_AWAY:
        raise HTTPException(status_code=422, detail="Chỉ lập kế hoạch trong vòng một năm quanh hôm nay.")


def _recipes(db: Session, user_id: int) -> Dict[str, Dict[str, Any]]:
    """The caller's recipes (analyses grouped by page), each with one-serving nutrition."""
    groups = group_history(user_rows(db, user_id, cap=SCAN_CAP))
    recipe_ids = {g["latest"].recipe_id for g in groups.values()}
    recipes = {r.id: r for r in db.query(Recipe).filter(Recipe.id.in_(recipe_ids))} if recipe_ids else {}
    out: Dict[str, Dict[str, Any]] = {}
    for key, g in groups.items():
        h = g["latest"]
        r = recipes.get(h.recipe_id)
        if r is None:
            continue
        per = max(1, r.servings or 1)
        out[key] = {
            "key": key, "recipe_id": r.id, "history_id": h.id, "name": g["name"] or r.name,
            "source_url": g["source_url"], "score": h.compatibility_score, "tier": h.compatibility_tier,
            "allergy_severity": _allergy(h.personalized_metrics)["allergy_severity"],
            "calories": round((r.total_calories or 0) / per, 1), "protein": round((r.total_protein or 0) / per, 1),
            "carbs": round((r.total_carbs or 0) / per, 1), "fat": round((r.total_fat or 0) / per, 1),
        }
    return out


def _new_entry(user_id: int, d: date, meal_type: str, rec: Dict[str, Any], servings: float) -> UserMealPlanEntry:
    return UserMealPlanEntry(
        macros_user_id=user_id, plan_date=d, meal_type=meal_type, recipe_key=rec["key"],
        recipe_id=rec["recipe_id"], history_id=rec["history_id"], recipe_name=rec["name"][:255],
        source_url=(rec["source_url"] or None) and rec["source_url"][:1024], servings=servings,
        calories=rec["calories"], protein=rec["protein"], carbs=rec["carbs"], fat=rec["fat"], score=rec["score"],
    )


def _entry_json(e: UserMealPlanEntry, recipes: Dict[str, Dict[str, Any]], eaten: set) -> Dict[str, Any]:
    rec = recipes.get(e.recipe_key)
    s = e.servings or 1.0
    return {
        "id": e.id, "date": e.plan_date.isoformat(), "meal_type": e.meal_type, "meal_vi": MEAL_VI.get(e.meal_type, e.meal_type),
        "recipe_key": e.recipe_key, "recipe_name": e.recipe_name, "source_url": e.source_url,
        # The latest analysis, if the person still has the recipe: that is what "Ghi vào bữa ăn" logs.
        "recipe_id": rec["recipe_id"] if rec else None, "history_id": rec["history_id"] if rec else None,
        "available": rec is not None,
        "servings": s,
        "per_serving": {"calories": e.calories, "protein": e.protein, "carbs": e.carbs, "fat": e.fat},
        "calories": round(e.calories * s, 1), "protein": round(e.protein * s, 1),
        "carbs": round(e.carbs * s, 1), "fat": round(e.fat * s, 1),
        "score": rec["score"] if rec else e.score,
        "allergy_severity": rec["allergy_severity"] if rec else "NONE",
        "eaten": (e.recipe_key, e.plan_date) in eaten,
    }


def _week(db: Session, user: MacrosUser, ctx: UserContext, start: date, today: Optional[date] = None) -> Dict[str, Any]:
    end = start + timedelta(days=6)
    rows = (
        db.query(UserMealPlanEntry)
        .filter(UserMealPlanEntry.macros_user_id == user.id,
                UserMealPlanEntry.plan_date >= start, UserMealPlanEntry.plan_date <= end)
        .all()
    )
    rows.sort(key=lambda e: (e.plan_date, MEAL_ORDER.index(e.meal_type) if e.meal_type in MEAL_ORDER else 9,
                             e.created_at or datetime.min))
    recipes = _recipes(db, user.id)
    # What was actually logged ("Ghi vào bữa ăn"), planned or not.
    logs = (
        db.query(UserMealLog)
        .filter(UserMealLog.macros_user_id == user.id, UserMealLog.meal_date >= start, UserMealLog.meal_date <= end)
        .order_by(UserMealLog.meal_date, UserMealLog.logged_at)
        .all()
    )
    eaten = {(lg.recipe_key, lg.meal_date) for lg in logs}
    target = float(ctx.daily_calories or 2000.0)
    today = today or datetime.now(timezone.utc).date()

    days = []
    all_entries = []
    for i in range(7):
        d = start + timedelta(days=i)
        entries = [_entry_json(e, recipes, eaten) for e in rows if e.plan_date == d]
        all_entries.extend(entries)
        totals = {k: round(sum(x[k] for x in entries), 1) for k in ("calories", "protein", "carbs", "fat")}
        pct = round(totals["calories"] / target * 100.0, 1) if target else 0.0
        if not entries:
            state = "empty"
        elif abs(totals["calories"] - target) <= target * ON_TARGET:
            state = "on"
        else:
            state = "under" if totals["calories"] < target else "over"
        day_logs = [lg for lg in logs if lg.meal_date == d]
        planned_keys = {e["recipe_key"] for e in entries}
        # Logged meals that were not in the plan: shown on the day so the plan matches what was eaten.
        extra = [{
            "id": lg.id, "meal_type": lg.meal_type, "meal_vi": MEAL_VI.get(lg.meal_type, lg.meal_type),
            "recipe_name": lg.recipe_name, "source_url": lg.source_url, "servings": lg.servings,
            "calories": lg.calories, "protein": lg.protein, "carbs": lg.carbs, "fat": lg.fat,
        } for lg in day_logs if lg.recipe_key not in planned_keys]
        eaten_totals = {k: round(sum(getattr(lg, k) or 0 for lg in day_logs), 1)
                        for k in ("calories", "protein", "carbs", "fat")}
        days.append({"date": d.isoformat(), "weekday_vi": WEEKDAY_VI[i], "is_today": d == today, "is_past": d < today,
                     "entries": entries, "totals": totals, "calorie_pct": pct, "status": state,
                     "eaten_unplanned": extra, "eaten_totals": eaten_totals, "eaten_count": len(day_logs)})

    planned = [d for d in days if d["entries"]]
    scores = [e["score"] for e in all_entries if e["score"] is not None]
    kind = goal_kind(ctx.goal)
    return {
        "week_start": start.isoformat(), "week_end": end.isoformat(),
        "targets": {"daily_calories": target, "protein_g": ctx.protein_g, "carbs_g": ctx.carbs_g, "fat_g": ctx.fat_g,
                    "goal": ctx.goal, "goal_kind": kind, "goal_vi": GOAL_VI[kind]},
        "days": days,
        "summary": {
            "entries": len(all_entries), "planned_days": len(planned),
            "days_on_target": sum(1 for d in days if d["status"] == "on"),
            "eaten": sum(1 for e in all_entries if e["eaten"]),
            "logged": len(logs),
            "eaten_unplanned": sum(len(d["eaten_unplanned"]) for d in days),
            "avg_calories": round(sum(d["totals"]["calories"] for d in planned) / len(planned), 1) if planned else 0.0,
            "avg_protein": round(sum(d["totals"]["protein"] for d in planned) / len(planned), 1) if planned else 0.0,
            "avg_score": round(sum(scores) / len(scores), 1) if scores else None,
            "total_calories": round(sum(d["totals"]["calories"] for d in days), 1),
        },
        "recipe_count": len(recipes),
    }


def _own_entry(db: Session, user: MacrosUser, entry_id: str) -> UserMealPlanEntry:
    e = db.query(UserMealPlanEntry).filter(
        UserMealPlanEntry.id == entry_id, UserMealPlanEntry.macros_user_id == user.id).first()
    if e is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy món trong kế hoạch.")
    return e


def _day_count(db: Session, user: MacrosUser, d: date) -> int:
    return db.query(UserMealPlanEntry).filter(
        UserMealPlanEntry.macros_user_id == user.id, UserMealPlanEntry.plan_date == d).count()


# ------------------------------------------------------------------------ routes

@router.get("")
def get_week(
    start: Optional[date] = Query(None, description="Any day of the week; the plan starts on its Monday"),
    today: Optional[date] = Query(None, description="The caller's own date (the server runs on UTC)"),
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    t = local_today(today)
    return _week(db, current_user, ctx, week_start(start or t), t)


@router.get("/recipes")
def plannable_recipes(
    q: Optional[str] = Query(None, max_length=100),
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The caller's recipes with one-serving nutrition, best score first, for the "add a meal" picker."""
    items = list(_recipes(db, current_user.id).values())
    needle = _fold(q) if q and q.strip() else ""
    if needle:
        items = [i for i in items if needle in _fold(i["name"])]
    items.sort(key=lambda i: (-(i["score"] or 0), _fold(i["name"])))
    return {"items": items, "total": len(items)}


@router.post("/entries", status_code=status.HTTP_201_CREATED)
def add_entry(
    body: EntryCreate,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_date(body.date)
    recipes = _recipes(db, current_user.id)
    rec = None
    if body.recipe_key:
        rec = recipes.get(body.recipe_key)
    elif body.history_id:
        h = db.query(UserRecipeHistory).filter(
            UserRecipeHistory.id == body.history_id, UserRecipeHistory.macros_user_id == current_user.id).first()
        if h is not None:
            rec = next((r for r in recipes.values() if r["history_id"] == h.id or r["recipe_id"] == h.recipe_id), None)
    else:
        raise HTTPException(status_code=422, detail="Cần recipe_key hoặc history_id.")
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức món ăn.")
    if _day_count(db, current_user, body.date) >= MAX_PER_DAY:
        raise HTTPException(status_code=422, detail=f"Mỗi ngày tối đa {MAX_PER_DAY} món trong kế hoạch.")
    entry = _new_entry(current_user.id, body.date, body.meal_type, rec, round(body.servings, 2))
    db.add(entry)
    db.commit()
    return _entry_json(entry, recipes, set())


@router.patch("/entries/{entry_id}")
def update_entry(
    entry_id: str,
    body: EntryUpdate,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Move a planned meal to another day / meal, or change its servings."""
    e = _own_entry(db, current_user, entry_id)
    if body.date is not None and body.date != e.plan_date:
        _check_date(body.date)
        if _day_count(db, current_user, body.date) >= MAX_PER_DAY:
            raise HTTPException(status_code=422, detail=f"Mỗi ngày tối đa {MAX_PER_DAY} món trong kế hoạch.")
        e.plan_date = body.date
    if body.meal_type is not None:
        e.meal_type = body.meal_type
    if body.servings is not None:
        e.servings = round(body.servings, 2)
    db.commit()
    return _entry_json(e, _recipes(db, current_user.id), set())


@router.delete("/entries/{entry_id}")
def delete_entry(
    entry_id: str,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    e = _own_entry(db, current_user, entry_id)
    db.delete(e)
    db.commit()
    return {"deleted": 1}


@router.delete("")
def clear_week(
    start: date = Query(...),
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    s = week_start(start)
    deleted = db.query(UserMealPlanEntry).filter(
        UserMealPlanEntry.macros_user_id == current_user.id,
        UserMealPlanEntry.plan_date >= s, UserMealPlanEntry.plan_date <= s + timedelta(days=6),
    ).delete(synchronize_session=False)
    db.commit()
    return {"deleted": deleted}


def _best_servings(kcal_per_serving: float, target: float) -> float:
    if kcal_per_serving <= 0:
        return 1.0
    return min(SERVING_STEPS, key=lambda s: (abs(kcal_per_serving * s - target), s))


@router.post("/generate")
def generate_week(
    body: GenerateRequest,
    current_user: MacrosUser = Depends(get_current_user),
    ctx: UserContext = Depends(get_user_context),
    db: Session = Depends(get_db),
):
    """Fill the week's empty slots from the caller's own recipes.

    Deterministic: for each slot, every recipe gets a value from its score (60 %)
    and how close one of 0.5/1/1.5/2 servings comes to the slot's share of the
    daily target (40 %), minus a penalty for repeating it. Recipes with an
    allergy conflict are never used. Days already past are left alone.
    """
    _limit(current_user, "meal_plan_generate")
    today = local_today(body.today)
    start = week_start(body.start or today)
    _check_date(start)
    candidates = [r for r in _recipes(db, current_user.id).values()
                  if r["allergy_severity"] != "CRITICAL" and r["calories"] >= 50]
    if not candidates:
        raise HTTPException(status_code=422, detail=(
            "Chưa có công thức nào dùng được để lập kế hoạch. Hãy phân tích vài công thức "
            "(không có cảnh báo dị ứng) trước."))

    meal_types = [m for m in MEAL_ORDER if m in set(body.meal_types)]
    share_total = sum(MEAL_SHARE[m] for m in meal_types)
    target = float(ctx.daily_calories or 2000.0)

    end = start + timedelta(days=6)
    existing_q = db.query(UserMealPlanEntry).filter(
        UserMealPlanEntry.macros_user_id == current_user.id,
        UserMealPlanEntry.plan_date >= max(start, today), UserMealPlanEntry.plan_date <= end)
    if body.overwrite:
        existing_q.delete(synchronize_session=False)
        db.flush()
    existing = existing_q.all() if not body.overwrite else []
    taken = {(e.plan_date, e.meal_type) for e in existing}
    used_on: Dict[date, set] = {}
    uses: Dict[str, int] = {}
    for e in existing:
        used_on.setdefault(e.plan_date, set()).add(e.recipe_key)
        uses[e.recipe_key] = uses.get(e.recipe_key, 0) + 1

    added = 0
    for i in range(7):
        d = start + timedelta(days=i)
        if d < today:
            continue
        for m in meal_types:
            if (d, m) in taken:
                continue
            slot = target * MEAL_SHARE[m] / share_total
            best = None
            for r in candidates:
                if r["key"] in used_on.get(d, set()):
                    continue
                s = _best_servings(r["calories"], slot)
                fit = max(0.0, 1.0 - abs(r["calories"] * s - slot) / slot)
                value = 0.6 * ((r["score"] or 0) / 100.0) + 0.4 * fit
                if r["key"] in used_on.get(d - timedelta(days=1), set()):
                    value -= 0.3
                value -= 0.1 * uses.get(r["key"], 0)
                rank = (value, -abs(r["calories"] * s - slot), _fold(r["name"]))
                if best is None or rank > best[0]:
                    best = (rank, r, s)
            if best is None:
                continue
            _, r, s = best
            db.add(_new_entry(current_user.id, d, m, r, s))
            used_on.setdefault(d, set()).add(r["key"])
            uses[r["key"]] = uses.get(r["key"], 0) + 1
            added += 1
    db.commit()
    week = _week(db, current_user, ctx, start, today)
    week["added"] = added
    return week
