from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token, decode_access_token
from app.models.user import User
from app.models.profile import UserProfile, NutritionProfile
from app.services.nutrition_calculator import NutritionCalculator
from app.schemas.auth import UserRegisterRequest, UserLoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)) -> User:
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user

@router.post("/register", response_model=TokenResponse)
def register(req: UserRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")
        
    hashed = get_password_hash(req.password)
    user = User(email=req.email, hashed_password=hashed)
    db.add(user)
    db.flush()
    
    # Initialize default profile
    profile = UserProfile(
        user_id=user.id,
        age=22,
        sex="male",
        height_cm=175.0,
        weight_kg=74.0,
        activity_level="very_active",
        goal="lose_weight"
    )
    db.add(profile)
    
    # Initialize calculated nutrition profile
    nut_targets = NutritionCalculator.calculate_daily_targets(
        weight_kg=profile.weight_kg,
        height_cm=profile.height_cm,
        age=profile.age,
        sex=profile.sex,
        activity_level=profile.activity_level,
        goal=profile.goal
    )
    nut_profile = NutritionProfile(
        user_id=user.id,
        bmr=nut_targets["bmr"],
        tdee=nut_targets["tdee"],
        daily_calories=nut_targets["daily_calories"],
        protein_g=nut_targets["protein_g"],
        carbs_g=nut_targets["carbs_g"],
        fat_g=nut_targets["fat_g"]
    )
    db.add(nut_profile)
    db.commit()
    db.refresh(user)
    
    token = create_access_token(subject=user.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        email=user.email
    )

@router.post("/login", response_model=TokenResponse)
def login(req: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        
    token = create_access_token(subject=user.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        email=user.email
    )
