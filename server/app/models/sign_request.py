"""Signing requests and the members' decisions."""

from datetime import datetime

from sqlalchemy import ForeignKey, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from server.app.core.database import Base
from server.app.models.enums import Decision, SignRequestStatus
from server.app.models.group import Group
from server.app.models.types import UtcDateTime, str_enum, utc_now
from server.app.models.user import User


class SignRequest(Base):
    __tablename__ = "sign_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    initiator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    doc_name: Mapped[str] = mapped_column(String(255))
    doc_sha256: Mapped[str] = mapped_column(String(64))
    doc_content: Mapped[bytes] = mapped_column(LargeBinary)
    status: Mapped[SignRequestStatus] = mapped_column(
        str_enum(SignRequestStatus), default=SignRequestStatus.PENDING
    )
    signature: Mapped[bytes | None] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    group: Mapped[Group] = relationship()
    initiator: Mapped[User] = relationship()
    responses: Mapped[list["SignResponse"]] = relationship(back_populates="request")


class SignResponse(Base):
    __tablename__ = "sign_responses"

    request_id: Mapped[int] = mapped_column(
        ForeignKey("sign_requests.id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    decision: Mapped[Decision] = mapped_column(str_enum(Decision))
    reason: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)

    request: Mapped[SignRequest] = relationship(back_populates="responses")
    user: Mapped[User] = relationship()
