"""Management API: used by the dashboard to create and change flags. Every write is audited."""

from typing import Annotated, Any

from fastapi import APIRouter, Path, Query, status

from app.dependencies import ActorDep, FlagServiceDep
from app.models import Environment, Flag
from app.schemas import (
    EnvironmentUpdate,
    ErrorResponse,
    FlagCreate,
    FlagKey,
    FlagRead,
    TenantId,
)
from app.services.flag_service import EnvironmentChange

router = APIRouter(prefix="/flags", tags=["flags (management)"])

KeyPath = Annotated[FlagKey, Path()]
NOT_FOUND: dict[int | str, dict[str, Any]] = {status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}}


def _read(flag: Flag) -> FlagRead:
    return FlagRead.model_validate(flag, from_attributes=True)


@router.get("", response_model=list[FlagRead])
def list_flags(
    service: FlagServiceDep,
    env: Annotated[Environment | None, Query(description="Return only this environment")] = None,
    tenant_id: Annotated[
        TenantId | None, Query(description="Only flags with this override")
    ] = None,
):
    return [_read(f) for f in service.list_flags(env=env, tenant_id=tenant_id)]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=FlagRead,
    responses={status.HTTP_409_CONFLICT: {"model": ErrorResponse}},
)
def create_flag(body: FlagCreate, service: FlagServiceDep, actor: ActorDep):
    flag = service.create_flag(
        actor=actor,
        key=body.key,
        environments={
            env: EnvironmentChange(u.enabled, tuple(u.tenants))
            for env, u in body.environments.items()
        },
    )
    return _read(flag)


@router.get("/{key}", response_model=FlagRead, responses=NOT_FOUND)
def get_flag(key: KeyPath, service: FlagServiceDep):
    return _read(service.get_flag(key))


@router.delete("/{key}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def delete_flag(key: KeyPath, service: FlagServiceDep, actor: ActorDep) -> None:
    service.delete_flag(actor=actor, key=key)


@router.patch("/{key}/environments/{env}", response_model=FlagRead, responses=NOT_FOUND)
def set_environment(
    key: KeyPath,
    env: Environment,
    body: EnvironmentUpdate,
    service: FlagServiceDep,
    actor: ActorDep,
):
    """Empty ``tenants``: set the value for everyone. Otherwise: set it only for those tenants."""
    change = EnvironmentChange(body.enabled, tuple(body.tenants))
    return _read(service.set_environment(actor=actor, key=key, env=env, change=change))


@router.delete(
    "/{key}/environments/{env}/tenants/{tenant_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
)
def remove_override(
    key: KeyPath,
    env: Environment,
    tenant_id: Annotated[TenantId, Path()],
    service: FlagServiceDep,
    actor: ActorDep,
) -> None:
    service.remove_override(actor=actor, key=key, env=env, tenant_id=tenant_id)
