from datetime import datetime

from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.models.account import utc_now


class Post(SQLModel, table=True):
    __tablename__ = "posts"
    __table_args__ = (
        CheckConstraint("rating BETWEEN 0 AND 10", name="ck_posts_rating"),
        Index("ix_posts_feed_order", "created_at", "id"),
        {"sqlite_autoincrement": True},
    )

    id: int | None = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="users.id")
    title: str
    body: str
    rating: float | None = None
    image_url: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class Comment(SQLModel, table=True):
    __tablename__ = "comments"
    __table_args__ = (Index("ix_comments_post_order", "post_id", "id"), {"sqlite_autoincrement": True})

    id: int | None = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="posts.id", ondelete="CASCADE")
    author_id: int = Field(foreign_key="users.id")
    parent_id: int | None = Field(default=None, foreign_key="comments.id", ondelete="CASCADE")
    body: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class CommentLike(SQLModel, table=True):
    __tablename__ = "comment_likes"

    comment_id: int = Field(primary_key=True, foreign_key="comments.id", ondelete="CASCADE")
    user_id: int = Field(primary_key=True, foreign_key="users.id")


class Like(SQLModel, table=True):
    __tablename__ = "likes"

    post_id: int = Field(primary_key=True, foreign_key="posts.id", ondelete="CASCADE")
    user_id: int = Field(primary_key=True, foreign_key="users.id")
    created_at: datetime = Field(default_factory=utc_now)


class Friendship(SQLModel, table=True):
    __tablename__ = "friendships"
    __table_args__ = (
        UniqueConstraint("lower_user_id", "higher_user_id", name="uq_friendships_pair"),
        CheckConstraint(
            "lower_user_id < higher_user_id AND "
            "((lower_user_id = requester_id AND higher_user_id = recipient_id) OR "
            "(lower_user_id = recipient_id AND higher_user_id = requester_id))",
            name="ck_friendships_pair",
        ),
        CheckConstraint("status IN ('pending', 'accepted')", name="ck_friendships_status"),
        {"sqlite_autoincrement": True},
    )

    id: int | None = Field(default=None, primary_key=True)
    requester_id: int = Field(foreign_key="users.id", index=True)
    recipient_id: int = Field(foreign_key="users.id", index=True)
    lower_user_id: int
    higher_user_id: int
    status: str = "pending"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
