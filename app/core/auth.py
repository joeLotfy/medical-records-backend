import logging

import firebase_admin
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")

# Starts the Firebase Admin SDK once, the first time this file is imported
firebase_admin.initialize_app(options={"projectId": settings.firebase_project_id})

# Reads the "Authorization: Bearer <token>" header
# auto_error=False lets me return my own error message instead of the default
bearer_scheme = HTTPBearer(auto_error=False)


class AuthUser(BaseModel):
    uid: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthUser:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="missing_token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        # Checks the signature, expiry, and that the token belongs to my Firebase project
        #  Returns it's contents if valid
        decoded = firebase_auth.verify_id_token(credentials.credentials)
    except Exception:
        logger.warning("Rejected an invalid or expired token")
        raise HTTPException(
            status_code=401,
            detail="invalid_token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return AuthUser(uid=decoded["uid"])