"""Predefined user accounts created on first startup."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from server.app.core.config import settings
from server.app.models import User
from server.app.core.security import hash_password

SEED_USERNAMES: tuple[str, ...] = ("maciej", "piotr", "mateusz", "michal")


def seed_users(db: Session) -> None:
    """Create the predefined accounts when the users table is empty."""
    if db.scalar(select(User.id).limit(1)) is not None:
        return

    db.add_all(
        User(username=username, password_hash=hash_password(settings.seed_password))
        for username in SEED_USERNAMES
    )
    db.commit()
