"""The @audited decorator: exact fields per action, and what happens when something goes wrong."""

import threading

import pytest

from app.errors import ConflictError, NotFoundError
from app.models import AuditAction, Environment
from app.services.audit_service import AuditDetails, audited
from app.services.flag_service import EnvironmentChange, FlagService

PROD = Environment.PROD


def recorded(audit):
    """Every field except the generated id and timestamp, oldest first."""
    return [
        (e.actor, e.action, e.flag_key, e.environment, e.tenants, e.enabled)
        for e in reversed(audit.list())
    ]


def test_each_action_records_its_exact_fields(service, audit):
    service.create_flag(actor="alex", key="f", environments={PROD: EnvironmentChange(True, ("x",))})
    service.set_environment(
        actor="bob", key="f", env=PROD, change=EnvironmentChange(False, ("acme", "globex"))
    )
    service.set_environment(actor="bob", key="f", env=PROD, change=EnvironmentChange(True))
    service.remove_override(actor="carol", key="f", env=PROD, tenant_id="acme")
    service.delete_flag(actor="dan", key="f")

    assert recorded(audit) == [
        ("alex", AuditAction.CREATED, "f", None, (), None),
        ("bob", AuditAction.ENVIRONMENT_UPDATED, "f", PROD, ("acme", "globex"), False),
        ("bob", AuditAction.ENVIRONMENT_UPDATED, "f", PROD, (), True),
        ("carol", AuditAction.OVERRIDE_REMOVED, "f", PROD, ("acme",), None),
        ("dan", AuditAction.DELETED, "f", None, (), None),
    ]


def test_no_failed_write_is_audited(service, audit):
    service.create_flag(actor="alex", key="f")
    before = recorded(audit)

    with pytest.raises(ConflictError):
        service.create_flag(actor="alex", key="f")
    with pytest.raises(NotFoundError):
        service.set_environment(actor="a", key="nope", env=PROD, change=EnvironmentChange(True))
    with pytest.raises(NotFoundError):
        service.remove_override(actor="a", key="f", env=PROD, tenant_id="nobody")
    with pytest.raises(NotFoundError):
        service.delete_flag(actor="a", key="nope")

    assert recorded(audit) == before


def test_only_write_methods_are_decorated():
    decorated = {name for name, f in vars(FlagService).items() if hasattr(f, "__wrapped__")}
    assert decorated == {"create_flag", "set_environment", "remove_override", "delete_flag"}


def test_renamed_parameter_fails_at_definition_not_silently():
    with pytest.raises(TypeError, match=r"has no parameter \['env'\]"):

        class Service:
            @audited(
                action=AuditAction.ENVIRONMENT_UPDATED,
                details=lambda env: AuditDetails(environment=env),
            )
            def write(self, *, actor, key, environment): ...  # was "env"


def test_failing_details_builder_stops_the_write(audit):
    class Service:
        def __init__(self):
            self.audit = audit
            self.write_lock = threading.Lock()
            self.written = False

        @audited(
            action=AuditAction.ENVIRONMENT_UPDATED,
            details=lambda change: AuditDetails(enabled=change.no_such_field),
        )
        def write(self, *, actor, key, change):
            self.written = True

    service = Service()
    with pytest.raises(AttributeError):
        service.write(actor="alex", key="f", change=EnvironmentChange(True))

    assert service.written is False
    assert audit.list() == []


def test_parameter_defaults_reach_the_details_builder(audit):
    class Service:
        def __init__(self):
            self.audit = audit
            self.write_lock = threading.Lock()

        @audited(
            action=AuditAction.ENVIRONMENT_UPDATED,
            details=lambda env: AuditDetails(environment=env),
        )
        def write(self, *, actor, key, env=PROD):
            return "result"

    assert Service().write(actor="alex", key="f") == "result"  # the return value passes through
    assert recorded(audit) == [("alex", AuditAction.ENVIRONMENT_UPDATED, "f", PROD, (), None)]


def test_entry_is_written_before_the_next_write_can_start(service, audit, monkeypatch):
    """Otherwise two parallel writes could be audited in the opposite order to the changes."""
    lock_held = []
    record = audit.record

    def spy(**fields):
        lock_held.append(service.write_lock.locked())
        return record(**fields)

    monkeypatch.setattr(audit, "record", spy)
    service.create_flag(actor="alex", key="f")
    service.set_environment(actor="alex", key="f", env=PROD, change=EnvironmentChange(True))
    service.delete_flag(actor="alex", key="f")

    assert lock_held == [True, True, True]
