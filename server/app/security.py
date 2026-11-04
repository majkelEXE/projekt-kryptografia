"""Password hashing and authentication helpers."""

from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from server.app.database import DbSession
from server.app.models import User
from server.app.placeholders import not_implemented

_hasher = PasswordHasher()
_bearer = HTTPBearer()


def hash_password(password: str) -> str:
    """Return an Argon2id hash of the password."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Return False for a wrong password or a malformed hash."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
    db: DbSession,
) -> User:
    """Return the user identified by the bearer JWT."""
    not_implemented()


CurrentUser = Annotated[User, Depends(current_user)]
