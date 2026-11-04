"""Signing groups and share distribution."""

from fastapi import APIRouter, status

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import GroupCreate, GroupDetail, GroupSummary, SharePayload
from server.app.security import CurrentUser

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupDetail, status_code=status.HTTP_201_CREATED)
def create_group(body: GroupCreate, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Create a group awaiting its key."""
    not_implemented()


@router.get("", response_model=list[GroupSummary])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupSummary]:
    """List the groups the user belongs to or is invited to."""
    not_implemented()


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: int, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Return members, threshold, public key and distribution status."""
    not_implemented()


@router.get("/{group_id}/my-share", response_model=SharePayload)
def get_my_share(group_id: int, user: CurrentUser, db: DbSession) -> SharePayload:
    """Return the member's new share while the group key is being created."""
    not_implemented()


@router.post("/{group_id}/shares/ack", status_code=status.HTTP_204_NO_CONTENT)
def acknowledge_share(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Mark the member's share as saved on their computer."""
    not_implemented()
