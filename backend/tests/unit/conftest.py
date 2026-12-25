"""Unit tests: services and repositories in isolation. No HTTP, no FastAPI."""

import pytest

from app.repository import InMemoryAuditRepository, InMemoryFlagRepository
from app.services.audit_service import AuditService
from app.services.flag_service import FlagService


@pytest.fixture
def audit() -> AuditService:
    return AuditService(InMemoryAuditRepository(max_entries=100))


@pytest.fixture
def service(audit: AuditService) -> FlagService:
    return FlagService(InMemoryFlagRepository(), audit)
