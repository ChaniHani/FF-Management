"""The business rules."""

from app.domain.errors import ConflictError, NotFoundError
from app.domain.models import Environment, EnvironmentState, Flag, Status
from app.domain.repositories import AuditRepository, FlagRepository
from app.services.audit import audited


def apply_status(state: EnvironmentState, enabled: bool, tenants: list[str]) -> None:
    if tenants:  # only these tenants
        for tenant in tenants:
            state.tenant_overrides[tenant] = enabled
    else:  # everyone
        state.enabled = enabled


class FlagService:
    def __init__(self, flags: FlagRepository, audit_log: AuditRepository) -> None:
        self.flags = flags
        self.audit_log = audit_log

    def list_flags(self, search: str | None, env: Environment | None, tenant_id: str | None):
        flags = self.flags.list_all()
        if search:
            flags = [f for f in flags if search.lower() in f.key.lower()]
        if env:  # build new objects, so the stored flags are not changed
            flags = [Flag(f.key, {env: f.environments[env]}) for f in flags]
        if tenant_id:  # only flags that have a setting for this tenant
            flags = [
                f for f in flags
                if any(tenant_id in s.tenant_overrides for s in f.environments.values())
            ]
        return flags

    @audited("created")
    def create_flag(self, *, actor: str, key: str, environments: dict[Environment, Status]):
        if self.flags.get(key):  # keys must be unique
            raise ConflictError(f"Flag '{key}' already exists")

        flag = Flag(key, {env: EnvironmentState() for env in Environment})  # all off
        for env, status in environments.items():
            apply_status(flag.environments[env], status.enabled, status.tenants)

        self.flags.save(flag)
        return flag

    @audited("updated")
    def update_flag(
        self, *, actor: str, key: str, env: Environment, enabled: bool, tenants: list[str]
    ):
        flag = self._get(key)
        apply_status(flag.environments[env], enabled, tenants)
        self.flags.save(flag)
        return flag

    @audited("removed tenant from")
    def delete_override(self, *, actor: str, key: str, env: Environment, tenants: list[str]):
        flag = self._get(key)
        for tenant in tenants:
            flag.environments[env].tenant_overrides.pop(tenant, None)
        self.flags.save(flag)

    @audited("deleted")
    def delete_flag(self, *, actor: str, key: str):
        self._get(key)
        self.flags.delete(key)

    def evaluate(self, key: str, env: Environment, tenant_id: str | None) -> bool:
        state = self._get(key).environments[env]
        # A tenant override wins over the environment-wide value, if one exists.
        if tenant_id and tenant_id in state.tenant_overrides:
            return state.tenant_overrides[tenant_id]
        return state.enabled

    def list_audit(self):
        return self.audit_log.list_all()

    def _get(self, key: str) -> Flag:
        flag = self.flags.get(key)
        if not flag:
            raise NotFoundError(f"Flag '{key}' not found")
        return flag
