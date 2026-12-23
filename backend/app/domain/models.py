"""All the data. On/off and tenant IDs are stored in EnvironmentState."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field

# Flag keys and tenant IDs: letters, digits, "-" and "_" (safe to put in a URL).
Name = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]+$")]


class Environment(StrEnum):
    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class Status(BaseModel):
    """What the user sends: on or off, for everyone or only for some tenants."""

    enabled: bool
    tenants: list[Name] = []  # empty = everyone


@dataclass
class EnvironmentState:
    """What we store for one environment."""

    enabled: bool = False  # on/off for everyone
    tenant_overrides: dict[str, bool] = field(default_factory=dict)  # tenant ID -> on/off


@dataclass
class Flag:
    key: str
    environments: dict[Environment, EnvironmentState]


@dataclass
class AuditEntry:
    actor: str
    action: str
    flag_key: str
    environment: str | None
    tenants: list[str]
    details: dict
    timestamp: datetime
