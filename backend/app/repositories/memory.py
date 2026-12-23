"""In-memory storage. Everything is lost when the server restarts."""

from app.domain.models import AuditEntry, Flag


class InMemoryFlagRepository:
    def __init__(self) -> None:
        self._flags: dict[str, Flag] = {}

    def get(self, key: str) -> Flag | None:
        return self._flags.get(key)

    def list_all(self) -> list[Flag]:
        return list(self._flags.values())

    def save(self, flag: Flag) -> None:
        self._flags[flag.key] = flag

    def delete(self, key: str) -> None:
        del self._flags[key]


class InMemoryAuditRepository:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def add(self, entry: AuditEntry) -> None:
        self._entries.append(entry)

    def list_all(self) -> list[AuditEntry]:
        return self._entries[::-1]  # reversed: newest first
