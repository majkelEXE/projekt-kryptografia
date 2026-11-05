"""Notifications sent over the WebSocket connection."""

from enum import StrEnum

from pydantic import BaseModel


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
