"""Signing groups and share distribution."""

from fastapi import APIRouter, status

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import (
    DistributionIn,
    EnvelopeOut,
    GroupCreate,
    GroupDetail,
    GroupSummary,
)
from server.app.security import AdminUser, CurrentUser

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupDetail, status_code=status.HTTP_201_CREATED)
def create_group(body: GroupCreate, admin: AdminUser, db: DbSession) -> GroupDetail:
    """Create a group awaiting its key."""
    not_implemented()


@router.get("", response_model=list[GroupSummary])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupSummary]:
    """List the member's groups, or every group for the admin."""
    not_implemented()


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: int, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Return members, threshold, public key and distribution status."""
    not_implemented()


@router.post("/{group_id}/distribution", status_code=status.HTTP_204_NO_CONTENT)
def distribute_shares(
    group_id: int, body: DistributionIn, admin: AdminUser, db: DbSession
) -> None:
    """Store the group public key and one sealed share per member."""
    not_implemented()


@router.get("/{group_id}/my-share", response_model=EnvelopeOut)
def get_my_share(group_id: int, user: CurrentUser, db: DbSession) -> EnvelopeOut:
    """Return the envelope with the member's share."""
    not_implemented()


@router.post("/{group_id}/shares/ack", status_code=status.HTTP_204_NO_CONTENT)
def acknowledge_share(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Mark the member's share as saved and clear its envelope."""
    not_implemented()
