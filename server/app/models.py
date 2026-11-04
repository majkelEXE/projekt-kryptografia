"""Database tables.

Shares and group private keys are never stored here. The server keeps
them in memory only while creating a group key or collecting a signature.
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    DateTime,
    Enum,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.app.database import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


class _UtcDateTime(TypeDecorator[datetime]):
    """SQLite drops the time zone, so store UTC and mark loaded values as UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        return value.astimezone(UTC).replace(tzinfo=None) if value is not None else None

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        return value.replace(tzinfo=UTC) if value is not None else None


def _str_enum(enum_class: type[StrEnum]) -> Enum:
    return Enum(
        enum_class,
        native_enum=False,
        values_callable=lambda members: [member.value for member in members],
    )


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


class Decision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    threshold: Mapped[int]
    public_key_pem: Mapped[str | None] = mapped_column(Text)
    key_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[GroupStatus] = mapped_column(
        _str_enum(GroupStatus), default=GroupStatus.PROPOSED
    )
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(_UtcDateTime, default=_utc_now)

    creator: Mapped[User] = relationship()
    members: Mapped[list["GroupMember"]] = relationship(back_populates="group")


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (UniqueConstraint("group_id", "share_x"),)

    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    invitation_status: Mapped[InvitationStatus] = mapped_column(
        _str_enum(InvitationStatus), default=InvitationStatus.PENDING
    )
    share_x: Mapped[str | None] = mapped_column(String(132))
    share_status: Mapped[ShareStatus] = mapped_column(
        _str_enum(ShareStatus), default=ShareStatus.AWAITING
    )

    group: Mapped[Group] = relationship(back_populates="members")
    user: Mapped[User] = relationship()


class SignRequest(Base):
    __tablename__ = "sign_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    initiator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    doc_name: Mapped[str] = mapped_column(String(255))
    doc_sha256: Mapped[str] = mapped_column(String(64))
    doc_content: Mapped[bytes] = mapped_column(LargeBinary)
    status: Mapped[SignRequestStatus] = mapped_column(
        _str_enum(SignRequestStatus), default=SignRequestStatus.PENDING
    )
    signature: Mapped[bytes | None] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(_UtcDateTime, default=_utc_now)

    group: Mapped[Group] = relationship()
    initiator: Mapped[User] = relationship()
    responses: Mapped[list["SignResponse"]] = relationship(back_populates="request")


class SignResponse(Base):
    __tablename__ = "sign_responses"

    request_id: Mapped[int] = mapped_column(
        ForeignKey("sign_requests.id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    decision: Mapped[Decision] = mapped_column(_str_enum(Decision))
    reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(_UtcDateTime, default=_utc_now)

    request: Mapped[SignRequest] = relationship(back_populates="responses")
    user: Mapped[User] = relationship()
