"""Signing requests, approvals and signatures."""

from fastapi import APIRouter, status

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import (
    ApproveIn,
    RejectIn,
    SignatureOut,
    SignRequestCreate,
    SignRequestDetail,
    SignRequestRole,
    SignRequestSummary,
)
from server.app.security import CurrentUser

router = APIRouter(prefix="/sign-requests", tags=["sign requests"])


@router.post("", response_model=SignRequestDetail, status_code=status.HTTP_201_CREATED)
def create_sign_request(
    body: SignRequestCreate, user: CurrentUser, db: DbSession
) -> SignRequestDetail:
    """Submit a document with the initiator's share and notify the group."""
    not_implemented()


@router.get("", response_model=list[SignRequestSummary])
def list_sign_requests(
    role: SignRequestRole, user: CurrentUser, db: DbSession
) -> list[SignRequestSummary]:
    """List requests sent to the member or created by them."""
    not_implemented()


@router.get("/{request_id}", response_model=SignRequestDetail)
def get_sign_request(
    request_id: int, user: CurrentUser, db: DbSession
) -> SignRequestDetail:
    """Return the document and the members' responses."""
    not_implemented()


@router.post("/{request_id}/approve", status_code=status.HTTP_204_NO_CONTENT)
def approve(request_id: int, body: ApproveIn, user: CurrentUser, db: DbSession) -> None:
    """Approve and submit the member's share for signing."""
    not_implemented()


@router.post("/{request_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject(request_id: int, body: RejectIn, user: CurrentUser, db: DbSession) -> None:
    """Reject the request with an optional reason."""
    not_implemented()


@router.post("/{request_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(request_id: int, user: CurrentUser, db: DbSession) -> None:
    """Cancel a pending request; initiator only."""
    not_implemented()


@router.get("/{request_id}/signature", response_model=SignatureOut)
def get_signature(request_id: int, user: CurrentUser, db: DbSession) -> SignatureOut:
    """Return the DER signature of a signed request."""
    not_implemented()
