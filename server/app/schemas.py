"""Request and response bodies of the REST API and WebSocket events.

Binary values (documents, signatures) travel as base64 strings.
Shares use the JSON format of client.app.crypto.serialization.serialize_share.
"""

from base64 import b64encode
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import Base64Bytes, BaseModel, Field, PlainSerializer

from server.app.models import (
    Decision,
    GroupStatus,
    InvitationStatus,
    ShareStatus,
    SignRequestStatus,
)

Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
HexInt = Annotated[str, Field(pattern=r"^[0-9a-f]{1,132}$")]
# Responses are built from raw database bytes, which Base64Bytes would try to decode.
Base64Out = Annotated[
    bytes,
    PlainSerializer(lambda value: b64encode(value).decode(), return_type=str, when_used="json"),
]


class SharePayload(BaseModel):
    format: Literal["sss-share"]
    version: Literal[1]
    curve: str = Field(min_length=1)
    x: HexInt
    y: HexInt
    threshold: int = Field(ge=1)
    field: HexInt
    key_id: Sha256Hex


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    username: str
    online: bool = False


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


class SignRequestRole(StrEnum):
    INCOMING = "incoming"
    MINE = "mine"


class ApproveIn(BaseModel):
    share: SharePayload


class RejectIn(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class SignatureOut(BaseModel):
    request_id: int
    signature: Base64Out


class WsEventType(StrEnum):
    GROUP_INVITATION = "group_invitation"
    GROUP_DECLINED = "group_declined"
    GROUP_READY = "group_ready"
    SHARE_READY = "share_ready"
    GROUP_ACTIVE = "group_active"
    GROUP_FAILED = "group_failed"
    SIGN_REQUEST_NEW = "sign_request_new"
    SIGN_REQUEST_APPROVAL = "sign_request_approval"
    SIGN_REQUEST_REJECTED = "sign_request_rejected"
    SIGN_REQUEST_COMPLETED = "sign_request_completed"
    SIGN_REQUEST_CANCELLED = "sign_request_cancelled"
    USER_ONLINE = "user_online"
    USER_OFFLINE = "user_offline"


class WsEvent(BaseModel):
    type: WsEventType
    group_id: int | None = None
    request_id: int | None = None
    user_id: int | None = None
