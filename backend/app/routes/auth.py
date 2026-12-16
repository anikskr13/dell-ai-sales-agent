from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from ..config import settings
from ..database import get_db, now
from ..models import Customer, User
from ..schemas import Credentials, Registration, Token

router = APIRouter(prefix="/auth")
hasher = PasswordHasher()
bearer = HTTPBearer(auto_error=False)


def issue(user):
    claims = {"sub": str(user.id), "exp": now() + timedelta(hours=8)}
    return Token(
        access_token=jwt.encode(claims, settings.jwt_secret, algorithm="HS256"),
        role=user.role,
    )


def current_user(auth=Depends(bearer), db=Depends(get_db)):
    if auth:
        try:
            data = jwt.decode(
                auth.credentials,
                settings.jwt_secret,
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]},
            )
            user = db.get(User, int(data["sub"]))
            if user:
                return user
        except (jwt.InvalidTokenError, ValueError):
            pass
    raise HTTPException(401, "Please sign in again.")


def admin(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Manager access required.")
    return user


def customer(user=Depends(current_user), db=Depends(get_db)):
    profile = db.scalar(select(Customer).where(Customer.user_id == user.id))
    if not profile:
        raise HTTPException(403, "Customer access required.")
    return profile


@router.post("/register", status_code=201)
def register(body: Registration, db=Depends(get_db)) -> Token:
    user = User(email=body.email, password_hash=hasher.hash(body.password))
    db.add(user)
    try:
        db.flush()
        db.add(Customer(user_id=user.id, name=body.name.strip(), email=body.email))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This email is already registered.")
    return issue(user)


@router.post("/login")
def login(body: Credentials, db=Depends(get_db)) -> Token:
    user = db.scalar(select(User).where(User.email == body.email))
    try:
        if user and hasher.verify(user.password_hash, body.password):
            return issue(user)
    except VerificationError:
        pass
    raise HTTPException(401, "Email or password is incorrect.")
