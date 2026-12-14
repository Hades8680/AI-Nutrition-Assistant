"""Keeping the recipe tables free of data nobody owns.

A Recipe has no owner of its own: a person "has" a recipe only through a
UserRecipeHistory row that points at it. So when the last history row goes, the
recipe, with its ingredient lines, would be left behind holding what someone ate.
Everything that deletes history calls delete_orphan_recipes afterwards.
"""
from typing import Iterable, List, Optional, Set

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.recipe import Recipe, RecipeIngredient, UserRecipeHistory

_CHUNK = 500  # stays under SQLite's limit on bound variables


def _chunks(items: List[str]):
    for i in range(0, len(items), _CHUNK):
        yield items[i:i + _CHUNK]


def find_orphan_recipe_ids(db: Session, candidate_ids: Optional[Iterable[str]] = None) -> List[str]:
    """Ids of recipes that no history row points at.

    With `candidate_ids`, only those recipes are considered (cheap, used right
    after a delete). Without, every recipe is checked (the one-off sweep).
    """
    referenced = select(UserRecipeHistory.recipe_id)
    if candidate_ids is None:
        return list(db.scalars(select(Recipe.id).where(Recipe.id.not_in(referenced))))

    wanted: Set[str] = {i for i in candidate_ids if i}
    found: List[str] = []
    for chunk in _chunks(sorted(wanted)):
        found += db.scalars(
            select(Recipe.id).where(Recipe.id.in_(chunk), Recipe.id.not_in(referenced))
        )
    return found


def delete_orphan_recipes(db: Session, candidate_ids: Optional[Iterable[str]] = None) -> int:
    """Delete the orphaned recipes (and their ingredients). Returns how many recipes went.

    Does not commit: the caller's transaction decides, so the history delete and
    this cleanup succeed or fail together.
    """
    ids = find_orphan_recipe_ids(db, candidate_ids)
    for chunk in _chunks(ids):
        db.query(RecipeIngredient).filter(RecipeIngredient.recipe_id.in_(chunk)).delete(synchronize_session=False)
        db.query(Recipe).filter(Recipe.id.in_(chunk)).delete(synchronize_session=False)
    return len(ids)
