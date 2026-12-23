import pytest

from app.domain.errors import ConflictError, NotFoundError
from app.domain.models import Environment, Status
from app.repositories.memory import InMemoryAuditRepository, InMemoryFlagRepository
from app.services.flag_service import FlagService


@pytest.fixture
def service():
    return FlagService(InMemoryFlagRepository(), InMemoryAuditRepository())


def test_create_flag_starts_off_and_applies_status(service):
    service.create_flag(
        actor="alex",
        key="new-checkout",
        environments={Environment.DEV: Status(enabled=True, tenants=["acme"])},
    )

    assert service.evaluate("new-checkout", Environment.DEV, None) is False
    assert service.evaluate("new-checkout", Environment.DEV, "acme") is True
    assert service.evaluate("new-checkout", Environment.PROD, None) is False


def test_create_duplicate_key_raises_conflict(service):
    service.create_flag(actor="alex", key="f", environments={})

    with pytest.raises(ConflictError):
        service.create_flag(actor="alex", key="f", environments={})


def test_tenant_override_wins_over_global(service):
    service.create_flag(
        actor="alex",
        key="f",
        environments={Environment.PROD: Status(enabled=True, tenants=[])},
    )
    service.update_flag(actor="alex", key="f", env=Environment.PROD, enabled=False, tenants=["123"])

    assert service.evaluate("f", Environment.PROD, None) is True
    assert service.evaluate("f", Environment.PROD, "123") is False
    assert service.evaluate("f", Environment.PROD, "999") is True  # no override -> global


def test_delete_override_falls_back_to_global(service):
    service.create_flag(
        actor="alex",
        key="f",
        environments={Environment.PROD: Status(enabled=True, tenants=["123"])},
    )
    service.delete_override(actor="alex", key="f", env=Environment.PROD, tenants=["123"])

    assert service.evaluate("f", Environment.PROD, "123") is False  # global is off


def test_evaluate_missing_flag_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.evaluate("missing", Environment.DEV, None)


def test_every_mutation_writes_an_audit_entry(service):
    service.create_flag(actor="alex", key="f", environments={})
    service.update_flag(actor="bob", key="f", env=Environment.DEV, enabled=True, tenants=[])

    entries = service.list_audit()  # newest first
    assert [(e.actor, e.action, e.flag_key) for e in entries] == [
        ("bob", "updated", "f"),
        ("alex", "created", "f"),
    ]
