from urllib.parse import unquote

from fastapi import Header

from app.repositories.memory import InMemoryAuditRepository, InMemoryFlagRepository
from app.services.flag_service import FlagService

# One shared service. To change the storage, change it here.
service = FlagService(InMemoryFlagRepository(), InMemoryAuditRepository())


def get_user(x_user_name: str = Header("demo-user")) -> str:
    """Who is doing the action, for the audit log. This is not real login."""
    return unquote(x_user_name)  # the UI encodes the name, so any language works
