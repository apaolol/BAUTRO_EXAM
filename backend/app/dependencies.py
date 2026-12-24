from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Path, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from app.database import engine
from app.models import User
from app.security import token_user_id, unauthorized


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


Db = Annotated[Session, Depends(get_session)]
bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=2**63 - 1)]
ResourceId = Annotated[int, Path(gt=0, le=2**63 - 1)]


def get_current_user(
    session: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User:
    if credentials is None:
        raise unauthorized()
    user = session.get(User, token_user_id(credentials.credentials))
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_owner(owner_id: int, user: User) -> None:
    if owner_id != user.id:
        raise HTTPException(403, "You do not have permission to change this record")
