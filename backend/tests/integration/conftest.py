"""Integration tests: the full app wiring (routers -> services -> repositories), in process."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client() -> TestClient:
    # A new app per test, so no state leaks between tests.
    return TestClient(create_app(Settings()), headers={"X-User-Name": "alex"})
