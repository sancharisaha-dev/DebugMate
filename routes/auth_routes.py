"""Register, login, current user."""
import bcrypt
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from jwt_handler import current_user, token_for
from models import User
from responses import AppError, ok, to_dict
from schemas import Login, Register


router = APIRouter(prefix="/api")


@router.post("/auth/register", status_code=201)
def register(body: Register, db: Session = Depends(get_db)):
    user = User(name=body.name, email=body.email,
                password_hash=bcrypt.hashpw(body.password.encode(), bcrypt.gensalt(12)).decode())
    db.add(user)
    try:
        db.commit()  # the unique index also covers two simultaneous signups
    except IntegrityError:
        raise AppError(409, "EMAIL_ALREADY_EXISTS", "Email is already registered")
    return ok({"user": to_dict(user), "accessToken": token_for(user)},
              "User registered successfully", 201)


@router.post("/auth/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email))
    password = body.password.encode()
    if not user or len(password) > 72 or not bcrypt.checkpw(password, user.password_hash.encode()):
        raise AppError(401, "INVALID_CREDENTIALS", "Invalid credentials")
    return ok({"user": to_dict(user), "accessToken": token_for(user)}, "Logged in successfully")


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return ok({"user": to_dict(user)})
