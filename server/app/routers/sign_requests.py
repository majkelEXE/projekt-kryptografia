"""Signing requests, approvals and signatures."""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from server.app.core.database import DbSession
from server.app.models import (
    Decision,
    Group,
    GroupMember,
    SignRequest,
    SignRequestStatus,
    SignResponse,
)
from server.app.core.placeholders import not_implemented
from server.app.schemas import (
    ApproveIn,
    RejectIn,
    SignatureOut,
    SignRequestCreate,
    SignRequestDetail,
    SignRequestRole,
    SignRequestSummary,
    SignResponseOut,
    WsEvent,
    WsEventType,
)
from server.app.core.security import CurrentUser
from server.app.services.notifications import hub

router = APIRouter(prefix="/sign-requests", tags=["sign requests"])

_REQUEST_WITH_RELATIONS = (
    selectinload(SignRequest.group).selectinload(Group.members),
    selectinload(SignRequest.initiator),
    selectinload(SignRequest.responses).selectinload(SignResponse.user),
)


def _count(request: SignRequest, decision: Decision) -> int:
    return sum(response.decision is decision for response in request.responses)


def _my_decision(request: SignRequest, user_id: int) -> Decision | None:
    return next(
        (response.decision for response in request.responses if response.user_id == user_id),
        None,
    )


def _summary(request: SignRequest, user_id: int) -> SignRequestSummary:
    return SignRequestSummary(
        id=request.id,
        group_id=request.group_id,
        group_name=request.group.name,
        initiator_id=request.initiator_id,
        initiator_username=request.initiator.username,
        doc_name=request.doc_name,
        doc_sha256=request.doc_sha256,
        status=request.status,
        threshold=request.group.threshold,
        approvals=_count(request, Decision.APPROVED),
        rejections=_count(request, Decision.REJECTED),
        my_decision=_my_decision(request, user_id),
        created_at=request.created_at,
    )


def _load_request(db: Session, request_id: int, user_id: int) -> SignRequest:
    """Return the request, or 404 when the user is not a member of its group."""
    request = db.scalar(
        select(SignRequest)
        .join(GroupMember, GroupMember.group_id == SignRequest.group_id)
        .where(SignRequest.id == request_id, GroupMember.user_id == user_id)
        .options(*_REQUEST_WITH_RELATIONS)
    )
    if request is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Signing request not found")
    return request


def _require_pending(request: SignRequest) -> None:
    if request.status is not SignRequestStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, "Signing request is no longer pending")


def _notify(
    background: BackgroundTasks, user_ids: list[int], event_type: WsEventType, request: SignRequest
) -> None:
    """Send the event after the response; the hub skips users who are offline."""
    event = WsEvent(type=event_type, group_id=request.group_id, request_id=request.id)
    background.add_task(hub.notify, user_ids, event)


@router.post("", response_model=SignRequestDetail, status_code=status.HTTP_201_CREATED)
def create_sign_request(
    body: SignRequestCreate, user: CurrentUser, db: DbSession
) -> SignRequestDetail:
    """Submit a document with the initiator's share and notify the group."""
    not_implemented()


@router.get("", response_model=list[SignRequestSummary])
def list_sign_requests(
    role: SignRequestRole, user: CurrentUser, db: DbSession
) -> list[SignRequestSummary]:
    """List requests from other members of the user's groups, or the user's own requests."""
    query = select(SignRequest).options(*_REQUEST_WITH_RELATIONS)
    if role is SignRequestRole.MINE:
        query = query.where(SignRequest.initiator_id == user.id)
    else:
        query = query.join(
            GroupMember, GroupMember.group_id == SignRequest.group_id
        ).where(GroupMember.user_id == user.id, SignRequest.initiator_id != user.id)
    requests = db.scalars(query.order_by(SignRequest.created_at.desc(), SignRequest.id.desc()))
    return [_summary(request, user.id) for request in requests]


@router.get("/{request_id}", response_model=SignRequestDetail)
def get_sign_request(
    request_id: int, user: CurrentUser, db: DbSession
) -> SignRequestDetail:
    """Return the document and the members' responses."""
    request = _load_request(db, request_id, user.id)
    return SignRequestDetail(
        **_summary(request, user.id).model_dump(),
        doc_content=request.doc_content,
        responses=[
            SignResponseOut(
                user_id=response.user_id,
                username=response.user.username,
                decision=response.decision,
                reason=response.reason,
                created_at=response.created_at,
            )
            for response in sorted(request.responses, key=lambda response: response.created_at)
        ],
    )


@router.post("/{request_id}/approve", status_code=status.HTTP_204_NO_CONTENT)
def approve(request_id: int, body: ApproveIn, user: CurrentUser, db: DbSession) -> None:
    """Approve and submit the member's share for signing."""
    not_implemented()


@router.post("/{request_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
def reject(
    request_id: int,
    body: RejectIn,
    user: CurrentUser,
    db: DbSession,
    background: BackgroundTasks,
) -> None:
    """Reject the request; it fails once too few members are left to reach the threshold."""
    request = _load_request(db, request_id, user.id)
    _require_pending(request)
    if request.initiator_id == user.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "The initiator cancels instead of rejecting")
    if _my_decision(request, user.id) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Already responded")

    request.responses.append(
        SignResponse(user_id=user.id, decision=Decision.REJECTED, reason=body.reason)
    )
    member_count = len(request.group.members)
    if member_count - _count(request, Decision.REJECTED) < request.group.threshold:
        request.status = SignRequestStatus.FAILED
    db.commit()

    _notify(background, [request.initiator_id], WsEventType.SIGN_REQUEST_REJECTED, request)


@router.post("/{request_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
def cancel(
    request_id: int, user: CurrentUser, db: DbSession, background: BackgroundTasks
) -> None:
    """Cancel a pending request; initiator only."""
    request = _load_request(db, request_id, user.id)
    if request.initiator_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only the initiator can cancel")
    _require_pending(request)
    request.status = SignRequestStatus.CANCELLED
    db.commit()

    others = [m.user_id for m in request.group.members if m.user_id != user.id]
    _notify(background, others, WsEventType.SIGN_REQUEST_CANCELLED, request)


@router.get("/{request_id}/signature", response_model=SignatureOut)
def get_signature(request_id: int, user: CurrentUser, db: DbSession) -> SignatureOut:
    """Return the DER signature of a signed request."""
    request = _load_request(db, request_id, user.id)
    if request.status is not SignRequestStatus.COMPLETED or request.signature is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Signing request is not signed")
    return SignatureOut(request_id=request.id, signature=request.signature)
