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

from server.app.config import settings  # noqa: E402
from server.app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_header(client):
    credentials = {"username": "piotr", "password": settings.seed_password}
    response = client.post("/auth/login", json=credentials)
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TEST_DIR, ignore_errors=True)
