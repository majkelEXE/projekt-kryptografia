"""Startup, seed data and placeholder responses of every planned endpoint."""

import pytest
from sqlalchemy import inspect, select
from starlette.websockets import WebSocketDisconnect

from server.app.database import SessionLocal, engine
from server.app.models import User
from server.app.seed import SEED_USERNAMES

PROTECTED_ENDPOINTS = [
    ("GET", "/me"),
    ("GET", "/users"),
    ("POST", "/groups"),
    ("GET", "/groups"),
    ("GET", "/groups/1"),
    ("POST", "/groups/1/accept"),
    ("POST", "/groups/1/decline"),
    ("POST", "/groups/1/generate"),
    ("GET", "/groups/1/my-share"),
    ("POST", "/groups/1/shares/ack"),
    ("POST", "/sign-requests"),
    ("GET", "/sign-requests?role=incoming"),
    ("GET", "/sign-requests/1"),
    ("POST", "/sign-requests/1/approve"),
    ("POST", "/sign-requests/1/reject"),
    ("POST", "/sign-requests/1/cancel"),
    ("GET", "/sign-requests/1/signature"),
]

AUTH_HEADER = {"Authorization": "Bearer placeholder-token"}


def _template(path: str) -> str:
    path = path.split("?")[0]
    return path.replace("/groups/1", "/groups/{group_id}").replace(
        "/sign-requests/1", "/sign-requests/{request_id}"
    )


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_tables_are_created(client):
    assert set(inspect(engine).get_table_names()) == {
        "users",
        "groups",
        "group_members",
        "sign_requests",
        "sign_responses",
    }


def test_predefined_accounts_are_seeded(client):
    with SessionLocal() as db:
        usernames = db.scalars(select(User.username)).all()

    assert sorted(usernames) == sorted(SEED_USERNAMES)


def test_api_matches_the_planned_endpoints(client):
    paths = client.get("/openapi.json").json()["paths"]
    actual = {
        (method.upper(), path)
        for path, operations in paths.items()
        for method in operations
        if path != "/health"
    }
    planned = {(method, _template(path)) for method, path in PROTECTED_ENDPOINTS}
    planned.add(("POST", "/auth/login"))

    assert actual == planned


@pytest.mark.parametrize(("method", "path"), PROTECTED_ENDPOINTS)
def test_protected_endpoint_requires_token(client, method, path):
    assert client.request(method, path).status_code == 401


@pytest.mark.parametrize(("method", "path"), PROTECTED_ENDPOINTS)
def test_protected_endpoint_is_a_placeholder(client, method, path):
    assert client.request(method, path, headers=AUTH_HEADER).status_code == 501


def test_login_is_a_placeholder(client):
    response = client.post("/auth/login", json={"username": "piotr", "password": "x"})

    assert response.status_code == 501


def test_websocket_is_a_placeholder(client):
    with pytest.raises(WebSocketDisconnect) as closed:
        with client.websocket_connect("/ws", headers=AUTH_HEADER) as websocket:
            websocket.receive_text()

    assert closed.value.code == 1011
