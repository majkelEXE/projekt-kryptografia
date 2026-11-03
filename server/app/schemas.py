"""Request and response bodies of the REST API and WebSocket events.

Binary values (documents, signatures) travel as base64 strings.
Envelopes and public keys are opaque strings produced by the client.
"""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import Base64Bytes, BaseModel, Field

from server.app.models import (
    Decision,
    GroupStatus,
    Role,
    ShareStatus,
    SignRequestStatus,
)

Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    username: str
    role: Role
    has_identity_key: bool
    online: bool = False


class PublicKeyIn(BaseModel):
    public_key: str = Field(min_length=1)


class PublicKeyOut(BaseModel):
    user_id: int
    public_key: str


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    threshold: int = Field(ge=2)
    member_ids: list[int] = Field(min_length=2)


class GroupMemberOut(BaseModel):
    user_id: int
    username: str
    share_index: int
    share_status: ShareStatus


class GroupSummary(BaseModel):
    id: int
    name: str
    threshold: int
    member_count: int
    status: GroupStatus
    my_share_status: ShareStatus | None = None
    created_at: datetime


class GroupDetail(GroupSummary):
    public_key_pem: str | None
    key_id: str | None
    members: list[GroupMemberOut]


class ShareEnvelopeIn(BaseModel):
    user_id: int
    envelope: str = Field(min_length=1)


class DistributionIn(BaseModel):
    public_key_pem: str = Field(min_length=1)
    key_id: Sha256Hex
    envelopes: list[ShareEnvelopeIn] = Field(min_length=2)


class EnvelopeOut(BaseModel):
    envelope: str


class SignRequestCreate(BaseModel):
    group_id: int
    doc_name: str = Field(min_length=1, max_length=255)
    doc_sha256: Sha256Hex
    doc_content: Base64Bytes


class SignResponseOut(BaseModel):
    user_id: int
    username: str
    decision: Decision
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
    created_at: datetime


class ApprovalEnvelopeOut(BaseModel):
    user_id: int
    envelope: str


class SignRequestDetail(SignRequestSummary):
    doc_content: Base64Bytes
    responses: list[SignResponseOut]
    envelopes: list[ApprovalEnvelopeOut] = []


class AuditEntry(SignRequestSummary):
    responses: list[SignResponseOut]


class SignRequestRole(StrEnum):
    INCOMING = "incoming"
    MINE = "mine"


class ApproveIn(BaseModel):
    envelope: str = Field(min_length=1)


class SignatureIn(BaseModel):
    signature: Base64Bytes


class SignatureOut(BaseModel):
    request_id: int
    signature: Base64Bytes


class WsEventType(StrEnum):
    SHARE_AVAILABLE = "share_available"
    SIGN_REQUEST_NEW = "sign_request_new"
    SIGN_REQUEST_APPROVAL = "sign_request_approval"
    SIGN_REQUEST_REJECTED = "sign_request_rejected"
    SIGN_REQUEST_COMPLETED = "sign_request_completed"
    USER_ONLINE = "user_online"
    USER_OFFLINE = "user_offline"


class WsEvent(BaseModel):
    type: WsEventType
    group_id: int | None = None
    request_id: int | None = None
    user_id: int | None = None
