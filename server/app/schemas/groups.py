"""Group proposals and group details."""

from datetime import datetime

from pydantic import BaseModel, Field

from server.app.models import GroupStatus, InvitationStatus, ShareStatus


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    threshold: int = Field(ge=2)
    invitee_ids: list[int] = Field(min_length=1)


class GroupMemberOut(BaseModel):
    user_id: int
    username: str
    invitation_status: InvitationStatus
    share_status: ShareStatus


class GroupSummary(BaseModel):
    id: int
    name: str
    threshold: int
    member_count: int
    status: GroupStatus
    created_by: int
    created_by_username: str
    my_invitation_status: InvitationStatus
    my_share_status: ShareStatus
    created_at: datetime


class GroupDetail(GroupSummary):
    public_key_pem: str | None
    key_id: str | None
    members: list[GroupMemberOut]
