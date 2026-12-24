from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.dependencies import CurrentUser, Db, ResourceId
from app.models import Friendship, Profile, User
from app.schemas import Account, MemberProfile, ProfileUpdate, RelationshipSummary, Signup
from app.security import hash_password

router = APIRouter(prefix="/users", tags=["users"])


def author_fields(user: User, profile: Profile) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": profile.full_name,
        "avatar_url": profile.avatar_url,
    }


def member_fields(user: User, profile: Profile) -> dict:
    return {
        **author_fields(user, profile),
        "bio": profile.bio,
        "about": profile.about,
        "interests": profile.interests,
    }


def account(user: User, profile: Profile) -> Account:
    return Account(**member_fields(user, profile), email=user.email, created_at=user.created_at)


def get_profile(session: Session, user_id: int) -> Profile:
    profile = session.get(Profile, user_id)
    if profile is None:
        raise HTTPException(404, "Profile not found")
    return profile


@router.post("", response_model=Account, status_code=201)
def signup(payload: Signup, session: Db):
    user = User(
        username=payload.username, email=payload.email.lower(),
        password_hash=hash_password(payload.password.get_secret_value()),
    )
    try:
        session.add(user)
        session.flush()
        profile = Profile(user_id=user.id, full_name=payload.full_name)
        session.add(profile)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Username or email is already in use") from None
    return account(user, profile)


@router.get("/me", response_model=Account)
def read_self(session: Db, user: CurrentUser):
    return account(user, get_profile(session, user.id))


@router.patch("/me", response_model=Account)
def edit_self(payload: ProfileUpdate, session: Db, user: CurrentUser):
    profile = get_profile(session, user.id)
    changes = payload.model_dump(exclude_unset=True)
    if "username" in changes:
        user.username = changes.pop("username")
    profile.sqlmodel_update(changes)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Username is already in use") from None
    return account(user, profile)


@router.get("/{user_id}", response_model=MemberProfile)
def read_member(user_id: ResourceId, session: Db, viewer: CurrentUser):
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "Profile not found")
    profile = get_profile(session, user_id)
    lower, higher = sorted((user_id, viewer.id))
    query = select(Friendship).where(
        Friendship.lower_user_id == lower, Friendship.higher_user_id == higher,
    )
    friendship = session.exec(query).one_or_none()
    relationship = None
    if friendship is not None:
        state = "friends"
        if friendship.status == "pending":
            state = "outgoing_pending" if friendship.requester_id == viewer.id else "incoming_pending"
        relationship = RelationshipSummary(id=friendship.id, state=state)
    return MemberProfile(**member_fields(user, profile), relationship=relationship)
