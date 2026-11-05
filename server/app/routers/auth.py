"""Login and the current user's account."""

from fastapi import APIRouter, HTTPException, status

from server.app.core.database import DbSession
from server.app.schemas import LoginRequest, TokenResponse, UserOut
from server.app.core.security import CurrentUser, authenticate, create_access_token

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, db: DbSession) -> TokenResponse:
    """Verify the password and issue a JWT."""
    user = authenticate(db, body.username, body.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password")
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    """Return the logged-in user's account."""
    return UserOut(id=user.id, username=user.username)
