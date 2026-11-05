"""User listing."""

from fastapi import APIRouter
from sqlalchemy import select

from server.app.core.database import DbSession
from server.app.models import User
from server.app.schemas import UserOut
from server.app.core.security import CurrentUser
from server.app.services.notifications import hub

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(user: CurrentUser, db: DbSession) -> list[UserOut]:
    """List all accounts that can be invited to a group."""
    users = db.scalars(select(User).order_by(User.username))
    return [
        UserOut(id=account.id, username=account.username, online=hub.is_online(account.id))
        for account in users
    ]
