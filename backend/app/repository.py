"""Storage interfaces (Protocols) and their in-memory implementations.

To move to PostgreSQL, write classes with the same methods and wire them in ``main.create_app``.
The services depend only on the Protocols.
"""

import threading
from collections import deque
from dataclasses import replace
from itertools import count, islice
from typing import Protocol

from app.models import AuditEntry, Environment, Flag


class FlagRepository(Protocol):
    def get(self, key: str) -> Flag | None: ...

    def list(self, *, env: Environment | None = None, tenant_id: str | None = None) -> list[Flag]:
        """Flags that match every filter, in creation order (oldest first)."""
        ...

    def save(self, flag: Flag) -> None: ...

    def delete(self, key: str) -> None: ...


class AuditRepository(Protocol):
    def add(self, entry: AuditEntry) -> AuditEntry:
        """Store the entry and return it with its ``id`` set."""
        ...

    def list(self, *, flag_key: str | None = None, limit: int) -> list[AuditEntry]:
        """Newest first."""
        ...


class InMemoryFlagRepository:
    """Flags kept in a dict, by key.

    Stored flags are treated as immutable. The service saves a new copy on every write
    (copy-on-write), so a reader never sees a half-applied change.
    """

    def __init__(self) -> None:
        self._flags: dict[str, Flag] = {}

    def get(self, key: str) -> Flag | None:
        # A single dict read is atomic, so no lock is needed. Writes are serialized by FlagService.
        return self._flags.get(key)

    def list(self, *, env: Environment | None = None, tenant_id: str | None = None) -> list[Flag]:
        result = []
        for flag in list(
            self._flags.values()
        ):  # snapshot, so concurrent saves can't break the loop
            if env:  # return only that environment (a new object; storage is untouched)
                flag = replace(flag, environments={env: flag.environments[env]})
            states = flag.environments.values()
            if tenant_id is None or any(tenant_id in s.tenant_overrides for s in states):
                result.append(flag)
        return result  # dicts keep insertion order, so new flags come last

    def save(self, flag: Flag) -> None:
        self._flags[flag.key] = flag

    def delete(self, key: str) -> None:
        self._flags.pop(key, None)


class InMemoryAuditRepository:
    """Append-only, capped log. The oldest entries are dropped once ``max_entries`` is reached."""

    def __init__(self, max_entries: int) -> None:
        self._entries: deque[AuditEntry] = deque(maxlen=max_entries)
        self._ids = count(1)
        self._lock = threading.Lock()

    def add(self, entry: AuditEntry) -> AuditEntry:
        with self._lock:
            stored = replace(entry, id=next(self._ids))
            self._entries.append(stored)
            return stored

    def list(self, *, flag_key: str | None = None, limit: int) -> list[AuditEntry]:
        with self._lock:
            newest_first = reversed(self._entries)
            if flag_key:
                newest_first = (e for e in newest_first if e.flag_key == flag_key)
            # Stops after `limit` matches instead of building the full list.
            return list(islice(newest_first, limit))
