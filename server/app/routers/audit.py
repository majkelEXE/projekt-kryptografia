"""Admin log of signing requests."""

from fastapi import APIRouter

from server.app.database import DbSession
from server.app.placeholders import not_implemented
from server.app.schemas import AuditEntry
from server.app.security import AdminUser

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditEntry])
def list_audit_entries(admin: AdminUser, db: DbSession) -> list[AuditEntry]:
    """List every signing request with its responses."""
    not_implemented()
