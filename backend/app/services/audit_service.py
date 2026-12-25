"""Audit log: records who changed what. Knows nothing about flag rules.

``AuditService`` stores and lists entries. ``@audited`` marks a write method, so that each
successful call records one entry.
"""

import inspect
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import wraps
from typing import Any, Concatenate, Protocol

from app.models import AuditAction, AuditEntry, Environment
from app.repository import AuditRepository


class AuditService:
    def __init__(self, repository: AuditRepository) -> None:
        self._repository = repository

    def record(
        self,
        *,
        actor: str,
        action: AuditAction,
        flag_key: str,
        environment: Environment | None = None,
        tenants: Sequence[str] = (),
        enabled: bool | None = None,
    ) -> AuditEntry:
        return self._repository.add(
            AuditEntry(
                actor=actor,
                action=action,
                flag_key=flag_key,
                environment=environment,
                tenants=tuple(tenants),
                enabled=enabled,
                timestamp=datetime.now(UTC),
            )
        )

    def list(self, *, flag_key: str | None = None, limit: int = 50) -> list[AuditEntry]:
        return self._repository.list(flag_key=flag_key, limit=limit)


@dataclass(frozen=True, slots=True)
class AuditDetails:
    """The optional fields of an audit entry. A misspelled field name is a TypeError."""

    environment: Environment | None = None
    tenants: Sequence[str] = ()
    enabled: bool | None = None


class HasAudit(Protocol):
    """What ``@audited`` needs from the class it is used in."""

    audit: AuditService
    write_lock: threading.Lock


def audited[S: HasAudit, **P, R](
    *, action: AuditAction, details: Callable[..., AuditDetails] = lambda: AuditDetails()
) -> Callable[[Callable[Concatenate[S, P], R]], Callable[Concatenate[S, P], R]]:
    """Record one audit entry after the decorated method succeeds. If it raises, record nothing.

    The method and its entry run together under ``self.write_lock``. So writes happen one at a time,
    and the audit log is always in the same order as the changes. The method must not take the lock.

    The method must have ``actor`` and ``key`` parameters. ``details`` builds the other fields, and
    receives the method's arguments by name: ``details=lambda env: AuditDetails(environment=env)``.

    Mistakes are loud, never a silently missing field:
    - a name the method does not have (e.g. after a rename) fails when the module is imported;
    - ``details`` runs before the method, so if it fails, nothing has been changed yet.
    """
    wanted = tuple(inspect.signature(details).parameters)

    def decorator(method: Callable[Concatenate[S, P], R]) -> Callable[Concatenate[S, P], R]:
        signature = inspect.signature(method)
        missing = {"actor", "key", *wanted} - signature.parameters.keys()
        if missing:
            raise TypeError(f"@audited: {method.__qualname__} has no parameter {sorted(missing)}")

        @wraps(method)
        def wrapper(self: S, *args: P.args, **kwargs: P.kwargs) -> R:
            bound = signature.bind(self, *args, **kwargs)
            bound.apply_defaults()
            arguments: dict[str, Any] = bound.arguments
            extra = details(**{name: arguments[name] for name in wanted})

            with self.write_lock:
                result = method(self, *args, **kwargs)
                self.audit.record(
                    actor=arguments["actor"],
                    action=action,
                    flag_key=arguments["key"],
                    environment=extra.environment,
                    tenants=extra.tenants,
                    enabled=extra.enabled,
                )
            return result

        return wrapper

    return decorator
