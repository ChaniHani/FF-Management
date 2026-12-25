from datetime import UTC, datetime

from app.models import AuditAction, AuditEntry, Environment, Flag
from app.repository import InMemoryAuditRepository, InMemoryFlagRepository

DEV, PROD = Environment.DEV, Environment.PROD


def flag(key, **overrides):
    f = Flag(key=key)
    for env, tenants in overrides.items():
        f.environments[Environment(env)].tenant_overrides.update(dict.fromkeys(tenants, True))
    return f


def keys(flags):
    return [f.key for f in flags]


def make_repo():
    repo = InMemoryFlagRepository()
    for f in [
        flag("checkout-v2", prod=["acme"]),
        flag("dark-mode", dev=["acme", "globex"]),
        flag("beta-search"),
    ]:
        repo.save(f)
    return repo


def test_list_keeps_creation_order():
    repo = make_repo()
    repo.save(flag("checkout-v2"))  # updating a flag keeps its place
    repo.save(flag("alpha"))  # a new flag goes last, whatever its key
    assert keys(repo.list()) == ["checkout-v2", "dark-mode", "beta-search", "alpha"]


def test_env_filter_projects_to_one_environment_without_mutating_storage():
    repo = make_repo()
    result = repo.list(env=PROD)
    assert all(list(f.environments) == [PROD] for f in result)
    assert len(repo.get("checkout-v2").environments) == len(Environment)


def test_tenant_filter_uses_any_environment():
    assert keys(make_repo().list(tenant_id="acme")) == ["checkout-v2", "dark-mode"]


def test_tenant_and_env_filter_require_override_in_that_env():
    assert keys(make_repo().list(tenant_id="acme", env=PROD)) == ["checkout-v2"]


def test_tenant_filter_follows_saves_and_deletes():
    repo = make_repo()
    repo.save(flag("dark-mode"))  # overrides removed
    assert keys(repo.list(tenant_id="globex")) == []

    repo.delete("checkout-v2")
    assert keys(repo.list(tenant_id="acme")) == []
    assert repo.get("checkout-v2") is None


def entry(key):
    return AuditEntry(
        actor="a", action=AuditAction.CREATED, flag_key=key, timestamp=datetime.now(UTC)
    )


def test_audit_is_newest_first_with_ids_and_limit():
    repo = InMemoryAuditRepository(max_entries=10)
    for key in "abc":
        repo.add(entry(key))

    result = repo.list(limit=2)
    assert [(e.id, e.flag_key) for e in result] == [(3, "c"), (2, "b")]


def test_audit_filters_by_flag_key():
    repo = InMemoryAuditRepository(max_entries=10)
    for key in "abab":
        repo.add(entry(key))
    assert [e.id for e in repo.list(flag_key="a", limit=10)] == [3, 1]


def test_audit_drops_oldest_beyond_cap():
    repo = InMemoryAuditRepository(max_entries=2)
    for key in "abc":
        repo.add(entry(key))
    assert [e.flag_key for e in repo.list(limit=10)] == ["c", "b"]
