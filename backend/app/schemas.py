"""HTTP contract: request and response models (Pydantic v2).

Inputs are validated strictly at the edge, so the service can trust its arguments.
Read models are built from domain dataclasses with ``model_validate(obj, from_attributes=True)``.
"""

from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
)

from app.models import AuditAction, Environment

FLAG_KEY_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9_-]*$"
TENANT_ID_PATTERN = r"^[A-Za-z0-9_-]+$"
MAX_NAME_LENGTH = 64  # flag keys, tenant IDs and user names
MAX_TENANTS_PER_REQUEST = 100

FlagKey = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_NAME_LENGTH, pattern=FLAG_KEY_PATTERN),
    Field(description="Letters, digits, '-' and '_'; case-sensitive", examples=["new-checkout"]),
]
TenantId = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_NAME_LENGTH, pattern=TENANT_ID_PATTERN),
    Field(examples=["acme"]),
]


def _dedupe(tenants: list[str]) -> list[str]:
    return list(dict.fromkeys(tenants))  # keeps the order


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid")  # typos in field names become 422, not silent no-ops


# ---- requests --------------------------------------------------------------------------------


class EnvironmentUpdate(_Input):
    """On/off for one environment. Empty ``tenants`` = everyone; otherwise only those tenants."""

    enabled: StrictBool = Field(examples=[True])  # only true / false, not "yes" or 1
    tenants: Annotated[
        list[TenantId], Field(max_length=MAX_TENANTS_PER_REQUEST), AfterValidator(_dedupe)
    ] = Field(default_factory=list, examples=[["acme", "globex"]])


class FlagCreate(_Input):
    key: FlagKey
    environments: dict[Environment, EnvironmentUpdate] = Field(
        default_factory=dict,
        description="Environments not listed start off.",
        examples=[{"dev": {"enabled": True}, "prod": {"enabled": False, "tenants": ["acme"]}}],
    )


# ---- responses -------------------------------------------------------------------------------


class _Read(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class EnvironmentStateRead(_Read):
    enabled: bool
    tenant_overrides: dict[str, bool] = Field(examples=[{"acme": True}])


class FlagRead(_Read):
    key: str = Field(examples=["new-checkout"])
    environments: dict[Environment, EnvironmentStateRead]


class AuditEntryRead(_Read):
    id: int
    actor: str = Field(examples=["alex"])
    action: AuditAction
    flag_key: str
    environment: Environment | None
    tenants: list[str]
    enabled: bool | None
    timestamp: datetime


class FieldError(BaseModel):
    field: str = Field(examples=["body.key"])
    message: str


class ErrorResponse(BaseModel):
    detail: str = Field(examples=["Flag 'new-checkout' not found"])
    errors: list[FieldError] | None = None
