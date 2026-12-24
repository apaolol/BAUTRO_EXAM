from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import or_, update
from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, select

from app.dependencies import CurrentUser, Db, Limit, Offset, ResourceId
from app.models import Friendship, User
from app.models.account import utc_now
from app.schemas import FriendAccept, FriendRequest, FriendshipRead, Page

router = APIRouter(prefix="/friendships", tags=["friendships"])


def find_relationship(session: Session, friendship_id: int, user_id: int) -> Friendship:
    relationship = session.get(Friendship, friendship_id)
    if relationship is None or user_id not in (relationship.requester_id, relationship.recipient_id):
        raise HTTPException(404, "Friendship not found")
    return relationship


@router.get("", response_model=Page[FriendshipRead])
def list_relationships(session: Db, user: CurrentUser, limit: Limit = 20, offset: Offset = 0):
    query = (
        select(Friendship)
        .where(or_(Friendship.requester_id == user.id, Friendship.recipient_id == user.id))
        .order_by(Friendship.id.desc()).offset(offset).limit(limit)
    )
    rows = session.exec(query)
    return Page(items=[FriendshipRead.model_validate(row) for row in rows], limit=limit, offset=offset)


@router.post("", response_model=FriendshipRead, status_code=201, responses={200: {"model": FriendshipRead}})
def send_request(payload: FriendRequest, response: Response, session: Db, user: CurrentUser):
    recipient = payload.recipient_id
    if recipient == user.id:
        raise HTTPException(422, "You cannot send a friend request to yourself")
    if session.get(User, recipient) is None:
        raise HTTPException(404, "Recipient not found")
    lower, higher = sorted((user.id, recipient))
    now = utc_now()
    statement = (
        insert(Friendship)
        .values(
            requester_id=user.id, recipient_id=recipient, lower_user_id=lower, higher_user_id=higher,
            status="pending", created_at=now, updated_at=now,
        )
        .on_conflict_do_nothing(index_elements=["lower_user_id", "higher_user_id"])
        .returning(Friendship)
    )
    relationship = session.exec(statement).scalar_one_or_none()
    if relationship is None:
        query = select(Friendship).where(
            Friendship.lower_user_id == lower, Friendship.higher_user_id == higher,
        )
        relationship = session.exec(query).one()
        if relationship.status != "pending" or relationship.requester_id != user.id:
            raise HTTPException(409, "A relationship already exists")
        response.status_code = 200
    result = FriendshipRead.model_validate(relationship)
    session.commit()
    return result


@router.patch("/{friendship_id}", response_model=FriendshipRead)
def accept_request(friendship_id: ResourceId, payload: FriendAccept, session: Db, user: CurrentUser):
    relationship = find_relationship(session, friendship_id, user.id)
    if relationship.recipient_id != user.id:
        raise HTTPException(403, "Only the recipient can accept the request")
    statement = (
        update(Friendship)
        .where(Friendship.id == friendship_id, Friendship.status == "pending")
        .values(status=payload.status, updated_at=utc_now())
        .returning(Friendship.id)
    )
    changed_id = session.exec(statement).scalar_one_or_none()
    if changed_id is None:
        raise HTTPException(409, "The request is no longer pending")
    session.refresh(relationship)
    result = FriendshipRead.model_validate(relationship)
    session.commit()
    return result


@router.delete("/{friendship_id}", status_code=204)
def remove_relationship(friendship_id: ResourceId, session: Db, user: CurrentUser):
    relationship = find_relationship(session, friendship_id, user.id)
    session.delete(relationship)
    session.commit()
