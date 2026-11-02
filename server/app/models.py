"""Database tables.

Envelopes and public keys are stored as opaque text. The server never
decrypts envelopes and never sees shares or group private keys.
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    Enum,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.app.database import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _str_enum(enum_class: type[StrEnum]) -> Enum:
    return Enum(
        enum_class,
        native_enum=False,
        values_callable=lambda members: [member.value for member in members],
    )


class Role(StrEnum):
    ADMIN = "admin"
    USER = "user"


class GroupStatus(StrEnum):
    AWAITING_KEY = "awaiting_key"
    DISTRIBUTING = "distributing"
    ACTIVE = "active"


class ShareStatus(StrEnum):
    AWAITING = "awaiting"
    SENT = "sent"
    SAVED = "saved"


class SignRequestStatus(StrEnum):
    PENDING = "pending"
    SIGNED = "signed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class Decision(StrEnum):
    APPROVED = "approved"
    REJECTED = "rejected"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(_str_enum(Role))
    identity_public_key: Mapped[str | None] = mapped_column(Text)


class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True)
    threshold: Mapped[int]
    public_key_pem: Mapped[str | None] = mapped_column(Text)
    key_id: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[GroupStatus] = mapped_column(
        _str_enum(GroupStatus), default=GroupStatus.AWAITING_KEY
    )
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(default=_utc_now)

    members: Mapped[list["GroupMember"]] = relationship(back_populates="group")


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (UniqueConstraint("group_id", "share_index"),)

    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    share_index: Mapped[int]
    share_status: Mapped[ShareStatus] = mapped_column(
        _str_enum(ShareStatus), default=ShareStatus.AWAITING
    )
    share_envelope: Mapped[str | None] = mapped_column(Text)

    group: Mapped[Group] = relationship(back_populates="members")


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
    created_at: Mapped[datetime] = mapped_column(default=_utc_now)

    responses: Mapped[list["SignResponse"]] = relationship(back_populates="request")


class SignResponse(Base):
    __tablename__ = "sign_responses"

    request_id: Mapped[int] = mapped_column(
        ForeignKey("sign_requests.id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    decision: Mapped[Decision] = mapped_column(_str_enum(Decision))
    envelope: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=_utc_now)

    request: Mapped[SignRequest] = relationship(back_populates="responses")
