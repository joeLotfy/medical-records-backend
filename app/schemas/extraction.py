from typing import Literal
from pydantic import BaseModel

class ExtractRequest(BaseModel):
    mimeType: Literal[
        "image/jpeg", "image/png", "image/webp",
        "image/heic", "image/heif", "application/pdf",
    ]
    base64: str


class ExtractedContent(BaseModel):
    documentType: str
    date: str
    provider: str
    language: str
    fullText: str