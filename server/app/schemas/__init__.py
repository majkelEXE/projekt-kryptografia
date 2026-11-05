"""Request and response bodies of the REST API and WebSocket events.

Binary values (documents, signatures) travel as base64 strings.
Shares use the JSON format of common.crypto.serialization.serialize_share.
"""

from server.app.schemas.auth import LoginRequest, TokenResponse
from server.app.schemas.common import Base64Out, HexInt, Sha256Hex, SharePayload
from server.app.schemas.events import WsEvent, WsEventType
from server.app.schemas.groups import GroupCreate, GroupDetail, GroupMemberOut, GroupSummary
from server.app.schemas.sign_requests import (
    ApproveIn,
    RejectIn,
    SignatureOut,
    SignRequestCreate,
    SignRequestDetail,
    SignRequestRole,
    SignRequestSummary,
    SignResponseOut,
)
from server.app.schemas.users import UserOut

__all__ = [
    "ApproveIn",
    "Base64Out",
    "GroupCreate",
    "GroupDetail",
    "GroupMemberOut",
    "GroupSummary",
    "HexInt",
    "LoginRequest",
    "RejectIn",
    "Sha256Hex",
    "SharePayload",
    "SignRequestCreate",
    "SignRequestDetail",
    "SignRequestRole",
    "SignRequestSummary",
    "SignResponseOut",
    "SignatureOut",
    "TokenResponse",
    "UserOut",
    "WsEvent",
    "WsEventType",
]
