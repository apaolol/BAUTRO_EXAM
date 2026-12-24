from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.dependencies import CurrentUser, Db, Limit, Offset, ResourceId, require_owner
from app.models import Comment, Profile, User
from app.models.account import utc_now
from app.models.social import CommentLike
from app.routers.posts import find_post
from app.routers.users import author_fields
from app.schemas import CommentCreate, CommentInput, CommentRead, LikeRead, Page, PostComment

router = APIRouter(tags=["comments"])


def find_comment(session: Session, comment_id: int) -> Comment:
    comment = session.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(404, "Comment not found")
    return comment


def comment_response(row) -> PostComment:
    comment, author, profile, like_count, liked_by_me = row
    return PostComment(
        **CommentRead.model_validate(comment).model_dump(),
        author=author_fields(author, profile),
        like_count=like_count,
        liked_by_me=liked_by_me,
    )


def comment_query(user_id: int):
    like_count = select(func.count()).where(CommentLike.comment_id == Comment.id).scalar_subquery()
    liked = select(CommentLike.comment_id).where(
        CommentLike.comment_id == Comment.id,
        CommentLike.user_id == user_id,
    ).exists()
    return (
        select(Comment, User, Profile, like_count, liked)
        .join(User, User.id == Comment.author_id)
        .join(Profile, Profile.user_id == User.id)
    )


def read_comment(session: Session, comment_id: int, user_id: int) -> PostComment:
    query = comment_query(user_id).where(Comment.id == comment_id)
    row = session.exec(query).one_or_none()
    if row is None:
        raise HTTPException(404, "Comment not found")
    return comment_response(row)


@router.get("/posts/{post_id}/comments", response_model=Page[PostComment])
def list_comments(post_id: ResourceId, session: Db, user: CurrentUser, limit: Limit = 20, offset: Offset = 0):
    find_post(session, post_id)
    query = (
        comment_query(user.id)
        .where(Comment.post_id == post_id)
        .order_by(Comment.id).offset(offset).limit(limit)
    )
    rows = session.exec(query)
    return Page(items=[comment_response(row) for row in rows], limit=limit, offset=offset)


@router.post("/posts/{post_id}/comments", response_model=PostComment, status_code=201)
def create_comment(post_id: ResourceId, payload: CommentCreate, session: Db, user: CurrentUser):
    find_post(session, post_id)
    if payload.parent_id is not None:
        parent = find_comment(session, payload.parent_id)
        if parent.post_id != post_id:
            raise HTTPException(422, "Reply must belong to the same post")
    comment = Comment(post_id=post_id, author_id=user.id, body=payload.body, parent_id=payload.parent_id)
    session.add(comment)
    try:
        session.flush()
        comment_id = comment.id
        session.commit()
    except IntegrityError:
        session.rollback()
        find_post(session, post_id)
        if payload.parent_id is not None:
            find_comment(session, payload.parent_id)
        raise
    return read_comment(session, comment_id, user.id)


@router.patch("/comments/{comment_id}", response_model=PostComment)
def edit_comment(comment_id: ResourceId, payload: CommentInput, session: Db, user: CurrentUser):
    comment = find_comment(session, comment_id)
    require_owner(comment.author_id, user)
    comment.body = payload.body
    comment.updated_at = utc_now()
    session.commit()
    return read_comment(session, comment_id, user.id)


@router.delete("/comments/{comment_id}", status_code=204)
def delete_comment(comment_id: ResourceId, session: Db, user: CurrentUser):
    comment = find_comment(session, comment_id)
    require_owner(comment.author_id, user)
    session.delete(comment)
    session.commit()


def comment_likes(session: Session, comment_id: int, user_id: int) -> LikeRead:
    count = session.exec(select(func.count()).where(CommentLike.comment_id == comment_id)).one()
    return LikeRead(like_count=count, liked_by_me=session.get(CommentLike, (comment_id, user_id)) is not None)


@router.put("/comments/{comment_id}/like", response_model=LikeRead)
def like_comment(comment_id: ResourceId, session: Db, user: CurrentUser):
    find_comment(session, comment_id)
    statement = (
        insert(CommentLike)
        .values(comment_id=comment_id, user_id=user.id)
        .on_conflict_do_nothing()
    )
    try:
        session.exec(statement)
        session.commit()
    except IntegrityError:
        session.rollback()
        find_comment(session, comment_id)
        raise
    return comment_likes(session, comment_id, user.id)


@router.delete("/comments/{comment_id}/like", response_model=LikeRead)
def unlike_comment(comment_id: ResourceId, session: Db, user: CurrentUser):
    find_comment(session, comment_id)
    statement = delete(CommentLike).where(
        CommentLike.comment_id == comment_id, CommentLike.user_id == user.id,
    )
    session.exec(statement)
    session.commit()
    return comment_likes(session, comment_id, user.id)
