"""Predefined user accounts created on first startup."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.app.config import settings
from server.app.models import Role, User
from server.app.security import hash_password

SEED_USERS: tuple[tuple[str, Role], ...] = (
    ("admin", Role.ADMIN),
    ("maciej", Role.USER),
    ("piotr", Role.USER),
    ("mateusz", Role.USER),
    ("michal", Role.USER),
)


def seed_users(db: Session) -> None:
    """Create the predefined accounts when the users table is empty."""
    if db.scalar(select(User.id).limit(1)) is not None:
        return

    db.add_all(
        User(
            username=username,
            password_hash=hash_password(settings.seed_password),
            role=role,
        )
        for username, role in SEED_USERS
    )
    db.commit()
