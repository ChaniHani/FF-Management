import threading

import pytest

from app.errors import ConflictError, NotFoundError
from app.models import AuditAction, Environment
from app.services.flag_service import EnvironmentChange

DEV, PROD = Environment.DEV, Environment.PROD


def create(service, key="f", **envs):
    return service.create_flag(
        actor="alex", key=key, environments={Environment(e): c for e, c in envs.items()}
    )


# ---- evaluation rule ---------------------------------------------------------------------------


def test_new_flag_is_off_everywhere(service):
    create(service)
    for env in Environment:
        assert service.evaluate("f", env) is False


def test_create_applies_environment_and_tenant_values(service):
    create(service, dev=EnvironmentChange(True), prod=EnvironmentChange(True, ("acme",)))

    assert service.evaluate("f", DEV) is True
    assert service.evaluate("f", PROD) is False
    assert service.evaluate("f", PROD, "acme") is True


@pytest.mark.parametrize(
    ("default", "override", "tenant", "expected"),
    [
        (True, False, "acme", False),  # override wins (off)
        (False, True, "acme", True),  # override wins (on)
        (True, False, "other", True),  # no override -> environment value
        (True, False, None, True),  # no tenant given -> environment value
    ],
)
def test_tenant_override_wins_over_environment_default(
    service, default, override, tenant, expected
):
    create(service, prod=EnvironmentChange(default))
    service.set_environment(
        actor="alex", key="f", env=PROD, change=EnvironmentChange(override, ("acme",))
    )

    assert service.evaluate("f", PROD, tenant) is expected


def test_environments_are_independent(service):
    create(service, prod=EnvironmentChange(True, ("acme",)))
    assert service.evaluate("f", DEV, "acme") is False


def test_setting_default_keeps_existing_overrides(service):
    create(service, prod=EnvironmentChange(False, ("acme",)))
    service.set_environment(actor="alex", key="f", env=PROD, change=EnvironmentChange(True))

    assert service.evaluate("f", PROD, "acme") is False
    assert service.evaluate("f", PROD, "other") is True


def test_remove_override_falls_back_to_default(service):
    create(service, prod=EnvironmentChange(True, ("acme",)))
    service.remove_override(actor="alex", key="f", env=PROD, tenant_id="acme")

    assert service.evaluate("f", PROD, "acme") is False  # environment value is off


# ---- errors ------------------------------------------------------------------------------------


def test_duplicate_key_raises_conflict_and_keeps_original(service):
    create(service, dev=EnvironmentChange(True))
    with pytest.raises(ConflictError):
        create(service)
    assert service.evaluate("f", DEV) is True


@pytest.mark.parametrize(
    "call",
    [
        lambda s: s.evaluate("missing", DEV),
        lambda s: s.get_flag("missing"),
        lambda s: s.delete_flag(actor="a", key="missing"),
        lambda s: s.set_environment(
            actor="a", key="missing", env=DEV, change=EnvironmentChange(True)
        ),
        lambda s: s.remove_override(actor="a", key="missing", env=DEV, tenant_id="t"),
    ],
)
def test_missing_flag_raises_not_found(service, call):
    with pytest.raises(NotFoundError):
        call(service)


def test_remove_unknown_override_raises_not_found(service):
    create(service)
    with pytest.raises(NotFoundError):
        service.remove_override(actor="alex", key="f", env=DEV, tenant_id="nobody")


def test_failed_write_is_not_audited(service, audit):
    with pytest.raises(NotFoundError):
        service.delete_flag(actor="alex", key="missing")
    assert audit.list() == []


# ---- copy-on-write and concurrency -------------------------------------------------------------


def test_returned_flag_is_a_snapshot(service):
    before = create(service)
    service.set_environment(actor="alex", key="f", env=DEV, change=EnvironmentChange(True))

    assert before.environments[DEV].enabled is False  # earlier reads don't change under you
    assert service.get_flag("f").environments[DEV].enabled is True


def test_concurrent_creates_with_same_key_produce_one_flag(service, audit):
    errors = []

    def attempt():
        try:
            create(service)
        except ConflictError as e:
            errors.append(e)

    threads = [threading.Thread(target=attempt) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(errors) == 19
    assert [e.action for e in audit.list()] == [AuditAction.CREATED]


def test_concurrent_tenant_updates_are_not_lost(service):
    create(service)
    tenants = [f"t{i}" for i in range(50)]
    threads = [
        threading.Thread(
            target=service.set_environment,
            kwargs={"actor": "a", "key": "f", "env": DEV, "change": EnvironmentChange(True, (t,))},
        )
        for t in tenants
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert set(service.get_flag("f").environments[DEV].tenant_overrides) == set(tenants)


# ---- audit -------------------------------------------------------------------------------------


def test_every_change_writes_one_audit_entry(service, audit):
    create(service)
    service.set_environment(
        actor="bob", key="f", env=PROD, change=EnvironmentChange(True, ("acme",))
    )
    service.remove_override(actor="bob", key="f", env=PROD, tenant_id="acme")
    service.delete_flag(actor="carol", key="f")

    entries = audit.list()  # newest first
    assert [(e.actor, e.action) for e in entries] == [
        ("carol", AuditAction.DELETED),
        ("bob", AuditAction.OVERRIDE_REMOVED),
        ("bob", AuditAction.ENVIRONMENT_UPDATED),
        ("alex", AuditAction.CREATED),
    ]
    env_update = entries[2]
    assert (env_update.environment, env_update.tenants, env_update.enabled) == (
        PROD,
        ("acme",),
        True,
    )


def test_evaluate_is_not_audited(service, audit):
    create(service)
    service.evaluate("f", DEV)
    assert len(audit.list()) == 1


# ---- logging -----------------------------------------------------------------------------------


def test_changes_are_logged_without_the_user_name(service, caplog):
    caplog.set_level("INFO", logger="app")
    create(service)
    service.set_environment(
        actor="bob", key="f", env=PROD, change=EnvironmentChange(True, ("acme",))
    )
    with pytest.raises(ConflictError):
        create(service)

    messages = [(r.levelname, r.getMessage()) for r in caplog.records]
    assert messages == [
        ("INFO", "flag created key=f"),
        ("INFO", "environment updated key=f env=prod enabled=True tenants=['acme']"),
        ("WARNING", "create rejected, key exists key=f"),
    ]


def test_evaluate_logs_only_at_debug(service, caplog):
    create(service)
    caplog.set_level("INFO", logger="app")
    caplog.clear()  # drop the "flag created" record
    service.evaluate("f", DEV)
    assert caplog.records == []
