import datetime as dt
import os
import secrets

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import User

# Set SECRET_KEY when you deploy. Without it, a restart logs everyone out.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


class SignupIn(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def not_too_long(cls, value: str) -> str:
        if len(value.encode()) > 72:  # bcrypt's limit
            raise ValueError("Password is too long")
        return value


def get_db():
    with SessionLocal() as db:
        yield db


@router.post("/signup", status_code=201)
def signup(data: SignupIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(400, "Email already registered")
    hashed = bcrypt.hashpw(data.password.encode(), bcrypt.gensalt()).decode()
    db.add(User(email=email, password_hash=hashed))
    db.commit()
    return {"message": "Account created"}


@router.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    try:
        ok = user is not None and bcrypt.checkpw(form.password.encode(), user.password_hash.encode())
    except ValueError:  # invalid stored hash or over-long password
        ok = False
    if not ok:
        raise HTTPException(401, "Wrong email or password")
    expires = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)
    token = jwt.encode({"sub": str(user.id), "exp": expires}, SECRET_KEY, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


def get_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, "Please log in again", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise error
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise error
    return user
