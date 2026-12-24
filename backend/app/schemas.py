from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import (
    AfterValidator, BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints,
    field_validator, model_validator,
)


Username = Annotated[str, StringConstraints(
    strip_whitespace=True, to_lower=True, min_length=3, max_length=32,
    pattern=r"^[A-Za-z0-9_.]+$",
)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
ProfileText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
ImageLocation = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2048)]
Rating = Annotated[float, Field(ge=0, le=10)]


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


Timestamp = Annotated[datetime, AfterValidator(as_utc)]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Signup(InputModel):
    full_name: Name
    username: Username
    email: EmailStr
    password: Annotated[SecretStr, Field(min_length=12, max_length=128)]


class Login(InputModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=100)]
    password: Annotated[SecretStr, Field(max_length=128)]


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class PatchModel(InputModel):
    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        return self


class ProfileUpdate(PatchModel):
    username: Username | None = None
    full_name: Name | None = None
    bio: ProfileText | None = None
    about: ProfileText | None = None
    interests: ProfileText | None = None

    @field_validator("username", "full_name")
    @classmethod
    def require_value(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class Author(BaseModel):
    id: int
    username: str
    full_name: str
    avatar_url: str | None


class Member(Author):
    bio: str | None
    about: str | None
    interests: str | None


class Account(Member):
    email: EmailStr
    created_at: Timestamp


class RelationshipSummary(BaseModel):
    id: int
    state: Literal["outgoing_pending", "incoming_pending", "friends"]


class MemberProfile(Member):
    relationship: RelationshipSummary | None


class PostCreate(InputModel):
    title: Title
    body: Body
    rating: Rating | None = None
    image_url: ImageLocation | None = None


class PostUpdate(PatchModel):
    title: Title | None = None
    body: Body | None = None
    rating: Rating | None = None
    image_url: ImageLocation | None = None

    @field_validator("title", "body")
    @classmethod
    def require_value(cls, value):
        if value is None:
            raise ValueError("This field cannot be null")
        return value


class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    body: str
    rating: float | None
    image_url: str | None
    created_at: Timestamp
    updated_at: Timestamp


class FeedPost(PostRead):
    author: Author
    like_count: int
    comment_count: int
    liked_by_me: bool


class CommentInput(InputModel):
    body: Body


class CommentCreate(CommentInput):
    parent_id: Annotated[int, Field(gt=0, le=2**63 - 1)] | None = None


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    post_id: int
    parent_id: int | None
    body: str
    created_at: Timestamp
    updated_at: Timestamp


class PostComment(CommentRead):
    author: Author
    like_count: int
    liked_by_me: bool


class LikeRead(BaseModel):
    liked_by_me: bool
    like_count: int


class FriendRequest(InputModel):
    recipient_id: Annotated[int, Field(gt=0, le=2**63 - 1)]


class FriendAccept(InputModel):
    status: Literal["accepted"]


class FriendshipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    requester_id: int
    recipient_id: int
    status: Literal["pending", "accepted"]
    created_at: Timestamp
    updated_at: Timestamp


class Page[T](BaseModel):
    items: list[T]
    limit: int
    offset: int
