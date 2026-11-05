"""Group proposals, invitations and their notifications."""

import itertools

import pytest

from server.app.services.notifications import hub

_names = itertools.count(1)


@pytest.fixture(scope="module")
def ids(client, headers_for):
    users = client.get("/users", headers=headers_for("piotr")).json()
    return {user["username"]: user["id"] for user in users}


@pytest.fixture
def events(monkeypatch):
    sent = []

    async def record(user_ids, event):
        sent.append((event.type.value, sorted(user_ids), event.group_id))

    monkeypatch.setattr(hub, "notify", record)
    return sent


@pytest.fixture
def propose(client, headers_for, ids):
    def create(creator, invitees, threshold=2, name=None):
        body = {
            "name": name or f"Grupa {next(_names)}",
            "threshold": threshold,
            "invitee_ids": [ids[username] for username in invitees],
        }
        return client.post("/groups", headers=headers_for(creator), json=body)

    return create


def _group(client, headers_for, username, group_id):
    return client.get(f"/groups/{group_id}", headers=headers_for(username))


def test_users_lists_every_account(client, auth_header):
    users = client.get("/users", headers=auth_header).json()

    assert [user["username"] for user in users] == ["maciej", "mateusz", "michal", "piotr"]
    assert all(user["online"] is False for user in users)


def test_proposal_accepts_proposer_and_invites_the_others(propose, ids, events):
    response = propose("piotr", ["maciej", "michal"], threshold=3)

    assert response.status_code == 201
    group = response.json()
    assert group["status"] == "proposed"
    assert group["threshold"] == 3
    assert group["member_count"] == 3
    assert group["created_by"] == ids["piotr"]
    assert group["created_by_username"] == "piotr"
    assert group["my_invitation_status"] == "accepted"
    assert group["key_id"] is None
    assert {m["username"]: m["invitation_status"] for m in group["members"]} == {
        "maciej": "pending",
        "michal": "pending",
        "piotr": "accepted",
    }
    assert events == [
        ("group_invitation", sorted([ids["maciej"], ids["michal"]]), group["id"])
    ]


@pytest.mark.parametrize(
    ("invitees", "threshold"),
    [
        (["maciej"], 3),
        (["maciej", "maciej"], 2),
        (["piotr", "maciej"], 2),
    ],
    ids=["threshold above members", "duplicate invitee", "proposer invited"],
)
def test_proposal_rejects_invalid_members(propose, invitees, threshold):
    assert propose("piotr", invitees, threshold).status_code == 422


def test_proposal_rejects_unknown_invitee(client, auth_header):
    body = {"name": "Nieznani", "threshold": 2, "invitee_ids": [999999]}

    assert client.post("/groups", headers=auth_header, json=body).status_code == 422


def test_proposal_rejects_taken_name(propose):
    assert propose("piotr", ["maciej"], name="Zarząd").status_code == 201
    response = propose("mateusz", ["michal"], name="Zarząd")

    assert response.status_code == 409


def test_invitee_sees_pending_invitation(client, headers_for, propose):
    group_id = propose("piotr", ["maciej"]).json()["id"]

    groups = client.get("/groups", headers=headers_for("maciej")).json()
    invited = next(group for group in groups if group["id"] == group_id)

    assert invited["my_invitation_status"] == "pending"
    assert invited["created_by_username"] == "piotr"


def test_outsider_cannot_see_group(client, headers_for, propose):
    group_id = propose("piotr", ["maciej"]).json()["id"]

    assert _group(client, headers_for, "mateusz", group_id).status_code == 404
    assert _group(client, headers_for, "mateusz", 999999).status_code == 404
    groups = client.get("/groups", headers=headers_for("mateusz")).json()
    assert group_id not in [group["id"] for group in groups]


def test_group_is_ready_after_everyone_accepts(client, headers_for, propose, ids, events):
    group_id = propose("piotr", ["maciej", "michal"]).json()["id"]
    events.clear()

    accept = f"/groups/{group_id}/accept"
    assert client.post(accept, headers=headers_for("maciej")).status_code == 204
    assert _group(client, headers_for, "piotr", group_id).json()["status"] == "proposed"
    assert events == []

    assert client.post(accept, headers=headers_for("michal")).status_code == 204
    group = _group(client, headers_for, "piotr", group_id).json()
    assert group["status"] == "ready"
    assert all(m["invitation_status"] == "accepted" for m in group["members"])
    assert events == [("group_ready", [ids["piotr"]], group_id)]


def test_one_decline_ends_the_proposal(client, headers_for, propose, ids, events):
    group_id = propose("piotr", ["maciej", "michal"]).json()["id"]
    events.clear()

    response = client.post(f"/groups/{group_id}/decline", headers=headers_for("maciej"))

    assert response.status_code == 204
    group = _group(client, headers_for, "michal", group_id).json()
    assert group["status"] == "declined"
    assert events == [("group_declined", sorted([ids["piotr"], ids["michal"]]), group_id)]
    late = client.post(f"/groups/{group_id}/accept", headers=headers_for("michal"))
    assert late.status_code == 409


@pytest.mark.parametrize("action", ["accept", "decline"])
def test_answered_invitation_cannot_be_answered_again(client, headers_for, propose, action):
    group_id = propose("piotr", ["maciej", "michal"]).json()["id"]
    client.post(f"/groups/{group_id}/accept", headers=headers_for("maciej"))

    for username in ("maciej", "piotr"):
        response = client.post(f"/groups/{group_id}/{action}", headers=headers_for(username))
        assert response.status_code == 409


@pytest.mark.parametrize("action", ["accept", "decline"])
def test_outsider_cannot_answer_invitation(client, headers_for, propose, action):
    group_id = propose("piotr", ["maciej"]).json()["id"]

    response = client.post(f"/groups/{group_id}/{action}", headers=headers_for("mateusz"))

    assert response.status_code == 404
