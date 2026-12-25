"""Domain data. Plain dataclasses with no HTTP or storage details."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum


class Environment(StrEnum):
    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class AuditAction(StrEnum):
    CREATED = "created"
    ENVIRONMENT_UPDATED = "environment_updated"  # on/off for everyone or for some tenants
    OVERRIDE_REMOVED = "override_removed"
    DELETED = "deleted"


@dataclass(slots=True)
class EnvironmentState:
    enabled: bool = False  # the value for everyone in this environment
    tenant_overrides: dict[str, bool] = field(default_factory=dict)  # tenant ID -> value

    def evaluate(self, tenant_id: str | None) -> bool:
        """A tenant's own setting wins. Otherwise, use the environment-wide value. O(1)."""
        if tenant_id is not None and tenant_id in self.tenant_overrides:
            return self.tenant_overrides[tenant_id]
        return self.enabled


@dataclass(slots=True)
class Flag:
    key: str
    # Every flag has every environment, so lookups never need a "missing env" branch.
    environments: dict[Environment, EnvironmentState] = field(
        default_factory=lambda: {env: EnvironmentState() for env in Environment}
    )


@dataclass(frozen=True, slots=True)
class AuditEntry:
    actor: str
    action: AuditAction
    flag_key: str
    timestamp: datetime
    environment: Environment | None = None
    tenants: tuple[str, ...] = ()
    enabled: bool | None = None
    id: int = 0  # assigned by the repository
