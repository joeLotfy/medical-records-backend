from typing import Protocol
from app.schemas.extraction import ExtractedContent

class ExtractionProvider(Protocol):
    #contract: anything with this method can be used as an AI provider
    async def extract(self, mime_type: str, data: bytes) -> ExtractedContent: ...