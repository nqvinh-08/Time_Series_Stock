import os
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import HTTPException


def _get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise HTTPException(status_code=500, detail="JWT_SECRET is not configured")
    return secret


def create_access_token(username: str, expires_hours: int = 1) -> str:
    """Create a signed HS256 JWT token for the authenticated user."""
    payload = {
        "username": username,
        "exp": datetime.now(timezone.utc) + timedelta(hours=expires_hours),
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm="HS256")


def verify_jwt_header(authorization: str | None) -> str:
    """Validate 'Bearer <token>' Authorization header and return the username."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    token = authorization[len("Bearer "):].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token")

    try:
        payload = jwt.decode(token, _get_jwt_secret(), algorithms=["HS256"])
        username = payload.get("username")
        if not username:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        return username
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc
