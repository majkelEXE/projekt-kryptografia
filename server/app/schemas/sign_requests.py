"""Signing requests, decisions and signatures."""

from datetime import datetime
from enum import StrEnum

from pydantic import Base64Bytes, BaseModel, Field

from server.app.models import Decision, SignRequestStatus
from server.app.schemas.common import Base64Out, Sha256Hex, SharePayload


class SignRequestRole(StrEnum):
    INCOMING = "incoming"
    MINE = "mine"


class SignRequestCreate(BaseModel):
    group_id: int
    doc_name: str = Field(min_length=1, max_length=255)
    doc_sha256: Sha256Hex
    doc_content: Base64Bytes
    share: SharePayload


class SignResponseOut(BaseModel):
    user_id: int
    username: str
    decision: Decision
    reason: str | None
    created_at: datetime


class SignRequestSummary(BaseModel):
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
    my_decision: Decision | None
    created_at: datetime


class SignRequestDetail(SignRequestSummary):
    doc_content: Base64Out
    responses: list[SignResponseOut]


class ApproveIn(BaseModel):
    share: SharePayload


class RejectIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class SignatureOut(BaseModel):
    request_id: int
    signature: Base64Out
