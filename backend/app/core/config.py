import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Personalized Nutrition & Recipe Assistant"
    API_V1_STR: str = "/api"
    SECRET_KEY: str = "dev-secret-key-change-in-production-1234567890"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    DATABASE_URL: str = "sqlite:///./nutrition_assistant.db"
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5500",
        "http://localhost:8000",
        "chrome-extension://*",
        "*"
    ]
    
    # Nutrition APIs
    USDA_API_KEY: str = os.getenv("USDA_API_KEY", "DEMO_KEY")
    EDAMAM_APP_ID: str = os.getenv("EDAMAM_APP_ID", "")
    EDAMAM_APP_KEY: str = os.getenv("EDAMAM_APP_KEY", "")
    
    # Macros Calculator Integration (Open-Source Foundation)
    MACROS_CALCULATOR_BASE_URL: str = os.getenv("MACROS_CALCULATOR_BASE_URL", "http://localhost:8001/api")
    MACROS_CALCULATOR_TOKEN: str = os.getenv("MACROS_CALCULATOR_TOKEN", "")

    # AI / LLM Integration (OpenAI-compatible or local Ollama / Gemini API)
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    AI_MODEL: str = os.getenv("AI_MODEL", "gpt-4o-mini")
    
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

settings = Settings()
