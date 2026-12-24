"""Populate a disposable development database with synthetic examples."""
import os

from sqlmodel import Session, select

from app.database import engine
from app.models import Comment, Friendship, Like, Post, Profile, User
from app.schemas import Signup
from app.security import hash_password


ACCOUNTS = (
    ("demo.reader", "Demo Reader", "/assets/profile.jpg"),
    ("demo.reviewer", "Demo Reviewer", "/assets/luna.jpg"),
    ("demo.listener", "Demo Listener", "/assets/profile.jpg"),
)
REVIEWS = (
    ("A Fever You Can't Sweat Out", "Dramatic, catchy, and iconic.", 9.5, "afycso.jpg"),
    ("Heavy Metal", "Weird, emotional, and unpredictable.", 9, "heavy-metal.jpg"),
    ("You're Gonna Miss It All", "The lyrics are raw and memorable.", 9.3, "mobo.jpg"),
    ("Floral Green", "Heavy guitars and dreamy sounds.", 10, "floral-green.jpg"),
)


def seed(password: str) -> bool:
    with Session(engine) as session, session.begin():
        usernames = [username for username, _, _ in ACCOUNTS]
        emails = [username + "@example.com" for username in usernames]
        existing = session.exec(select(User.id).where(
            User.username.in_(usernames) | User.email.in_(emails),
        )).first()
        if existing is not None:
            return False

        people = []
        for username, full_name, avatar_url in ACCOUNTS:
            account = Signup(full_name=full_name, username=username, email=username + "@example.com", password=password)
            user = User(username=account.username, email=str(account.email), password_hash=hash_password(password))
            session.add(user)
            session.flush()
            session.add(Profile(
                user_id=user.id, full_name=account.full_name, avatar_url=avatar_url,
                bio="Here to talk about records.", interests="Music and album artwork",
            ))
            people.append(user.id)

        reader, reviewer, listener = people
        posts = []
        for title, body, rating, image in reversed(REVIEWS):
            post = Post(author_id=reviewer, title=title, body=body, rating=rating, image_url="/assets/" + image)
            session.add(post)
            session.flush()
            posts.append(post.id)

        session.add(Comment(author_id=listener, post_id=posts[-1], body="Adding this to my listening list."))
        session.add(Like(user_id=listener, post_id=posts[-1]))
        session.add(Friendship(
            requester_id=listener, recipient_id=reader, lower_user_id=reader,
            higher_user_id=listener, status="pending",
        ))
        session.add(Friendship(
            requester_id=reviewer, recipient_id=listener, lower_user_id=reviewer,
            higher_user_id=listener, status="accepted",
        ))
        return True


if __name__ == "__main__":
    password = os.getenv("BAUTROBOOK_SEED_PASSWORD", "")
    if not 12 <= len(password) <= 128:
        raise SystemExit("Set BAUTROBOOK_SEED_PASSWORD to a temporary password of 12 to 128 characters.")
    if seed(password):
        print("Created demo.reader, demo.reviewer and demo.listener.")
    else:
        print("Demo account already exists. The database was left as-is.")
