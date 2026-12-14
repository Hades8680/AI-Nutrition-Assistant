import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Personalized Nutrition & Recipe Assistant"
    API_V1_STR: str = "/api"
    # No SECRET_KEY / ALGORITHM / token lifetime: this service issues no tokens.
    # Authentication is delegated to Macros-Calculator (see app/core/macros_auth.py).

    # Database (recipes, food cache and analysis history only - no user data)
    DATABASE_URL: str = "sqlite:///./nutrition_assistant.db"

    # CORS. Explicit origins only. Add the extension with its exact id, e.g.
    #   CORS_ORIGINS='["http://localhost:5173","chrome-extension://abcdefghijklmnopabcdefghijklmnop"]'
    # "chrome-extension://*" is not a valid CORS pattern, and "*" admits any site.
    # (Requests from the extension's own pages are covered by host_permissions
    # in manifest.json and do not depend on this list.)
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5500",
        "http://localhost:8000",
    ]

    # How long a verified bearer token and its Macros profile are remembered.
    # Short on purpose: it bounds how long a token revoked in Macros (password
    # change) keeps working here. 0 disables the cache.
    MACROS_AUTH_CACHE_TTL_S: int = int(os.getenv("MACROS_AUTH_CACHE_TTL_S", "30"))
    # The profile (allergies, conditions, goals) is NOT cached by default: the extension writes it straight to
    # Macros, so a cached copy would hide an allergy the person has just added from the very next analysis.
    MACROS_PROFILE_CACHE_TTL_S: int = int(os.getenv("MACROS_PROFILE_CACHE_TTL_S", "0"))
    
    # Nutrition APIs
    USDA_API_KEY: str = os.getenv("USDA_API_KEY", "DEMO_KEY")
    EDAMAM_APP_ID: str = os.getenv("EDAMAM_APP_ID", "")
    EDAMAM_APP_KEY: str = os.getenv("EDAMAM_APP_KEY", "")
    
    # Macros Calculator Integration (Open-Source Foundation)
    MACROS_CALCULATOR_BASE_URL: str = os.getenv("MACROS_CALCULATOR_BASE_URL", "http://localhost:8001/api")
    # Optional service credential, used ONLY for the public food-library search.
    # Never used to read any user's data.
    MACROS_CALCULATOR_TOKEN: str = os.getenv("MACROS_CALCULATOR_TOKEN", "")

    # Allergy & Health Guard. The deterministic rule layer always runs; this
    # switches the LLM layer that looks for hidden ingredients. When it is off
    # or fails, results are marked PARTIAL ("not fully checked"), never "safe".
    ALLERGY_LLM_ENABLED: bool = True
    ALLERGY_LLM_TIMEOUT_S: float = 20.0

    # Substitution Agent. The deterministic path (rules + validator) always works;
    # the LLM only chooses and explains among foods that already passed validation.
    SUBSTITUTION_LLM_ENABLED: bool = True
    SUBSTITUTION_TIMEOUT_S: float = 25.0          # whole agent run
    SUBSTITUTION_MAX_TOOL_STEPS: int = 5          # tool calls the LLM may make
    SUBSTITUTION_DAILY_LIMIT: int = 20            # runs per user per UTC day
    SUBSTITUTION_GLOBAL_DAILY_LIMIT: int = 500    # runs across all users per UTC day
    SUBSTITUTION_CACHE_TTL_DAYS: int = 7

    # AI / LLM Integration (Google Gemini API & OpenAI-compatible)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    AI_MODEL: str = os.getenv("AI_MODEL", "gpt-4o-mini")
    
    model_config = SettingsConfigDict(case_sensitive=True, env_file=".env", extra="ignore")

settings = Settings()
