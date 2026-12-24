from fastapi import APIRouter, Response
from sqlmodel import select

from app.dependencies import Db
from app.models import User
from app.schemas import Login, Token
from app.security import TOKEN_TTL, dummy_hash, issue_token, unauthorized, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=Token)
def login(payload: Login, session: Db, response: Response):
    query = select(User).where(User.username == payload.username)
    user = session.exec(query).one_or_none()
    password_hash = user.password_hash if user is not None else dummy_hash
    verified = verify_password(payload.password.get_secret_value(), password_hash)
    if user is None or not verified:
        raise unauthorized()
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=issue_token(user.id), expires_in=TOKEN_TTL)
