"""The signed-in person's own data: browse, export, import and erase it.

Everything here is scoped to the caller's Macros user id. Nothing accepts a user
id from the URL, the query string or an uploaded file.
"""
import json
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.macros_auth import MacrosUser, get_current_user
from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory
from app.models.substitution import AgentUsage
from app.models.recipe_note import UserRecipeNote
from app.models.meal_log import UserMealLog
from app.models.meal_plan import UserMealPlanEntry
from app.schemas.data_management import (
    EXPORT_FORMAT, EXPORT_SCHEMA_VERSION, MAX_IMPORT_BYTES, MAX_METRICS_CHARS, MAX_TAG_LEN, MAX_TAGS,
    DataSummary, DeleteAllRequest, DeleteAllResult, EatenItem, EatenPage, EatenTotals,
    HistoryDetail, HistoryListItem, HistoryPage,
    ImportBundle, ImportItem, ImportMealLog, ImportNote, ImportResult, RecipeDeleteRequest, RecipeDeleteResult,
    RecipeGroup, RecipeNoteUpdate, RecipePage, RecipeSort, Severity, SortKey, TagCount,
)
from app.services import rate_limiter
from app.services.data_hygiene import delete_orphan_recipes
from app.services.recipe_groups import (
    clean_tags, delete_orphan_notes, group_history, notes_by_key, recipe_key, user_keys, user_rows,
)
from app.services.safety_validator import normalize, strip_diacritics

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/me", tags=["My data"])

# A text or severity filter reads the person's whole history into memory; this is
# the most rows it will look at. Real histories are hundreds of rows, not thousands.
FILTER_SCAN_CAP = 5000
EXPORT_CAP = 5000
DELETE_CONFIRMATION = "XOA"


# --------------------------------------------------------------------- helpers

def _limit(user: MacrosUser, action: str) -> None:
    try:
        rate_limiter.check(user.id, action)
    except rate_limiter.TooManyRequests as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Bạn thao tác quá nhiều lần. Vui lòng thử lại sau ít phút.",
            headers={"Retry-After": str(e.retry_after)},
        )


def _utc(dt: Optional[datetime]) -> Optional[datetime]:
    """The database keeps naive UTC; give the API aware UTC."""
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _naive_utc(dt: datetime) -> datetime:
    return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt


def _allergy(metrics: Optional[dict]) -> Dict[str, Any]:
    check = (metrics or {}).get("allergy_check")
    if not isinstance(check, dict):
        return {"allergy_severity": "NONE", "allergy_status": None}
    severity = check.get("highest_severity")
    status_ = check.get("status")
    return {
        "allergy_severity": severity if severity in ("CRITICAL", "WARNING", "NOTICE") else "NONE",
        "allergy_status": status_ if status_ in ("OK", "PARTIAL", "NOT_APPLICABLE") else None,
    }


def _list_item(h: UserRecipeHistory, recipe_name: Optional[str], source_url: Optional[str]) -> HistoryListItem:
    metrics = h.personalized_metrics or {}
    return HistoryListItem(
        id=h.id,
        recipe_id=h.recipe_id,
        recipe_name=recipe_name or "Chưa xác định",
        source_url=source_url,
        servings_analyzed=h.servings_analyzed or 1.0,
        compatibility_score=h.compatibility_score,
        compatibility_tier=h.compatibility_tier,
        calories_per_serving=float((metrics.get("calories") or {}).get("value") or 0.0),
        protein_per_serving=float((metrics.get("protein") or {}).get("value") or 0.0),
        analyzed_at=_utc(h.analyzed_at),
        **_allergy(metrics),
    )


def _mine(db: Session, user: MacrosUser):
    return (
        db.query(UserRecipeHistory, Recipe.name, Recipe.source_url)
        .outerjoin(Recipe, Recipe.id == UserRecipeHistory.recipe_id)
        .filter(UserRecipeHistory.macros_user_id == user.id)
    )


def _order(sort: str):
    h = UserRecipeHistory
    return {
        "analyzed_desc": [h.analyzed_at.desc(), h.id.desc()],
        "analyzed_asc": [h.analyzed_at.asc(), h.id.asc()],
        "score_desc": [h.compatibility_score.desc(), h.analyzed_at.desc(), h.id.desc()],
        "score_asc": [h.compatibility_score.asc(), h.analyzed_at.desc(), h.id.desc()],
        "name_asc": [func.lower(Recipe.name).asc(), h.id.asc()],
    }[sort]


def _fold(text: str) -> str:
    """Case- and accent-insensitive form, so "ca hap" finds "Cá hấp"."""
    return strip_diacritics(normalize(text))


def _eaten_by_history(db: Session, user_id: int, history_ids: List[str]) -> Dict[str, int]:
    """How many times each of these analyses was sent to Macros as a meal."""
    if not history_ids:
        return {}
    rows = (
        db.query(UserMealLog.history_id, func.count(UserMealLog.id))
        .filter(UserMealLog.macros_user_id == user_id, UserMealLog.history_id.in_(history_ids))
        .group_by(UserMealLog.history_id)
        .all()
    )
    return {hid: n for hid, n in rows}


def _with_eaten(db: Session, user_id: int, items: List[HistoryListItem]) -> List[HistoryListItem]:
    counts = _eaten_by_history(db, user_id, [i.id for i in items])
    for i in items:
        i.eaten_count = counts.get(i.id, 0)
    return items


def _eaten_by_key(db: Session, user_id: int) -> Dict[str, tuple]:
    """recipe_key -> (times eaten, last day eaten)."""
    rows = (
        db.query(UserMealLog.recipe_key, func.count(UserMealLog.id), func.max(UserMealLog.meal_date))
        .filter(UserMealLog.macros_user_id == user_id)
        .group_by(UserMealLog.recipe_key)
        .all()
    )
    return {k: (n, last) for k, n, last in rows}


# --------------------------------------------------------------------- history

@router.get("/history", response_model=HistoryPage)
def list_history(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: Optional[str] = Query(None, max_length=100),
    score_min: Optional[float] = Query(None, ge=0, le=100),
    score_max: Optional[float] = Query(None, ge=0, le=100),
    severity: Optional[Severity] = None,
    date_from: Optional[date] = Query(None, alias="from"),
    date_to: Optional[date] = Query(None, alias="to"),
    sort: SortKey = "analyzed_desc",
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if score_min is not None and score_max is not None and score_min > score_max:
        raise HTTPException(status_code=422, detail="score_min must not be above score_max")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="from must not be after to")

    query = _mine(db, current_user)
    h = UserRecipeHistory
    if score_min is not None:
        query = query.filter(h.compatibility_score >= score_min)
    if score_max is not None:
        query = query.filter(h.compatibility_score <= score_max)
    if date_from:
        query = query.filter(h.analyzed_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        query = query.filter(h.analyzed_at < datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
    query = query.order_by(*_order(sort))

    needle = _fold(q) if q and q.strip() else ""
    if not needle and not severity:
        total = query.order_by(None).count()
        rows = query.offset(offset).limit(limit).all()
        return HistoryPage(items=_with_eaten(db, current_user.id, [_list_item(*r) for r in rows]),
                           total=total, limit=limit, offset=offset)

    # Accent-insensitive text and the severity buried in the metrics JSON cannot
    # be filtered portably in SQL, so filter in Python over a bounded scan. The
    # SQL ordering above is kept, so paging stays stable.
    scanned = query.limit(FILTER_SCAN_CAP).all()
    items = [_list_item(*r) for r in scanned]
    if needle:
        items = [i for i in items if needle in _fold(i.recipe_name)]
    if severity:
        items = [i for i in items if i.allergy_severity == severity]
    return HistoryPage(
        items=_with_eaten(db, current_user.id, items[offset:offset + limit]), total=len(items), limit=limit,
        offset=offset, truncated=len(scanned) >= FILTER_SCAN_CAP,
    )


@router.get("/history/{history_id}", response_model=HistoryDetail)
def history_detail(
    history_id: str,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = _mine(db, current_user).filter(UserRecipeHistory.id == history_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy mục lịch sử.")
    history, name, source_url = row
    recipe = db.get(Recipe, history.recipe_id)
    metrics = history.personalized_metrics or {}
    base = _with_eaten(db, current_user.id, [_list_item(history, name, source_url)])[0].model_dump()
    return HistoryDetail(
        **base,
        ai_explanation=history.ai_explanation,
        allergy_check=metrics.get("allergy_check") if isinstance(metrics.get("allergy_check"), dict) else None,
        penalties=metrics.get("penalties") if isinstance(metrics.get("penalties"), list) else [],
        score_before_penalty=metrics.get("score_before_penalty"),
        recipe={
            "id": recipe.id if recipe else history.recipe_id,
            "name": name or "Chưa xác định",
            "source_url": source_url,
            "servings": recipe.servings if recipe else 1,
            "instructions": (recipe.instructions or []) if recipe else [],
            "total_calories": recipe.total_calories if recipe else 0.0,
            "total_protein": recipe.total_protein if recipe else 0.0,
            "total_carbs": recipe.total_carbs if recipe else 0.0,
            "total_fat": recipe.total_fat if recipe else 0.0,
            "ingredients": [
                {"raw_text": i.raw_text, "name": i.normalized_name, "quantity": i.quantity, "unit": i.unit,
                 "calories": i.calories, "protein": i.protein, "carbs": i.carbs, "fat": i.fat}
                for i in (recipe.ingredients if recipe else [])
            ],
        },
    )


# --------------------------------------------------------------------- recipes

def _group_item(group: Dict[str, Any], note: Optional[UserRecipeNote]) -> RecipeGroup:
    latest = _list_item(group["latest"], group["name"], group["source_url"])
    return RecipeGroup(
        key=group["key"], name=latest.recipe_name, source_url=group["source_url"],
        analyses=len(group["history_ids"]),
        latest_history_id=latest.id, latest_recipe_id=latest.recipe_id,
        latest_score=latest.compatibility_score, latest_tier=latest.compatibility_tier,
        latest_analyzed_at=latest.analyzed_at,
        calories_per_serving=latest.calories_per_serving, protein_per_serving=latest.protein_per_serving,
        allergy_severity=latest.allergy_severity, allergy_status=latest.allergy_status,
        favorite=bool(note and note.favorite), tags=list(note.tags or []) if note else [],
        note=note.note if note else None, note_updated_at=_utc(note.updated_at) if note else None,
    )


@router.get("/recipes", response_model=RecipePage)
def list_recipes(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    q: Optional[str] = Query(None, max_length=100),
    tag: Optional[str] = Query(None, max_length=MAX_TAG_LEN),
    favorite: Optional[bool] = None,
    sort: RecipeSort = "recent",
    eaten: Optional[bool] = None,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The caller's recipes: every analysis of the same page counted as one recipe,
    with the latest analysis shown and the caller's favourite/tags/note on it."""
    rows = user_rows(db, current_user.id, cap=FILTER_SCAN_CAP + 1)
    truncated = len(rows) > FILTER_SCAN_CAP
    groups = group_history(rows[:FILTER_SCAN_CAP])
    notes = notes_by_key(db, current_user.id)
    items = [_group_item(g, notes.get(k)) for k, g in groups.items()]
    eaten_counts = _eaten_by_key(db, current_user.id)
    for item in items:
        item.eaten_count, item.last_eaten_on = eaten_counts.get(item.key, (0, None))

    tag_counts: Dict[str, TagCount] = {}
    for item in items:
        for t in item.tags:
            entry = tag_counts.setdefault(t.casefold(), TagCount(tag=t, count=0))
            entry.count += 1
    favorites = sum(1 for i in items if i.favorite)

    needle = _fold(q) if q and q.strip() else ""
    if needle:
        items = [i for i in items if needle in _fold(i.name) or (i.note and needle in _fold(i.note))]
    if tag and tag.strip():
        wanted = tag.strip().casefold()
        items = [i for i in items if any(t.casefold() == wanted for t in i.tags)]
    if favorite is not None:
        items = [i for i in items if i.favorite == favorite]
    if eaten is not None:
        items = [i for i in items if (i.eaten_count > 0) == eaten]

    if sort == "name":
        items.sort(key=lambda i: _fold(i.name))
    elif sort == "score":
        items.sort(key=lambda i: -i.latest_score)
    elif sort == "count":
        items.sort(key=lambda i: -i.analyses)
    elif sort == "eaten":
        items.sort(key=lambda i: (-i.eaten_count, -(i.last_eaten_on.toordinal() if i.last_eaten_on else 0)))
    # "recent": groups already come newest first.

    return RecipePage(
        items=items[offset:offset + limit], total=len(items), limit=limit, offset=offset,
        tags=sorted(tag_counts.values(), key=lambda t: (-t.count, t.tag.casefold())),
        favorites=favorites, truncated=truncated,
    )


@router.put("/recipes/note")
def update_recipe_note(
    body: RecipeNoteUpdate,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Set the caller's favourite / tags / note on one of their recipes.

    The key goes in the body (it holds a URL). A key the caller has no analysis
    of is a 404, the same as a key that does not exist.
    """
    if body.key not in user_keys(db, current_user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy công thức.")
    note = db.query(UserRecipeNote).filter(
        UserRecipeNote.macros_user_id == current_user.id, UserRecipeNote.recipe_key == body.key
    ).first()
    if note is None:
        note = UserRecipeNote(macros_user_id=current_user.id, recipe_key=body.key, favorite=False, tags=[], note=None)
        db.add(note)
    if body.favorite is not None:
        note.favorite = body.favorite
    if body.tags is not None:
        note.tags = clean_tags(body.tags, MAX_TAGS, MAX_TAG_LEN)
    if body.note is not None:
        note.note = body.note.strip() or None
    note.updated_at = datetime.now(timezone.utc)

    if not note.favorite and not note.tags and not note.note:
        if note.id is not None:
            db.delete(note)
        else:
            db.expunge(note)
        db.commit()
        return {"key": body.key, "favorite": False, "tags": [], "note": None, "updated_at": None}
    db.commit()
    return {"key": body.key, "favorite": note.favorite, "tags": list(note.tags or []), "note": note.note,
            "updated_at": _utc(note.updated_at)}


@router.post("/recipes/delete", response_model=RecipeDeleteResult)
def delete_recipes(
    body: RecipeDeleteRequest,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete whole recipes: every analysis of each, and the caller's note on it.

    Keys the caller does not have are skipped without saying which.
    """
    _limit(current_user, "bulk_delete")
    groups = group_history(user_rows(db, current_user.id))
    wanted = [k for k in dict.fromkeys(body.keys) if k in groups]
    history_ids = [hid for k in wanted for hid in groups[k]["history_ids"]]
    recipe_ids = {rid for k in wanted for rid in groups[k]["recipe_ids"]}
    history_removed = 0
    for start in range(0, len(history_ids), 500):
        history_removed += db.query(UserRecipeHistory).filter(
            UserRecipeHistory.macros_user_id == current_user.id,
            UserRecipeHistory.id.in_(history_ids[start:start + 500]),
        ).delete(synchronize_session=False)
    recipes_removed = delete_orphan_recipes(db, recipe_ids)
    notes_removed = delete_orphan_notes(db, current_user.id)
    db.commit()
    return RecipeDeleteResult(recipes_deleted=len(wanted), history_removed=history_removed,
                              recipes_removed=recipes_removed, notes_removed=notes_removed)


# ----------------------------------------------------------------------- eaten
#
# What the person accepted and ate: recipes sent to Macros as a meal. Kept apart
# from the analysis history, where every scan lands whether eaten or not.

@router.get("/eaten", response_model=EatenPage)
def list_eaten(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    q: Optional[str] = Query(None, max_length=100),
    date_from: Optional[date] = Query(None, alias="from"),
    date_to: Optional[date] = Query(None, alias="to"),
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Newest day first; `totals` add up every entry the filters match."""
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="from must not be after to")
    m = UserMealLog
    query = db.query(m).filter(m.macros_user_id == current_user.id)
    if date_from:
        query = query.filter(m.meal_date >= date_from)
    if date_to:
        query = query.filter(m.meal_date <= date_to)
    rows = query.order_by(m.meal_date.desc(), m.logged_at.desc(), m.id.desc()).limit(FILTER_SCAN_CAP).all()
    needle = _fold(q) if q and q.strip() else ""
    if needle:
        rows = [r for r in rows if needle in _fold(r.recipe_name)]

    totals = EatenTotals(
        meals=len(rows), days=len({r.meal_date for r in rows}),
        calories=round(sum(r.calories or 0 for r in rows), 1), protein=round(sum(r.protein or 0 for r in rows), 1),
        carbs=round(sum(r.carbs or 0 for r in rows), 1), fat=round(sum(r.fat or 0 for r in rows), 1),
    )
    page = rows[offset:offset + limit]
    # The analysis each came from, if the person still has it.
    hist_ids = [r.history_id for r in page if r.history_id]
    analyses = {
        h.id: h for h in db.query(UserRecipeHistory).filter(
            UserRecipeHistory.macros_user_id == current_user.id, UserRecipeHistory.id.in_(hist_ids)
        )
    } if hist_ids else {}
    items = []
    for r in page:
        h = analyses.get(r.history_id)
        items.append(EatenItem(
            id=r.id, recipe_name=r.recipe_name, recipe_key=r.recipe_key, source_url=r.source_url,
            meal_date=r.meal_date, meal_type=r.meal_type, servings=r.servings,
            calories=r.calories, protein=r.protein, carbs=r.carbs, fat=r.fat,
            logged_at=_utc(r.logged_at), macros_meal_id=r.macros_meal_id,
            history_id=h.id if h else None,
            compatibility_score=h.compatibility_score if h else None,
            allergy_severity=_allergy(h.personalized_metrics)["allergy_severity"] if h else "NONE",
        ))
    return EatenPage(items=items, total=len(rows), limit=limit, offset=offset, totals=totals)


@router.delete("/eaten/by-macros-meal/{macros_meal_id}")
def delete_eaten_by_macros_meal(
    macros_meal_id: int,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The meal was deleted in Macros: forget that it was eaten. Zero matches is not an error."""
    deleted = db.query(UserMealLog).filter(
        UserMealLog.macros_user_id == current_user.id, UserMealLog.macros_meal_id == macros_meal_id
    ).delete(synchronize_session=False)
    db.commit()
    return {"deleted": deleted}


@router.delete("/eaten/{log_id}")
def delete_eaten(
    log_id: str,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Forget one "đã ăn" entry. The meal in Macros is the caller's to delete
    (the extension does it with the person's own Macros token)."""
    deleted = db.query(UserMealLog).filter(
        UserMealLog.macros_user_id == current_user.id, UserMealLog.id == log_id
    ).delete(synchronize_session=False)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy món đã ăn.")
    db.commit()
    return {"deleted": deleted}


# --------------------------------------------------------------------- summary

@router.get("/data/summary", response_model=DataSummary)
def data_summary(
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    h = UserRecipeHistory
    count, oldest, newest = db.query(func.count(h.id), func.min(h.analyzed_at), func.max(h.analyzed_at)).filter(
        h.macros_user_id == current_user.id
    ).one()
    # Recipes as the "Công thức" tab counts them: analyses of the same page are one recipe.
    recipes = len(user_keys(db, current_user.id))
    today = datetime.now(timezone.utc).date().isoformat()
    usage = db.query(AgentUsage).filter(
        AgentUsage.macros_user_id == current_user.id, AgentUsage.day == today
    ).first()
    m = UserMealLog
    eaten, eaten_recipes, last_eaten = db.query(
        func.count(m.id), func.count(func.distinct(m.recipe_key)), func.max(m.meal_date)
    ).filter(m.macros_user_id == current_user.id).one()
    return DataSummary(
        history_count=count or 0, recipe_count=recipes or 0,
        oldest_analysis=_utc(oldest), newest_analysis=_utc(newest),
        agent_runs_today=usage.runs if usage else 0,
        agent_daily_limit=settings.SUBSTITUTION_DAILY_LIMIT,
        eaten_count=eaten or 0, eaten_recipe_count=eaten_recipes or 0, last_eaten_on=last_eaten,
    )


# ---------------------------------------------------------------------- export

@router.get("/data/export")
def export_data(
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Every analysis the caller has, with its recipe and ingredient lines."""
    _limit(current_user, "export")
    rows = (
        db.query(UserRecipeHistory)
        .filter(UserRecipeHistory.macros_user_id == current_user.id)
        .order_by(UserRecipeHistory.analyzed_at.asc(), UserRecipeHistory.id.asc())
        .limit(EXPORT_CAP + 1)
        .all()
    )
    truncated = len(rows) > EXPORT_CAP
    rows = rows[:EXPORT_CAP]

    history: List[Dict[str, Any]] = []
    for h in rows:
        recipe = db.get(Recipe, h.recipe_id)
        analyzed = _utc(h.analyzed_at)
        history.append({
            "analyzed_at": analyzed.isoformat().replace("+00:00", "Z") if analyzed else None,
            "servings_analyzed": h.servings_analyzed,
            "compatibility_score": h.compatibility_score,
            "compatibility_tier": h.compatibility_tier,
            "personalized_metrics": h.personalized_metrics or {},
            "ai_explanation": h.ai_explanation,
            "recipe": None if recipe is None else {
                "name": recipe.name, "source_url": recipe.source_url, "servings": recipe.servings,
                "instructions": recipe.instructions or [],
                "total_calories": recipe.total_calories, "total_protein": recipe.total_protein,
                "total_carbs": recipe.total_carbs, "total_fat": recipe.total_fat,
                "ingredients": [
                    {"raw_text": i.raw_text, "normalized_name": i.normalized_name, "quantity": i.quantity,
                     "unit": i.unit, "calories": i.calories, "protein": i.protein, "carbs": i.carbs, "fat": i.fat}
                    for i in recipe.ingredients
                ],
            },
        })
    # History rows whose recipe has gone cannot be restored; leave them out of the file.
    history = [item for item in history if item["recipe"] is not None]
    notes = [
        {"key": n.recipe_key, "favorite": bool(n.favorite), "tags": list(n.tags or []), "note": n.note}
        for n in notes_by_key(db, current_user.id).values()
    ]
    meal_logs = [
        {
            "recipe_name": m.recipe_name, "recipe_key": m.recipe_key, "source_url": m.source_url,
            "meal_date": m.meal_date.isoformat(), "meal_type": m.meal_type, "servings": m.servings,
            "calories": m.calories, "protein": m.protein, "carbs": m.carbs, "fat": m.fat,
            "logged_at": _utc(m.logged_at).isoformat().replace("+00:00", "Z") if m.logged_at else None,
        }
        for m in db.query(UserMealLog).filter(UserMealLog.macros_user_id == current_user.id)
        .order_by(UserMealLog.meal_date.asc(), UserMealLog.logged_at.asc())
    ]
    return {
        "format": EXPORT_FORMAT,
        "schema_version": EXPORT_SCHEMA_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "truncated": truncated,
        "history": history,
        "recipe_notes": notes,
        "meal_logs": meal_logs,
    }


# ---------------------------------------------------------------------- import

def _dedupe_key(name: str, analyzed_at: datetime, score: float) -> tuple:
    return (name.casefold(), _naive_utc(analyzed_at).replace(microsecond=0), round(score, 1))


@router.post("/data/import", response_model=ImportResult)
async def import_data(
    request: Request,
    bundle: ImportBundle,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add the analyses in an exported file to the caller's history.

    The file is untrusted input: sizes are bounded, every entry is validated on
    its own, ids and owners inside it are ignored, and an entry the caller
    already has (same recipe name, time and score) is skipped.
    """
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Tệp quá lớn (tối đa 8 MB).")
    _limit(current_user, "import")

    existing = {
        _dedupe_key(name or "", h.analyzed_at, h.compatibility_score)
        for h, name, _ in _mine(db, current_user).all() if h.analyzed_at
    }

    imported = skipped = rejected = 0
    for raw in bundle.history:
        try:
            item = ImportItem.model_validate(raw)
        except ValidationError:
            rejected += 1
            continue

        key = _dedupe_key(item.recipe.name, item.analyzed_at, item.compatibility_score)
        if key in existing:
            skipped += 1
            continue
        existing.add(key)

        metrics = item.personalized_metrics
        try:
            if len(json.dumps(metrics, ensure_ascii=False)) > MAX_METRICS_CHARS:
                metrics = {}
        except (TypeError, ValueError):
            metrics = {}

        recipe = Recipe(
            name=item.recipe.name, source_url=item.recipe.source_url, servings=item.recipe.servings,
            instructions=item.recipe.instructions,
            total_calories=item.recipe.total_calories, total_protein=item.recipe.total_protein,
            total_carbs=item.recipe.total_carbs, total_fat=item.recipe.total_fat,
        )
        db.add(recipe)
        db.flush()
        for ing in item.recipe.ingredients:
            db.add(RecipeIngredient(
                recipe_id=recipe.id, raw_text=ing.raw_text, normalized_name=ing.normalized_name or ing.raw_text[:255],
                quantity=ing.quantity, unit=ing.unit, calories=ing.calories, protein=ing.protein,
                carbs=ing.carbs, fat=ing.fat,
            ))
        db.add(UserRecipeHistory(
            macros_user_id=current_user.id, recipe_id=recipe.id,
            analyzed_at=_naive_utc(item.analyzed_at), servings_analyzed=item.servings_analyzed,
            compatibility_score=item.compatibility_score, compatibility_tier=item.compatibility_tier,
            personalized_metrics=metrics, ai_explanation=item.ai_explanation,
        ))
        imported += 1

    notes_imported = _import_notes(db, current_user.id, bundle.recipe_notes)
    meal_logs_imported = _import_meal_logs(db, current_user.id, bundle.meal_logs)
    db.commit()
    return ImportResult(imported=imported, skipped_duplicates=skipped, rejected=rejected,
                        notes_imported=notes_imported, meal_logs_imported=meal_logs_imported)


def _import_meal_logs(db: Session, user_id: int, raw_logs: List[Any]) -> int:
    """Add the "đã ăn" entries of a file. One already here (same recipe and the
    same moment it was logged) is skipped. Restored entries are not linked to a
    Macros meal or an analysis: ids in a file belong to another database."""
    if not raw_logs:
        return 0

    def key(name: str, logged_at: datetime) -> tuple:
        return (name.casefold(), _naive_utc(logged_at).replace(microsecond=0))

    existing = {
        key(name, at)
        for name, at in db.query(UserMealLog.recipe_name, UserMealLog.logged_at)
        .filter(UserMealLog.macros_user_id == user_id)
        if at
    }
    added = 0
    for raw in raw_logs:
        try:
            item = ImportMealLog.model_validate(raw)
        except ValidationError:
            continue
        k = key(item.recipe_name, item.logged_at)
        if k in existing:
            continue
        existing.add(k)
        db.add(UserMealLog(
            macros_user_id=user_id, recipe_key=item.recipe_key or recipe_key(item.source_url, item.recipe_name),
            recipe_name=item.recipe_name, source_url=item.source_url, meal_date=item.meal_date,
            meal_type=item.meal_type, servings=item.servings, calories=item.calories, protein=item.protein,
            carbs=item.carbs, fat=item.fat, logged_at=_naive_utc(item.logged_at),
        ))
        added += 1
    return added


def _import_notes(db: Session, user_id: int, raw_notes: List[Any]) -> int:
    """Merge notes from a file into the caller's, for recipes the caller now has.

    Merging never loses what is already there: favourite is kept if either side
    has it, tags are the union, and an existing note text wins over the file's.
    Notes for recipes the caller has no analysis of are dropped.
    """
    if not raw_notes:
        return 0
    db.flush()
    keys = user_keys(db, user_id)
    current = notes_by_key(db, user_id)
    merged = 0
    for raw in raw_notes:
        try:
            item = ImportNote.model_validate(raw)
        except ValidationError:
            continue
        if item.key not in keys:
            continue
        tags = clean_tags(item.tags, MAX_TAGS, MAX_TAG_LEN)
        text = (item.note or "").strip() or None
        if not item.favorite and not tags and not text:
            continue
        note = current.get(item.key)
        if note is None:
            note = UserRecipeNote(macros_user_id=user_id, recipe_key=item.key, favorite=item.favorite,
                                  tags=tags, note=text, updated_at=datetime.now(timezone.utc))
            db.add(note)
            current[item.key] = note
        else:
            note.favorite = bool(note.favorite or item.favorite)
            note.tags = clean_tags(list(note.tags or []) + tags, MAX_TAGS, MAX_TAG_LEN)
            note.note = note.note or text
            note.updated_at = datetime.now(timezone.utc)
        merged += 1
    return merged


# ----------------------------------------------------------------------- erase

@router.delete("/data", response_model=DeleteAllResult)
def delete_my_data(
    body: DeleteAllRequest,
    current_user: MacrosUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Erase everything this service holds about the caller.

    The account, profile, meals and weights live in Macros-Calculator and are not
    touched here. Requires the confirmation word in the body.
    """
    if body.confirm.strip().upper() != DELETE_CONFIRMATION:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Gõ {DELETE_CONFIRMATION} để xác nhận xóa dữ liệu.",
        )
    _limit(current_user, "delete_all")

    mine = db.query(UserRecipeHistory).filter(UserRecipeHistory.macros_user_id == current_user.id)
    recipe_ids = [r[0] for r in mine.with_entities(UserRecipeHistory.recipe_id).distinct().all()]
    history_removed = mine.delete(synchronize_session=False)
    recipes_removed = delete_orphan_recipes(db, recipe_ids)
    counters = db.query(AgentUsage).filter(AgentUsage.macros_user_id == current_user.id).delete(
        synchronize_session=False
    )
    notes = db.query(UserRecipeNote).filter(UserRecipeNote.macros_user_id == current_user.id).delete(
        synchronize_session=False
    )
    meal_logs = db.query(UserMealLog).filter(UserMealLog.macros_user_id == current_user.id).delete(
        synchronize_session=False
    )
    meal_plan = db.query(UserMealPlanEntry).filter(UserMealPlanEntry.macros_user_id == current_user.id).delete(
        synchronize_session=False
    )
    db.commit()
    return DeleteAllResult(
        history_removed=history_removed, recipes_removed=recipes_removed, agent_counters_removed=counters,
        notes_removed=notes, meal_logs_removed=meal_logs, meal_plan_removed=meal_plan,
    )
