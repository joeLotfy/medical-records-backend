import asyncio, base64, binascii, logging, os, random
from typing import Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel

#read env when local
load_dotenv()

#
logger = logging.getLogger("uvicorn.error")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
APP_API_KEY = os.environ.get("APP_API_KEY")

#settings

MODELS = ["gemini-3.6-flash", "gemini-3.5-flash-lite"]


RETRYABLE_ERROR_STATUS = [429,500,503,504]
MAX_ATTEMPTS = 3;     #per model


PROMPT = (
    "Extract ALL text from this document exactly as written. "
    "Also identify the document type, date, and any doctor or facility named. "
    "If a field is not present, use an empty string."
)


#pydantic models describe the data we accept and return. fastapi uses them to validate requests automatically
#a wrong shape gets 422 error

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


#auth
def check_api_key(x_api_key: str | None = Header(default=None)):
    #temp temp temp
    if APP_API_KEY and x_api_key != APP_API_KEY:
        raise HTTPException(status_code=401, detail="unauthorized")
    



#ai call with retries
async def generate_with_retry(mime_type:str, data:bytes) -> ExtractedContent:
    last_error: Exception | None = None

    for model in MODELS:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await client.aio.models.generate_content(
                    model = model,
                    contents=[
                        types.Part.from_bytes( data = data, mime_type = mime_type),
                        PROMPT,
                    ],
                    config=types.GenerateContentConfig(
                        #force gem to answer with my json model
                        response_mime_type="application/json",
                        response_schema=ExtractedContent,
                    ),
                )
                logger.log("%s model successeded on %d attempt", model, attempt)
                #turn response json into ExtractedContent obj
                return ExtractedContent.model_validate_json(response.text)

            except APIError as e:
                last_error = e

                if e.code not in RETRYABLE_ERROR_STATUS:
                    raise
                logger.warning("%s attempt %d failed with %s", model, attempt, e.code)

                # wait
                if attempt<MAX_ATTEMPTS:
                    await asyncio.sleep(2 ** (attempt - 1) + random.random() * 0.5)

        #all attemots for this model failed, move on
        logger.warning("Giving up on %s, trying next model if any", model)

    #every model failed
    raise last_error



#ROUTES
app = FastAPI()

@app.get("/")
def health():
    return "ok"




@app.post(
    "/extract",
    response_model=ExtractedContent,
    dependencies=[Depends(check_api_key)]
)
async def extract(req: ExtractRequest):
    #fastapi already checked body has valide mimetype and base64
    #gemini wants raw bytes not base64

    try:
        data = base64.b64decode(req.base64)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="base64 is not valide")

    try:
        return await generate_with_retry(req.mimeType, data)
    except Exception:
        logger.exception("Extraction failed")
        raise HTTPException(status_code=500, detail="extraction_failed")
    