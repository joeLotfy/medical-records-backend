import base64
import binascii
import logging

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import AuthUser, get_current_user
from app.providers import get_extraction_provider
from app.providers.base import ExtractionProvider
from app.schemas.extraction import ExtractedContent, ExtractRequest

logger = logging.getLogger("uvicorn.error")

router = APIRouter()


@router.post("/extract", response_model=ExtractedContent)
async def extract(
    req: ExtractRequest,
    # FastAPI runs these two BEFORE our code. If the user isn't signed in,
    # the request is rejected with 401 and we never get here.
    user: AuthUser = Depends(get_current_user),
    provider: ExtractionProvider = Depends(get_extraction_provider),
):
    # The AI wants raw bytes, not base64 text, so decode first.
    try:
        data = base64.b64decode(req.base64)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="base64 is not valid")

    try:
        logger.info("Extraction requested by user %s", user.uid)
        return await provider.extract(req.mimeType, data)
    except Exception:
        # Full error goes to your logs, the app only gets a generic message.
        logger.exception("Extraction failed")
        raise HTTPException(status_code=500, detail="extraction_failed")