"""Polish labels of statuses and formatting of values shown in the tabs."""

from datetime import datetime

from client.app.models import GroupStatus, InvitationStatus, ShareStatus, SignRequestStatus

GROUP_STATUS_LABELS = {
    GroupStatus.PROPOSED: "Czeka na akceptację",
    GroupStatus.DECLINED: "Odrzucona",
    GroupStatus.READY: "Gotowa do utworzenia klucza",
    GroupStatus.GENERATING: "Tworzenie klucza",
    GroupStatus.ACTIVE: "Aktywna",
    GroupStatus.FAILED: "Tworzenie klucza nieudane",
}
INVITATION_STATUS_LABELS = {
    InvitationStatus.PENDING: "Oczekuje",
    InvitationStatus.ACCEPTED: "Zaakceptowane",
    InvitationStatus.DECLINED: "Odrzucone",
}
SHARE_STATUS_LABELS = {
    ShareStatus.AWAITING: "Niezapisany",
    ShareStatus.SAVED: "Zapisany",
}
SIGN_REQUEST_STATUS_LABELS = {
    SignRequestStatus.PENDING: "Oczekuje",
    SignRequestStatus.COMPLETED: "Podpisana",
    SignRequestStatus.FAILED: "Nieudana",
    SignRequestStatus.CANCELLED: "Anulowana",
    SignRequestStatus.EXPIRED: "Wygasła",
}


def format_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def short_hex(value: str | None, length: int = 16) -> str:
    """Shorten key IDs and hashes for tables; full values are shown in details."""
    if not value:
        return "—"
    return value if len(value) <= length else f"{value[:length]}…"
