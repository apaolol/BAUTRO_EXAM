from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.dependencies import CurrentUser, Db, Limit, Offset, ResourceId, require_owner
from app.models import Comment, Like, Post, Profile, User
from app.models.account import utc_now
from app.routers.users import author_fields
from app.schemas import FeedPost, LikeRead, Page, PostCreate, PostRead, PostUpdate

router = APIRouter(prefix="/posts", tags=["posts"])


def find_post(session: Session, post_id: int) -> Post:
    post = session.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "Post not found")
    return post


def feed_query(user_id: int):
    like_count = select(func.count()).where(Like.post_id == Post.id).scalar_subquery()
    comment_count = select(func.count()).where(Comment.post_id == Post.id).scalar_subquery()
    liked = select(Like.post_id).where(
        Like.post_id == Post.id, Like.user_id == user_id,
    ).exists()
    return (
        select(Post, User, Profile, like_count, comment_count, liked)
        .join(User, User.id == Post.author_id)
        .join(Profile, Profile.user_id == User.id)
    )


def feed_post(row) -> FeedPost:
    post, user, profile, likes, comments, liked = row
    return FeedPost(
        **PostRead.model_validate(post).model_dump(),
        author=author_fields(user, profile),
        like_count=likes, comment_count=comments, liked_by_me=liked,
    )


def read_feed_post(session: Session, post_id: int, user_id: int) -> FeedPost:
    row = session.exec(feed_query(user_id).where(Post.id == post_id)).one_or_none()
    if row is None:
        raise HTTPException(404, "Post not found")
    return feed_post(row)


@router.get("", response_model=Page[FeedPost])
def feed(session: Db, user: CurrentUser, limit: Limit = 20, offset: Offset = 0):
    query = feed_query(user.id).order_by(Post.created_at.desc(), Post.id.desc())
    rows = session.exec(query.offset(offset).limit(limit))
    return Page(items=[feed_post(row) for row in rows], limit=limit, offset=offset)


@router.get("/{post_id}", response_model=FeedPost)
def read_post(post_id: ResourceId, session: Db, user: CurrentUser):
    return read_feed_post(session, post_id, user.id)


@router.post("", status_code=201, response_model=FeedPost)
def create_post(payload: PostCreate, session: Db, user: CurrentUser):
    post = Post(**payload.model_dump(), author_id=user.id)
    session.add(post)
    session.flush()
    post_id = post.id
    session.commit()
    return read_feed_post(session, post_id, user.id)


@router.patch("/{post_id}", response_model=FeedPost)
def edit_post(post_id: ResourceId, payload: PostUpdate, session: Db, user: CurrentUser):
    post = find_post(session, post_id)
    require_owner(post.author_id, user)
    post.sqlmodel_update(payload.model_dump(exclude_unset=True))
    post.updated_at = utc_now()
    session.commit()
    return read_feed_post(session, post_id, user.id)


@router.delete("/{post_id}", status_code=204)
def delete_post(post_id: ResourceId, session: Db, user: CurrentUser):
    post = find_post(session, post_id)
    require_owner(post.author_id, user)
    session.delete(post)
    session.commit()


def like_result(session: Session, post_id: int, user_id: int) -> LikeRead:
    post = read_feed_post(session, post_id, user_id)
    return LikeRead(liked_by_me=post.liked_by_me, like_count=post.like_count)


@router.put("/{post_id}/like", response_model=LikeRead)
def like_post(post_id: ResourceId, session: Db, user: CurrentUser):
    find_post(session, post_id)
    statement = (
        insert(Like)
        .values(post_id=post_id, user_id=user.id, created_at=utc_now())
        .on_conflict_do_nothing(index_elements=["post_id", "user_id"])
    )
    try:
        session.exec(statement)
        session.commit()
    except IntegrityError:
        session.rollback()
        find_post(session, post_id)
        raise
    return like_result(session, post_id, user.id)


@router.delete("/{post_id}/like", response_model=LikeRead)
def unlike_post(post_id: ResourceId, session: Db, user: CurrentUser):
    find_post(session, post_id)
    statement = delete(Like).where(Like.post_id == post_id, Like.user_id == user.id)
    session.exec(statement)
    session.commit()
    return like_result(session, post_id, user.id)
