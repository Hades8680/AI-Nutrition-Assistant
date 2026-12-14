"""Request and response shapes for the "my data" endpoints (app/api/me.py)."""
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Severity = Literal["CRITICAL", "WARNING", "NOTICE", "NONE"]
SortKey = Literal["analyzed_desc", "analyzed_asc", "score_desc", "score_asc", "name_asc"]

EXPORT_FORMAT = "ai-nutrition-analysis"
EXPORT_SCHEMA_VERSION = 1


class HistoryListItem(BaseModel):
    id: str
    recipe_id: str
    recipe_name: str
    source_url: Optional[str] = None
    servings_analyzed: float
    compatibility_score: float
    compatibility_tier: str
    calories_per_serving: float = 0.0
    protein_per_serving: float = 0.0
    analyzed_at: Optional[datetime] = None
    # What the allergy check found when this was analysed. Rows from before the
    # check existed report NONE with allergy_status None (not checked).
    allergy_severity: Severity = "NONE"
    allergy_status: Optional[Literal["OK", "PARTIAL", "NOT_APPLICABLE"]] = None
    # How many times this analysis was sent to Macros as a meal ("đã ăn").
    eaten_count: int = 0


class HistoryPage(BaseModel):
    items: List[HistoryListItem]
    total: int
    limit: int
    offset: int
    # True when a text/severity filter had to look at more rows than it is
    # willing to, so `total` may undercount.
    truncated: bool = False


class HistoryDetail(HistoryListItem):
    ai_explanation: Optional[str] = None
    allergy_check: Optional[Dict[str, Any]] = None
    penalties: List[Dict[str, Any]] = Field(default_factory=list)
    score_before_penalty: Optional[float] = None
    recipe: Dict[str, Any]


class DataSummary(BaseModel):
    history_count: int
    recipe_count: int
    oldest_analysis: Optional[datetime] = None
    newest_analysis: Optional[datetime] = None
    agent_runs_today: int
    agent_daily_limit: int
    # Meals sent to Macros from an analysis: what was eaten, not just scanned.
    eaten_count: int = 0
    eaten_recipe_count: int = 0
    last_eaten_on: Optional[date] = None


class BulkDeleteRequest(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=200)


class BulkDeleteResult(BaseModel):
    deleted: int
    recipes_removed: int


class DeleteAllRequest(BaseModel):
    # Typed by the person at the keyboard; the server checks it as well, so a
    # script cannot wipe an account by accident.
    confirm: str


class DeleteAllResult(BaseModel):
    history_removed: int
    recipes_removed: int
    agent_counters_removed: int
    notes_removed: int = 0
    meal_logs_removed: int = 0
    meal_plan_removed: int = 0


# ------------------------------------------------------------- recipes (notes)

MAX_TAGS = 10
MAX_TAG_LEN = 30
MAX_NOTE_LEN = 1000
RecipeSort = Literal["recent", "name", "score", "count", "eaten"]


class RecipeGroup(BaseModel):
    """One recipe as the person sees it: every analysis of the same page, together."""
    key: str
    name: str
    source_url: Optional[str] = None
    analyses: int
    latest_history_id: str
    latest_recipe_id: str
    latest_score: float
    latest_tier: str
    latest_analyzed_at: Optional[datetime] = None
    calories_per_serving: float = 0.0
    protein_per_serving: float = 0.0
    allergy_severity: Severity = "NONE"
    allergy_status: Optional[Literal["OK", "PARTIAL", "NOT_APPLICABLE"]] = None
    favorite: bool = False
    tags: List[str] = Field(default_factory=list)
    note: Optional[str] = None
    note_updated_at: Optional[datetime] = None
    eaten_count: int = 0
    last_eaten_on: Optional[date] = None


class TagCount(BaseModel):
    tag: str
    count: int


class RecipePage(BaseModel):
    items: List[RecipeGroup]
    total: int
    limit: int
    offset: int
    tags: List[TagCount]
    favorites: int
    truncated: bool = False


class RecipeNoteUpdate(BaseModel):
    """Fields left out are not changed. Clearing all three removes the note."""
    key: str = Field(min_length=1, max_length=1100)
    favorite: Optional[bool] = None
    tags: Optional[List[str]] = Field(default=None, max_length=50)
    note: Optional[str] = Field(default=None, max_length=MAX_NOTE_LEN)


class RecipeDeleteRequest(BaseModel):
    keys: List[str] = Field(min_length=1, max_length=200)


class RecipeDeleteResult(BaseModel):
    recipes_deleted: int
    history_removed: int
    recipes_removed: int
    notes_removed: int


# ---------------------------------------------------------------- import

MAX_IMPORT_ITEMS = 1000
MAX_IMPORT_BYTES = 8 * 1024 * 1024
MAX_METRICS_CHARS = 20_000
MAX_MEAL_LOGS = 20_000


class ImportIngredient(BaseModel):
    model_config = ConfigDict(extra="ignore")

    raw_text: str = Field(max_length=512)
    normalized_name: str = Field(default="", max_length=255)
    quantity: float = Field(default=1.0, ge=0, le=1_000_000, allow_inf_nan=False)
    unit: str = Field(default="serving", max_length=50)
    calories: float = Field(default=0.0, ge=0, le=1_000_000, allow_inf_nan=False)
    protein: float = Field(default=0.0, ge=0, le=1_000_000, allow_inf_nan=False)
    carbs: float = Field(default=0.0, ge=0, le=1_000_000, allow_inf_nan=False)
    fat: float = Field(default=0.0, ge=0, le=1_000_000, allow_inf_nan=False)


class ImportRecipe(BaseModel):
    # Ids and owners in the file are ignored (extra="ignore"): an import is always
    # assigned to whoever sent it.
    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=1024)
    servings: int = Field(default=1, ge=1, le=100)
    instructions: List[str] = Field(default_factory=list, max_length=60)
    total_calories: float = Field(default=0.0, ge=0, le=10_000_000, allow_inf_nan=False)
    total_protein: float = Field(default=0.0, ge=0, le=10_000_000, allow_inf_nan=False)
    total_carbs: float = Field(default=0.0, ge=0, le=10_000_000, allow_inf_nan=False)
    total_fat: float = Field(default=0.0, ge=0, le=10_000_000, allow_inf_nan=False)
    ingredients: List[ImportIngredient] = Field(default_factory=list, max_length=100)


class ImportItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    analyzed_at: datetime
    servings_analyzed: float = Field(default=1.0, gt=0, le=100, allow_inf_nan=False)
    compatibility_score: float = Field(ge=0, le=100, allow_inf_nan=False)
    compatibility_tier: str = Field(min_length=1, max_length=50)
    personalized_metrics: Dict[str, Any] = Field(default_factory=dict)
    ai_explanation: Optional[str] = Field(default=None, max_length=5000)
    recipe: ImportRecipe


class ImportBundle(BaseModel):
    model_config = ConfigDict(extra="ignore")

    format: Literal["ai-nutrition-analysis"]
    schema_version: Literal[1]
    # Validated one by one in the handler, so a single bad entry is reported and
    # skipped instead of rejecting the whole file.
    history: List[Any] = Field(max_length=MAX_IMPORT_ITEMS)
    # Optional: files exported before notes existed have none.
    recipe_notes: List[Any] = Field(default_factory=list, max_length=MAX_IMPORT_ITEMS)
    # Optional: files exported before "đã ăn" existed have none.
    meal_logs: List[Any] = Field(default_factory=list, max_length=MAX_MEAL_LOGS)


class ImportNote(BaseModel):
    model_config = ConfigDict(extra="ignore")

    key: str = Field(min_length=1, max_length=1100)
    favorite: bool = False
    tags: List[str] = Field(default_factory=list, max_length=50)
    note: Optional[str] = Field(default=None, max_length=MAX_NOTE_LEN)


class ImportResult(BaseModel):
    imported: int
    skipped_duplicates: int
    rejected: int
    notes_imported: int = 0
    meal_logs_imported: int = 0


# ------------------------------------------------------------ eaten (meal logs)

MealType = Literal["breakfast", "lunch", "dinner", "snack"]


class EatenItem(BaseModel):
    """One recipe the person accepted and ate (sent to Macros as a meal)."""
    id: str
    recipe_name: str
    recipe_key: str
    source_url: Optional[str] = None
    meal_date: date
    meal_type: str
    servings: float
    calories: float
    protein: float
    carbs: float
    fat: float
    logged_at: Optional[datetime] = None
    macros_meal_id: Optional[int] = None
    # The analysis it came from, while that analysis still exists.
    history_id: Optional[str] = None
    compatibility_score: Optional[float] = None
    allergy_severity: Severity = "NONE"


class EatenTotals(BaseModel):
    meals: int = 0
    days: int = 0
    calories: float = 0.0
    protein: float = 0.0
    carbs: float = 0.0
    fat: float = 0.0


class EatenPage(BaseModel):
    items: List[EatenItem]
    total: int
    limit: int
    offset: int
    # Over every row the filters match, not just this page.
    totals: EatenTotals


class ImportMealLog(BaseModel):
    model_config = ConfigDict(extra="ignore")

    recipe_name: str = Field(min_length=1, max_length=255)
    recipe_key: Optional[str] = Field(default=None, max_length=1100)
    source_url: Optional[str] = Field(default=None, max_length=1024)
    meal_date: date
    meal_type: MealType = "lunch"
    servings: float = Field(default=1.0, gt=0, le=100, allow_inf_nan=False)
    calories: float = Field(default=0.0, ge=0, le=100_000, allow_inf_nan=False)
    protein: float = Field(default=0.0, ge=0, le=100_000, allow_inf_nan=False)
    carbs: float = Field(default=0.0, ge=0, le=100_000, allow_inf_nan=False)
    fat: float = Field(default=0.0, ge=0, le=100_000, allow_inf_nan=False)
    logged_at: datetime
