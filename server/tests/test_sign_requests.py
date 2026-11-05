"""Reading, rejecting and cancelling signing requests and downloading signatures.

Requests are inserted directly into the database, because creating them needs
the share handling that is not implemented yet. Like the planned
POST /sign-requests, each inserted request records the initiator's approval.
"""

import base64
import hashlib
import itertools

import pytest
from sqlalchemy import select

from server.app.core.database import SessionLocal
from server.app.models import (
    Decision,
    Group,
    GroupMember,
    GroupStatus,
    InvitationStatus,
    ShareStatus,
    SignRequest,
    SignRequestStatus,
    SignResponse,
    User,
)
from server.app.services.notifications import hub

_names = itertools.count(1)
SIGNATURE = bytes.fromhex("3006020101020102")


@pytest.fixture(scope="module")
def ids(client):
    with SessionLocal() as db:
        return {user.username: user.id for user in db.scalars(select(User))}


@pytest.fixture
def events(monkeypatch):
    sent = []

    async def record(user_ids, event):
        sent.append((event.type.value, sorted(user_ids), event.request_id))

    monkeypatch.setattr(hub, "notify", record)
    return sent


@pytest.fixture
def make_request(ids):
    def create(
        initiator,
        others,
        threshold=2,
        status=SignRequestStatus.PENDING,
        signature=None,
        content=b"Umowa najmu\n",
    ):
        with SessionLocal() as db:
            group = Group(
                name=f"Podpisy {next(_names)}",
                threshold=threshold,
                status=GroupStatus.ACTIVE,
                created_by=ids[initiator],
                key_id="0" * 64,
            )
            group.members = [
                GroupMember(
                    user_id=ids[username],
                    invitation_status=InvitationStatus.ACCEPTED,
                    share_x=format(index, "x"),
                    share_status=ShareStatus.SAVED,
                )
                for index, username in enumerate([initiator, *others], start=1)
            ]
            request = SignRequest(
                group=group,
                initiator_id=ids[initiator],
                doc_name="umowa.txt",
                doc_sha256=hashlib.sha256(content).hexdigest(),
                doc_content=content,
                status=status,
                signature=signature,
            )
            request.responses = [
                SignResponse(user_id=ids[initiator], decision=Decision.APPROVED)
            ]
            db.add(request)
            db.commit()
            return request.id

    return create


def _listed(client, headers, role):
    response = client.get(f"/sign-requests?role={role}", headers=headers)
    assert response.status_code == 200
    return {request["id"]: request for request in response.json()}


def test_requests_are_listed_by_role(client, headers_for, make_request, ids):
    request_id = make_request("piotr", ["maciej", "michal"])

    mine = _listed(client, headers_for("piotr"), "mine")
    incoming = _listed(client, headers_for("maciej"), "incoming")

    assert request_id in mine
    assert request_id not in _listed(client, headers_for("piotr"), "incoming")
    assert request_id not in _listed(client, headers_for("maciej"), "mine")
    assert request_id not in _listed(client, headers_for("mateusz"), "incoming")
    summary = incoming[request_id]
    assert summary["initiator_id"] == ids["piotr"]
    assert summary["initiator_username"] == "piotr"
    assert summary["threshold"] == 2
    assert summary["approvals"] == 1
    assert summary["rejections"] == 0
    assert summary["my_decision"] is None
    assert mine[request_id]["my_decision"] == "approved"


def test_role_is_required(client, auth_header):
    assert client.get("/sign-requests", headers=auth_header).status_code == 422


def test_detail_contains_document_and_responses(client, headers_for, make_request):
    content = bytes(range(256))
    request_id = make_request("piotr", ["maciej"], content=content)

    response = client.get(f"/sign-requests/{request_id}", headers=headers_for("maciej"))

    assert response.status_code == 200
    detail = response.json()
    assert base64.b64decode(detail["doc_content"]) == content
    assert detail["doc_sha256"] == hashlib.sha256(content).hexdigest()
    assert [(r["username"], r["decision"]) for r in detail["responses"]] == [
        ("piotr", "approved")
    ]


def test_outsider_cannot_read_request(client, headers_for, make_request):
    request_id = make_request("piotr", ["maciej"])

    for path in (f"/sign-requests/{request_id}", f"/sign-requests/{request_id}/signature"):
        assert client.get(path, headers=headers_for("mateusz")).status_code == 404
    assert client.get("/sign-requests/999999", headers=headers_for("piotr")).status_code == 404


def test_rejection_is_recorded_and_reported_to_initiator(
    client, headers_for, make_request, ids, events
):
    request_id = make_request("piotr", ["maciej", "michal"], threshold=2)

    response = client.post(
        f"/sign-requests/{request_id}/reject",
        headers=headers_for("maciej"),
        json={"reason": "Zła kwota"},
    )

    assert response.status_code == 204
    detail = client.get(f"/sign-requests/{request_id}", headers=headers_for("maciej")).json()
    assert detail["status"] == "pending"
    assert detail["rejections"] == 1
    assert detail["my_decision"] == "rejected"
    rejection = next(r for r in detail["responses"] if r["username"] == "maciej")
    assert rejection["reason"] == "Zła kwota"
    assert events == [("sign_request_rejected", [ids["piotr"]], request_id)]


def test_request_fails_when_threshold_becomes_unreachable(client, headers_for, make_request):
    request_id = make_request("piotr", ["maciej", "michal"], threshold=3)

    reject = f"/sign-requests/{request_id}/reject"
    response = client.post(reject, headers=headers_for("michal"), json={})

    assert response.status_code == 204
    detail = client.get(f"/sign-requests/{request_id}", headers=headers_for("piotr")).json()
    assert detail["status"] == "failed"
    late = client.post(reject, headers=headers_for("maciej"), json={})
    assert late.status_code == 409


def test_rejection_requires_a_pending_request_and_one_answer(client, headers_for, make_request):
    request_id = make_request("piotr", ["maciej", "michal", "mateusz"], threshold=2)
    reject = f"/sign-requests/{request_id}/reject"

    assert client.post(reject, headers=headers_for("maciej"), json={}).status_code == 204
    assert client.post(reject, headers=headers_for("maciej"), json={}).status_code == 409
    assert client.post(reject, headers=headers_for("piotr"), json={}).status_code == 409

    done = make_request("piotr", ["maciej"], status=SignRequestStatus.COMPLETED)
    response = client.post(f"/sign-requests/{done}/reject", headers=headers_for("maciej"), json={})
    assert response.status_code == 409


def test_reason_is_limited(client, headers_for, make_request):
    request_id = make_request("piotr", ["maciej"])

    response = client.post(
        f"/sign-requests/{request_id}/reject",
        headers=headers_for("maciej"),
        json={"reason": "x" * 501},
    )

    assert response.status_code == 422


def test_initiator_cancels_and_members_are_notified(
    client, headers_for, make_request, ids, events
):
    request_id = make_request("piotr", ["maciej", "michal"])
    cancel = f"/sign-requests/{request_id}/cancel"

    assert client.post(cancel, headers=headers_for("maciej")).status_code == 403
    assert client.post(cancel, headers=headers_for("piotr")).status_code == 204

    detail = client.get(f"/sign-requests/{request_id}", headers=headers_for("maciej")).json()
    assert detail["status"] == "cancelled"
    assert events == [
        ("sign_request_cancelled", sorted([ids["maciej"], ids["michal"]]), request_id)
    ]
    assert client.post(cancel, headers=headers_for("piotr")).status_code == 409
    reject = f"/sign-requests/{request_id}/reject"
    assert client.post(reject, headers=headers_for("maciej"), json={}).status_code == 409


def test_signature_of_completed_request(client, headers_for, make_request):
    request_id = make_request(
        "piotr", ["maciej"], status=SignRequestStatus.COMPLETED, signature=SIGNATURE
    )

    response = client.get(f"/sign-requests/{request_id}/signature", headers=headers_for("maciej"))

    assert response.status_code == 200
    assert response.json()["request_id"] == request_id
    assert base64.b64decode(response.json()["signature"]) == SIGNATURE


def test_signature_of_unsigned_request(client, headers_for, make_request):
    request_id = make_request("piotr", ["maciej"])

    response = client.get(f"/sign-requests/{request_id}/signature", headers=headers_for("piotr"))

    assert response.status_code == 409
