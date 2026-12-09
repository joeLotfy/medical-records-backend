import asyncio
import logging
import random

from google import genai
from google.genai import types
from google.genai.errors import APIError

from app.schemas.extraction import ExtractedContent

logger = logging.getLogger("uvicorn.error")

#models to try
MODELS = ["gemini-3.6-flash", "gemini-3.5-flash-lite"]



RETRYABLE_ERROR_STATUS = {429,500,503,504}
MAX_ATTEMPTS = 3;     #per model

PROMPT = (
    "Extract ALL text from this document exactly as written. "
    "Also identify the document type, date, and any doctor or facility named. "
    "If a field is not present, use an empty string."
)

class GeminiProvider:
    def __init__(self, api_key: str):
        self._client = genai.Client(api_key=api_key)

    async def extract(self, mime_type: str, data: bytes) -> ExtractedContent:
        last_error: Exception | None = None

        for model in MODELS:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                try:
                    response = await self._client.aio.models.generate_content(
                        model=model,
                        contents=[
                            types.Part.from_bytes(data=data, mime_type=mime_type),
                            PROMPT,
                        ],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ExtractedContent,
                        ),
                    )
                    return ExtractedContent.model_validate_json(response.text)

                except APIError as e:
                    last_error = e


                    if e.code not in RETRYABLE_ERROR_STATUS:
                        raise

                    logger.warning("%s attempt %d failed with %s", model, attempt, e.code)

                    if attempt < MAX_ATTEMPTS:
                        await asyncio.sleep(2 ** (attempt - 1) + random.random() * 0.5)


            logger.warning("Giving up on %s, trying the next model if any", model)

        raise last_error        #every model and attempt failed