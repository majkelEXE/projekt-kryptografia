"""Isolated configuration and a test client shared by the server tests."""

import os
import shutil
import tempfile
from pathlib import Path

import pytest

_TEST_DIR = Path(tempfile.mkdtemp(prefix="sss-server-tests-"))

# Settings are read once at import time, so these must be set before the app is imported.
os.environ["SSS_DATABASE_PATH"] = str(_TEST_DIR / "test.db")
os.environ["SSS_JWT_SECRET"] = "test-jwt-secret-of-at-least-32-characters"
os.environ["SSS_SEED_PASSWORD"] = "test-seed-password"

from fastapi.testclient import TestClient  # noqa: E402

from server.app.core.config import settings  # noqa: E402
from server.app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def headers_for(client):
    """Return the Authorization header of a seeded account, logging in once per user."""
    cache = {}

    def login(username):
        if username not in cache:
            credentials = {"username": username, "password": settings.seed_password}
            token = client.post("/auth/login", json=credentials).json()["access_token"]
            cache[username] = {"Authorization": f"Bearer {token}"}
        return cache[username]

    return login


@pytest.fixture(scope="session")
def auth_header(headers_for):
    return headers_for("piotr")


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TEST_DIR, ignore_errors=True)
