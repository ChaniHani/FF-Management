"""Storage interfaces. Implement these to move to PostgreSQL or Redis."""

from typing import Protocol

from app.domain.models import AuditEntry, Flag


class FlagRepository(Protocol):
    def get(self, key: str) -> Flag | None: ...

    def list_all(self) -> list[Flag]: ...

    def save(self, flag: Flag) -> None: ...

    def delete(self, key: str) -> None: ...


class AuditRepository(Protocol):
    def add(self, entry: AuditEntry) -> None: ...

    def list_all(self) -> list[AuditEntry]: ...  # newest first
