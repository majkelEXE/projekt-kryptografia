"""User listing."""

from fastapi import APIRouter

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import UserOut
from server.app.security import CurrentUser

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(user: CurrentUser, db: DbSession) -> list[UserOut]:
    """List all accounts that can be invited to a group."""
    not_implemented()
