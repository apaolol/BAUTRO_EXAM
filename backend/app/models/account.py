from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True)
    email: str = Field(unique=True)
    password_hash: str
    created_at: datetime = Field(default_factory=utc_now)


class Profile(SQLModel, table=True):
    __tablename__ = "profiles"

    user_id: int = Field(primary_key=True, foreign_key="users.id", ondelete="CASCADE")
    full_name: str
    bio: str | None = None
    about: str | None = None
    interests: str | None = None
    avatar_url: str | None = None
