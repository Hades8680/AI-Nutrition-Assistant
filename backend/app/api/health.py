from fastapi import APIRouter
from datetime import datetime, timezone

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI Personalized Nutrition & Recipe Assistant API",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0"
    }
