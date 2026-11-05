"""Login with seeded accounts and JWT validation of protected endpoints."""

from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import select

from server.app.core import security
from server.app.core.config import settings
from server.app.core.database import SessionLocal
from server.app.models import User


def _user_id(username: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(User.id).where(User.username == username))


def _token(claims: dict, secret: str = settings.jwt_secret) -> str:
    return jwt.encode(claims, secret, algorithm="HS256")


def _valid_claims(**overrides) -> dict:
    now = datetime.now(UTC)
    claims = {"sub": str(_user_id("piotr")), "iat": now, "exp": now + timedelta(minutes=5)}
    claims.update(overrides)
    return claims


def test_login_issues_token_for_the_user(client):
    credentials = {"username": "maciej", "password": settings.seed_password}
    response = client.post("/auth/login", json=credentials)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    claims = jwt.decode(body["access_token"], settings.jwt_secret, algorithms=["HS256"])
    assert claims["sub"] == str(_user_id("maciej"))
    assert claims["exp"] - claims["iat"] == settings.jwt_expire_minutes * 60


@pytest.mark.parametrize(
    ("username", "password"),
    [("maciej", "wrong-password"), ("nobody", settings.seed_password)],
    ids=["wrong password", "unknown username"],
)
def test_login_rejects_bad_credentials_with_the_same_message(client, username, password):
    response = client.post("/auth/login", json={"username": username, "password": password})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid username or password"}


def test_unknown_username_still_verifies_a_password(client, monkeypatch):
    calls = []
    real_verify = security.verify_password

    def counting_verify(password_hash, password):
        calls.append(password_hash)
        return real_verify(password_hash, password)

    monkeypatch.setattr(security, "verify_password", counting_verify)
    client.post("/auth/login", json={"username": "nobody", "password": "x"})

    assert len(calls) == 1


@pytest.mark.parametrize("password", ["", "x" * 257], ids=["empty", "too long"])
def test_login_validates_password_length(client, password):
    response = client.post("/auth/login", json={"username": "maciej", "password": password})

    assert response.status_code == 422


def test_me_returns_the_logged_in_user(client, auth_header):
    response = client.get("/me", headers=auth_header)

    assert response.status_code == 200
    assert response.json() == {"id": _user_id("piotr"), "username": "piotr", "online": False}


@pytest.mark.parametrize(
    "make_token",
    [
        lambda: _token(_valid_claims(exp=datetime.now(UTC) - timedelta(seconds=1))),
        lambda: _token(_valid_claims(), secret="another-secret-of-at-least-32-characters"),
        lambda: jwt.encode(_valid_claims(), None, algorithm="none"),
        lambda: _token({k: v for k, v in _valid_claims().items() if k != "exp"}),
        lambda: _token(_valid_claims(sub="piotr")),
        lambda: _token(_valid_claims(sub="999999")),
        lambda: "not-a-jwt",
    ],
    ids=[
        "expired",
        "wrong secret",
        "unsigned",
        "without expiry",
        "non-numeric subject",
        "unknown user",
        "malformed",
    ],
)
def test_protected_endpoint_rejects_invalid_token(client, make_token):
    response = client.get("/me", headers={"Authorization": f"Bearer {make_token()}"})

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
