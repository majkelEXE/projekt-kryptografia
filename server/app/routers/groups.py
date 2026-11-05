"""Signing groups and share distribution."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from server.app.core.database import DbSession
from server.app.models import Group, GroupMember, GroupStatus, InvitationStatus, User
from server.app.core.placeholders import not_implemented
from server.app.schemas import (
    GroupCreate,
    GroupDetail,
    GroupMemberOut,
    GroupSummary,
    SharePayload,
    WsEvent,
    WsEventType,
)
from server.app.core.security import CurrentUser
from server.app.services.notifications import hub

router = APIRouter(prefix="/groups", tags=["groups"])

_GROUP_WITH_MEMBERS = (
    selectinload(Group.creator),
    selectinload(Group.members).selectinload(GroupMember.user),
)


def _summary(group: Group, user_id: int) -> GroupSummary:
    mine = next(member for member in group.members if member.user_id == user_id)
    return GroupSummary(
        id=group.id,
        name=group.name,
        threshold=group.threshold,
        member_count=len(group.members),
        status=group.status,
        created_by=group.created_by,
        created_by_username=group.creator.username,
        my_invitation_status=mine.invitation_status,
        my_share_status=mine.share_status,
        created_at=group.created_at,
    )


def _detail(group: Group, user_id: int) -> GroupDetail:
    return GroupDetail(
        **_summary(group, user_id).model_dump(),
        public_key_pem=group.public_key_pem,
        key_id=group.key_id,
        members=[
            GroupMemberOut(
                user_id=member.user_id,
                username=member.user.username,
                invitation_status=member.invitation_status,
                share_status=member.share_status,
            )
            for member in sorted(group.members, key=lambda member: member.user.username)
        ],
    )


def _load_group(db: Session, group_id: int, user_id: int) -> Group:
    """Return the group with its members, or 404 when the user is not one of them."""
    group = db.scalar(
        select(Group)
        .join(GroupMember)
        .where(Group.id == group_id, GroupMember.user_id == user_id)
        .options(*_GROUP_WITH_MEMBERS)
    )
    if group is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group not found")
    return group


def _pending_invitation(group: Group, user_id: int) -> GroupMember:
    """Return the user's invitation if they can still answer it, otherwise respond with 409."""
    member = next(member for member in group.members if member.user_id == user_id)
    if (
        group.status is not GroupStatus.PROPOSED
        or member.invitation_status is not InvitationStatus.PENDING
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, "Invitation already answered or closed")
    return member


def _notify(
    background: BackgroundTasks, user_ids: list[int], event_type: WsEventType, group_id: int
) -> None:
    """Send the event after the response; the hub skips users who are offline."""
    background.add_task(hub.notify, user_ids, WsEvent(type=event_type, group_id=group_id))


@router.post("", response_model=GroupDetail, status_code=status.HTTP_201_CREATED)
def create_group(
    body: GroupCreate, user: CurrentUser, db: DbSession, background: BackgroundTasks
) -> GroupDetail:
    """Propose a group, add the proposer as an accepted member and invite the others."""
    invitee_ids = body.invitee_ids
    if len(set(invitee_ids)) != len(invitee_ids) or user.id in invitee_ids:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Invitees must be distinct and must not include the proposer",
        )
    found = db.scalar(select(func.count()).select_from(User).where(User.id.in_(invitee_ids)))
    if found != len(invitee_ids):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown invitee")
    if body.threshold > len(invitee_ids) + 1:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Threshold cannot exceed the number of members",
        )

    group = Group(name=body.name, threshold=body.threshold, created_by=user.id)
    group.members = [
        GroupMember(user_id=user.id, invitation_status=InvitationStatus.ACCEPTED),
        *(GroupMember(user_id=invitee_id) for invitee_id in invitee_ids),
    ]
    db.add(group)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Group name already taken") from None

    _notify(background, invitee_ids, WsEventType.GROUP_INVITATION, group.id)
    return _detail(_load_group(db, group.id, user.id), user.id)


@router.get("", response_model=list[GroupSummary])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupSummary]:
    """List the groups the user belongs to or is invited to."""
    groups = db.scalars(
        select(Group)
        .join(GroupMember)
        .where(GroupMember.user_id == user.id)
        .options(*_GROUP_WITH_MEMBERS)
        .order_by(Group.created_at.desc(), Group.id.desc())
    )
    return [_summary(group, user.id) for group in groups]


@router.get("/{group_id}", response_model=GroupDetail)
def get_group(group_id: int, user: CurrentUser, db: DbSession) -> GroupDetail:
    """Return members, threshold, public key and distribution status."""
    return _detail(_load_group(db, group_id, user.id), user.id)


@router.post("/{group_id}/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_invitation(
    group_id: int, user: CurrentUser, db: DbSession, background: BackgroundTasks
) -> None:
    """Accept the invitation; the group becomes ready once everyone has accepted."""
    group = _load_group(db, group_id, user.id)
    _pending_invitation(group, user.id).invitation_status = InvitationStatus.ACCEPTED
    db.flush()

    still_pending = db.scalar(
        select(func.count())
        .select_from(GroupMember)
        .where(
            GroupMember.group_id == group_id,
            GroupMember.invitation_status == InvitationStatus.PENDING,
        )
    )
    if still_pending == 0:
        group.status = GroupStatus.READY
    db.commit()

    if group.status is GroupStatus.READY:
        _notify(background, [group.created_by], WsEventType.GROUP_READY, group_id)


@router.post("/{group_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline_invitation(
    group_id: int, user: CurrentUser, db: DbSession, background: BackgroundTasks
) -> None:
    """Decline the invitation, which ends the proposal for the whole group."""
    group = _load_group(db, group_id, user.id)
    _pending_invitation(group, user.id).invitation_status = InvitationStatus.DECLINED
    group.status = GroupStatus.DECLINED
    db.commit()

    others = [member.user_id for member in group.members if member.user_id != user.id]
    _notify(background, others, WsEventType.GROUP_DECLINED, group_id)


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
