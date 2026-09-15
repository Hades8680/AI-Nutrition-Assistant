from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime

class ActivityLevelDetail(BaseModel):
    key: str
    name_vn: str
    multiplier: float
    description_vn: str
    example_vn: str

class GoalDetail(BaseModel):
    key: str
    name_vn: str
    category: str
    calorie_adjustment_description: str
    explanation_vn: str

class UserProfileBase(BaseModel):
    age: int = Field(25, ge=10, le=120)
    sex: str = Field("male", pattern="^(male|female)$")
    height_cm: float = Field(170.0, ge=50, le=250)
    weight_kg: float = Field(65.0, ge=20, le=300)
    activity_level: str = Field(
        "moderately_active",
        pattern="^(sedentary|lightly_active|moderately_active|very_active|extra_active)$"
    )
    goal: str = Field(
        "maintenance",
        pattern="^(slow_weight_loss|moderate_weight_loss|aggressive_weight_loss|weight_loss|lose_weight|maintenance|maintain_weight|slow_weight_gain|moderate_weight_gain|weight_gain|gain_weight|muscle_gain)$"
    )
    
    # Extended Optional Fields (Phần 3)
    target_weight: Optional[float] = Field(None, ge=20, le=300)
    weekly_weight_change_goal: Optional[float] = Field(None, ge=-2.0, le=2.0)  # kg per week
    meal_frequency: Optional[int] = Field(3, ge=1, le=8)
    preferred_calorie_distribution: Optional[Dict[str, float]] = Field(default_factory=dict)
    
    # Preferences & Restrictions
    dietary_preferences: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    food_restrictions: List[str] = Field(default_factory=list)
    disliked_foods: List[str] = Field(default_factory=list)
    preferred_foods: List[str] = Field(default_factory=list)

class UserProfileUpdate(UserProfileBase):
    pass

class UserProfileResponse(UserProfileBase):
    user_id: str
    updated_at: Optional[datetime] = None

class UserImportRequest(UserProfileBase):
    pass

class MacrosSyncRequest(BaseModel):
    macros_token: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    created_at: datetime
    profile: Optional[UserProfileResponse] = None

