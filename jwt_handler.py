"""JWT creation and verification. (Not named jwt.py: that would hide the PyJWT library.)"""
from datetime import timedelta

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from config import JWT_MINUTES, JWT_SECRET
from database import get_db
from models import User, now
from responses import AppError


bearer = HTTPBearer(auto_error=False)


def token_for(user: User) -> str:
    claims = {"sub": user.id, "exp": now() + timedelta(minutes=JWT_MINUTES)}
    return jwt.encode(claims, JWT_SECRET, algorithm="HS256")


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    if not creds:
        raise AppError(401, "UNAUTHORIZED", "Authentication token is required")
    try:
        # pinning algorithms blocks forged tokens that pick their own algorithm
        claims = jwt.decode(creds.credentials, JWT_SECRET, algorithms=["HS256"],
                            options={"require": ["sub", "exp"]})
    except jwt.PyJWTError:
        raise AppError(401, "UNAUTHORIZED", "Invalid or expired authentication token")
    user = db.get(User, claims["sub"])
    if not user:
        raise AppError(401, "UNAUTHORIZED", "User no longer exists")
    return user
