"""
App settings, loaded once from environment variables / the `.env` file.

Why pydantic-settings?  It reads `.env`, converts types (e.g. "15" -> 15) and
fails early with a clear error if something required is missing.

Usage anywhere in the code:
    from src.config import get_settings
    settings = get_settings()
    settings.apify_api_token
"""

from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Gemini. Accept either GOOGLE_API_KEY or GEMINI_API_KEY from the environment.
    google_api_key: str = Field(default="", validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"))
    gemini_model: str = "gemini-3.8-flash"
    llm_temperature: float = 0.2

    # Apify
    apify_api_token: str = ""
    linkedin_actor_id: str = "memo23/linkedin-jobs-scraper"

    # Search defaults
    default_location: str = "Pakistan"
    max_jobs_per_site: int = 15
    max_keywords: int = 3  # how many LLM keywords we actually search with (each costs Apify credits)

    # Used by the Streamlit UI to reach the FastAPI backend
    api_base_url: str = "http://localhost:8000"


@lru_cache
def get_settings() -> Settings:
    """Create Settings once and reuse it (lru_cache makes this a singleton)."""
    return Settings()
