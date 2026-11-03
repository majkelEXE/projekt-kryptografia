"""Login and the current user's account."""

from fastapi import APIRouter, status

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import LoginRequest, PublicKeyIn, TokenResponse, UserOut
from server.app.security import CurrentUser

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, db: DbSession) -> TokenResponse:
    """Verify the password and issue a JWT."""
    not_implemented()


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    """Return the logged-in user's account and role."""
    not_implemented()


@router.put("/me/public-key", status_code=status.HTTP_204_NO_CONTENT)
def register_public_key(body: PublicKeyIn, user: CurrentUser, db: DbSession) -> None:
    """Register the member's identity public key."""
    not_implemented()
