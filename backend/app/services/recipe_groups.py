"""What a "recipe" is from the person's point of view, and the notes they keep on it.

Every analysis stores its own Recipe row, so analysing the same page three times
gives three Recipe ids. The person thinks of that as one recipe analysed three
times. `recipe_key` is that identity:

  * a recipe with a source URL is the URL, normalised (scheme and host
    lower-cased, fragment, tracking parameters and a trailing slash dropped);
  * a recipe without one is its name, normalised (case, punctuation, spacing).

The key is derived from content, so it is the same on every analysis and after
an export/import round trip, which is what lets a note survive both.
"""
from collections import OrderedDict
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy.orm import Session

from app.models.recipe import Recipe, UserRecipeHistory
from app.models.recipe_note import UserRecipeNote
from app.services.safety_validator import normalize

_TRACKING_PREFIXES = ("utm_",)
_TRACKING_PARAMS = {"fbclid", "gclid", "ref", "igshid", "mc_cid", "mc_eid"}


def _normal_url(url: str) -> Optional[str]:
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        return None
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k.lower() not in _TRACKING_PARAMS and not k.lower().startswith(_TRACKING_PREFIXES)]
    path = parts.path.rstrip("/") or ""
    # http and https name the same recipe page.
    return urlunsplit(("https", parts.netloc.lower(), path, urlencode(query), ""))


def recipe_key(source_url: Optional[str], name: Optional[str]) -> str:
    if source_url:
        url = _normal_url(source_url)
        if url:
            return "url:" + url
    return "name:" + normalize(name or "")


def group_history(rows: Iterable[Tuple[UserRecipeHistory, Optional[str], Optional[str]]]) -> "OrderedDict[str, Dict[str, Any]]":
    """Group (history, recipe name, source url) rows by recipe key.

    Rows must arrive newest first: the first row of a group is its latest
    analysis, and supplies the name, score and ids shown for the group.
    """
    groups: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    for history, name, source_url in rows:
        key = recipe_key(source_url, name)
        group = groups.get(key)
        if group is None:
            groups[key] = {"key": key, "latest": history, "name": name, "source_url": source_url,
                           "history_ids": [history.id], "recipe_ids": {history.recipe_id}}
        else:
            group["history_ids"].append(history.id)
            group["recipe_ids"].add(history.recipe_id)
    return groups


def user_rows(db: Session, user_id: int, cap: Optional[int] = None):
    query = (
        db.query(UserRecipeHistory, Recipe.name, Recipe.source_url)
        .outerjoin(Recipe, Recipe.id == UserRecipeHistory.recipe_id)
        .filter(UserRecipeHistory.macros_user_id == user_id)
        .order_by(UserRecipeHistory.analyzed_at.desc(), UserRecipeHistory.id.desc())
    )
    return query.limit(cap).all() if cap else query.all()


def user_keys(db: Session, user_id: int) -> Set[str]:
    rows = (
        db.query(Recipe.source_url, Recipe.name)
        .join(UserRecipeHistory, UserRecipeHistory.recipe_id == Recipe.id)
        .filter(UserRecipeHistory.macros_user_id == user_id)
        .distinct()
        .all()
    )
    return {recipe_key(url, name) for url, name in rows}


def notes_by_key(db: Session, user_id: int) -> Dict[str, UserRecipeNote]:
    return {n.recipe_key: n for n in db.query(UserRecipeNote).filter(UserRecipeNote.macros_user_id == user_id)}


def delete_orphan_notes(db: Session, user_id: int) -> int:
    """Delete the person's notes on recipes they no longer have any analysis of.

    Called after every history delete, in the caller's transaction (no commit):
    deleting a recipe's history must not leave the note about it behind.
    """
    notes = db.query(UserRecipeNote).filter(UserRecipeNote.macros_user_id == user_id).all()
    if not notes:
        return 0
    db.flush()
    keep = user_keys(db, user_id)
    gone = [n for n in notes if n.recipe_key not in keep]
    for note in gone:
        db.delete(note)
    return len(gone)


def clean_tags(tags: Iterable[str], max_tags: int, max_len: int) -> List[str]:
    """Trimmed, single-spaced, deduplicated case-insensitively, in the order given."""
    seen, out = set(), []
    for raw in tags:
        tag = " ".join(str(raw).split())[:max_len]
        if not tag or tag.casefold() in seen:
            continue
        seen.add(tag.casefold())
        out.append(tag)
        if len(out) >= max_tags:
            break
    return out
