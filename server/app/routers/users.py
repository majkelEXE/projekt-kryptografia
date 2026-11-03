"""User listing and identity public keys."""

from fastapi import APIRouter

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import PublicKeyOut, UserOut
from server.app.security import AdminUser, CurrentUser

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(admin: AdminUser, db: DbSession) -> list[UserOut]:
    """List all accounts for the admin panel and group creation."""
    not_implemented()


@router.get("/{user_id}/public-key", response_model=PublicKeyOut)
def get_public_key(user_id: int, user: CurrentUser, db: DbSession) -> PublicKeyOut:
    """Return a member's identity public key for sealing an envelope."""
    not_implemented()
