"""Statuses stored in the tables and returned by the API."""

from enum import StrEnum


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
