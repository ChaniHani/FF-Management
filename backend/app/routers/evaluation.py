"""Evaluation API: the endpoint other services call to ask "is this flag on?".

    GET /flags/{key}/evaluate?env=<dev|staging|prod>[&tenant_id=<id>]   ->  true | false

Read-only hot path: one dict lookup, no lock, not audited. The dashboard does not use it.
"""

from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.dependencies import FlagServiceDep
from app.models import Environment
from app.schemas import ErrorResponse, FlagKey, TenantId

router = APIRouter(prefix="/flags", tags=["evaluation"])


@router.get(
    "/{key}/evaluate",
    response_model=bool,
    summary="Evaluate one flag (called by services)",
    responses={
        status.HTTP_200_OK: {
            "description": "`true` if the flag is on, `false` if off",
            "content": {"application/json": {"example": True}},
        },
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "No flag with this key"},
    },
)
def evaluate_flag(
    key: Annotated[FlagKey, Path(description="Flag key")],
    service: FlagServiceDep,
    env: Annotated[Environment, Query(description="Required: dev, staging or prod")],
    tenant_id: Annotated[
        TenantId | None,
        Query(description="Optional. If this tenant has its own setting, that setting wins."),
    ] = None,
) -> bool:
    """Returns only `true` or `false`.

    A tenant override for `tenant_id` in `env` wins; otherwise the environment-wide value is used.
    """
    return service.evaluate(key, env, tenant_id)
