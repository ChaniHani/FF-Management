from datetime import UTC, datetime
from functools import wraps

from app.domain.models import AuditEntry


def audited(action: str):
    """Decorator: after the method succeeds, write one audit entry."""

    def decorator(method):
        @wraps(method)
        def wrapper(self, *, actor, key, **details):
            # If this raises an error, we stop here and nothing is logged.
            result = method(self, actor=actor, key=key, **details)

            self.audit_log.add(
                AuditEntry(
                    actor=actor,
                    action=action,
                    flag_key=key,
                    environment=details.get("env"),
                    tenants=details.get("tenants", []),
                    details=details,
                    timestamp=datetime.now(UTC),
                )
            )
            return result

        return wrapper

    return decorator
