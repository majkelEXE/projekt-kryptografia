"""Signing groups and share distribution."""

from fastapi import APIRouter, status

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import GroupCreate, GroupDetail, GroupSummary, SharePayload
from server.app.security import CurrentUser

router = APIRouter(prefix="/groups", tags=["groups"])


@router.post("", response_model=GroupDetail, status_code=status.HTTP_201_CREATED)
def create_group(body: GroupCreate, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Propose a group, add the proposer as an accepted member and invite the others."""
    not_implemented()


@router.get("", response_model=list[GroupSummary])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupSummary]:
    """List the groups the user belongs to or is invited to."""
    not_implemented()


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: int, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Return members, threshold, public key and distribution status."""
    not_implemented()


@router.post("/{group_id}/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_invitation(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Accept the invitation; the group becomes ready once everyone has accepted."""
    not_implemented()


@router.post("/{group_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline_invitation(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Decline the invitation, which ends the proposal for the whole group."""
    not_implemented()


@router.post("/{group_id}/generate", status_code=status.HTTP_202_ACCEPTED)
def generate_key(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Start creating the group key; proposer only, every member must be online."""
    not_implemented()


@router.get("/{group_id}/my-share", response_model=SharePayload)
def get_my_share(group_id: int, user: CurrentUser, db: DbSession) -> SharePayload:
    """Return the member's new share while the group key is being created."""
    not_implemented()


@router.post("/{group_id}/shares/ack", status_code=status.HTTP_204_NO_CONTENT)
def acknowledge_share(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Mark the member's share as saved on their computer."""
    not_implemented()
