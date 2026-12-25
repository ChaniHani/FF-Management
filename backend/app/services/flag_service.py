"""Flag business rules: create, change, delete, and evaluate flags.

Writes use copy-on-write. Each change builds a new Flag and saves it, so readers (the evaluate
path) never take a lock and never see a half-applied change. ``@audited`` runs each write and its
audit entry under ``write_lock``, so two writes can't interleave and lose an update. With a
database, this lock becomes a transaction plus a unique constraint or row lock.

Logs never contain the user's name (personal data, and free text). The audit log has it.
"""

import logging
import threading
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from app.errors import ConflictError, NotFoundError
from app.models import AuditAction, Environment, EnvironmentState, Flag
from app.repository import FlagRepository
from app.services.audit_service import AuditDetails, AuditService, audited

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class EnvironmentChange:
    """On/off for one environment. No tenants means everyone; otherwise only those tenants."""

    enabled: bool
    tenants: Sequence[str] = ()


def _clone_flag(flag: Flag) -> Flag:
    """Deep copy of a flag. Writes change the copy and save it, so readers never see a half-done change."""
    return Flag(
        key=flag.key,
        environments={
            env: EnvironmentState(state.enabled, dict(state.tenant_overrides))
            for env, state in flag.environments.items()
        },
    )


def _apply_change(state: EnvironmentState, change: EnvironmentChange) -> None:
    """The main rule: no tenants -> set the value for everyone; tenants -> set an override for each."""
    if change.tenants:
        state.tenant_overrides.update(dict.fromkeys(change.tenants, change.enabled))
    else:
        state.enabled = change.enabled


class FlagService:
    def __init__(self, flags: FlagRepository, audit: AuditService) -> None:
        self._flags = flags
        self.audit = audit  # used by @audited
        self.write_lock = threading.Lock()  # used by @audited

    # ---- reads -------------------------------------------------------------------------------

    def get_flag(self, key: str) -> Flag:
        flag = self._flags.get(key)
        if flag is None:
            logger.warning("flag not found key=%s", key)
            raise NotFoundError(f"Flag '{key}' not found")
        return flag

    def list_flags(
        self, *, env: Environment | None = None, tenant_id: str | None = None
    ) -> list[Flag]:
        return self._flags.list(env=env, tenant_id=tenant_id)

    def evaluate(self, key: str, env: Environment, tenant_id: str | None = None) -> bool:
        """Is the flag on? Hot path: one dict lookup and one override lookup. No lock, no audit."""
        enabled = self.get_flag(key).environments[env].evaluate(tenant_id)
        # DEBUG, not INFO: this runs on every check from every service.
        logger.debug("evaluated key=%s env=%s tenant=%s enabled=%s", key, env, tenant_id, enabled)
        return enabled

    # ---- writes (every one is @audited, which also holds the write lock) ----------------------

    @audited(action=AuditAction.CREATED)
    def create_flag(
        self,
        *,
        actor: str,
        key: str,
        environments: Mapping[Environment, EnvironmentChange] | None = None,
    ) -> Flag:
        if self._flags.get(key) is not None:
            logger.warning("create rejected, key exists key=%s", key)
            raise ConflictError(f"Flag '{key}' already exists")

        flag = Flag(key=key)  # every environment starts off
        for env, change in (environments or {}).items():
            _apply_change(flag.environments[env], change)
        self._flags.save(flag)
        logger.info("flag created key=%s", key)
        return flag

    @audited(
        action=AuditAction.ENVIRONMENT_UPDATED,
        details=lambda env, change: AuditDetails(
            environment=env, tenants=change.tenants, enabled=change.enabled
        ),
    )
    def set_environment(
        self, *, actor: str, key: str, env: Environment, change: EnvironmentChange
    ) -> Flag:
        flag = _clone_flag(self.get_flag(key))
        _apply_change(flag.environments[env], change)
        self._flags.save(flag)
        logger.info(
            "environment updated key=%s env=%s enabled=%s tenants=%s",
            key,
            env,
            change.enabled,
            list(change.tenants) or "everyone",
        )
        return flag

    @audited(
        action=AuditAction.OVERRIDE_REMOVED,
        details=lambda env, tenant_id: AuditDetails(environment=env, tenants=[tenant_id]),
    )
    def remove_override(self, *, actor: str, key: str, env: Environment, tenant_id: str) -> None:
        flag = _clone_flag(self.get_flag(key))
        if flag.environments[env].tenant_overrides.pop(tenant_id, None) is None:
            logger.warning("override not found key=%s env=%s tenant=%s", key, env, tenant_id)
            raise NotFoundError(f"Tenant '{tenant_id}' has no override for '{key}' in {env}")
        self._flags.save(flag)
        logger.info("override removed key=%s env=%s tenant=%s", key, env, tenant_id)

    @audited(action=AuditAction.DELETED)
    def delete_flag(self, *, actor: str, key: str) -> None:
        self.get_flag(key)  # raises NotFoundError if it does not exist
        self._flags.delete(key)
        logger.info("flag deleted key=%s", key)
