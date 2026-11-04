"""Client-side views of the server data.

Field names and status values follow server/app/schemas.py and server/app/models.py.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path


class GroupStatus(StrEnum):
    PROPOSED = "proposed"
    DECLINED = "declined"
    READY = "ready"
    GENERATING = "generating"
    ACTIVE = "active"
    FAILED = "failed"


class InvitationStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class ShareStatus(StrEnum):
    AWAITING = "awaiting"
    SAVED = "saved"


class SignRequestStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


@dataclass(frozen=True)
class User:
    id: int
    username: str
    online: bool


@dataclass(frozen=True)
class GroupMember:
    user_id: int
    username: str
    invitation_status: InvitationStatus
    share_status: ShareStatus


@dataclass(frozen=True)
class Group:
    id: int
    name: str
    threshold: int
    status: GroupStatus
    created_by: int
    created_by_username: str
    my_invitation_status: InvitationStatus
    my_share_status: ShareStatus
    created_at: datetime
    key_id: str | None
    members: tuple[GroupMember, ...]

    @property
    def member_count(self) -> int:
        return len(self.members)


@dataclass(frozen=True)
class SignRequest:
    id: int
    group_id: int
    group_name: str
    initiator_id: int
    initiator_username: str
    doc_name: str
    doc_sha256: str
    status: SignRequestStatus
    threshold: int
    approvals: int
    rejections: int
    created_at: datetime
    doc_content: bytes


@dataclass(frozen=True)
class LocalShare:
    """Plaintext metadata of an encrypted share file on this computer."""

    label: str
    key_id: str
    path: Path
