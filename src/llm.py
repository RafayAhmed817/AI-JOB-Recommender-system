"""
One place that creates the Gemini chat model.

Every chain imports `get_llm()` from here, so changing the model or provider
later (OpenAI, Claude, Ollama...) is a one-file change.
"""

from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI

from src.config import get_settings


@lru_cache
def get_llm() -> ChatGoogleGenerativeAI:
    settings = get_settings()
    if not settings.google_api_key:
        raise RuntimeError("GOOGLE_API_KEY (or GEMINI_API_KEY) is not set. Add it to your .env file.")

    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=settings.llm_temperature,  # low = more consistent, less "creative" answers
        max_retries=2,
    )
