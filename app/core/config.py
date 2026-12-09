import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Reads .env into environment variables when running locally.
# On Cloud Run there's no .env file, so this does nothing and the variables
# you set on the service are used instead
load_dotenv()


@dataclass(frozen=True)  # frozen = values can't be changed after startup
class Settings:
    gemini_api_key: str
    firebase_project_id: str


# os.environ[...] with square brackets crashes at startup if a variable is
# missing, which is what we want: fail immediately, not on the first request
settings = Settings(
    gemini_api_key=os.environ["GEMINI_API_KEY"],
    firebase_project_id=os.environ["FIREBASE_PROJECT_ID"],
)