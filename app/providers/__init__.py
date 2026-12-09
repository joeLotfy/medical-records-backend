from functools import lru_cache

from app.core.config import settings
from app.providers.base import ExtractionProvider
from app.providers.gemini import GeminiProvider


@lru_cache
def get_extraction_provider() -> ExtractionProvider:
    return GeminiProvider(api_key=settings.gemini_api_key)