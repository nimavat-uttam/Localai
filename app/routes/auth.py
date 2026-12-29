from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session
from .. import schemas as s
from ..database import get_db
from ..models import User
from ..security import create_token, current_user, hash_password, verify_password

router = APIRouter(tags=["Authentication"])


@router.post("/auth/register", response_model=s.UserOut, status_code=201,
             responses={409: {"description": "Email already registered"}})
def register(body: s.Register, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=email, full_name=body.full_name, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    return user


@router.post("/auth/login", response_model=s.Token, responses={401: {"description": "Bad credentials"}})
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """The `username` field takes your email."""
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return s.Token(access_token=create_token(user.id))


@router.get("/users/me", response_model=s.UserOut)
def profile(user: User = Depends(current_user)):
    return user


@router.patch("/users/me", response_model=s.UserOut)
def update_profile(body: s.ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.full_name = body.full_name
    db.commit()
    return user
