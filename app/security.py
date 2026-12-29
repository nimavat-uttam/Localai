from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    data = password.encode()
    return len(data) <= 72 and bcrypt.checkpw(data, hashed.encode())


def create_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.token_minutes)
    return jwt.encode({"sub": str(user_id), "exp": exp}, settings.secret_key, "HS256")


def current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    error = HTTPException(401, "Invalid or expired token", {"WWW-Authenticate": "Bearer"})
    try:
        claims = jwt.decode(token, settings.secret_key, ["HS256"], options={"require": ["exp", "sub"]})
        user = db.get(User, int(claims["sub"]))
    except (jwt.PyJWTError, ValueError):
        raise error
    if not user:
        raise error
    return user


def owned(db: Session, model, item_id: int, user: User):
    """Fetch a row only if it belongs to the user. 404 hides other users' ids."""
    item = db.get(model, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, f"{model.__name__} not found")
    return item
