from fastapi import APIRouter, Depends

from app.api.dependencies import get_user, service
from app.api.schemas import CreateFlagRequest
from app.domain.models import Environment, Status

router = APIRouter(prefix="/flags")

# "async def" handles one request at a time, so two creates can't take the same key.


@router.post("", status_code=201)
async def create_flag(body: CreateFlagRequest, user: str = Depends(get_user)):
    return service.create_flag(actor=user, key=body.key, environments=body.environments)


@router.get("")
async def list_flags(
    search: str | None = None, env: Environment | None = None, tenant_id: str | None = None
):
    return service.list_flags(search, env, tenant_id)


@router.get("/{key}/evaluate")
async def evaluate_flag(
    key: str, env: Environment, tenant_id: str | None = None
) -> bool:
    return service.evaluate(key, env, tenant_id)


@router.put("/{key}/environments/{env}")
async def update_flag(key: str, env: Environment, status: Status, user: str = Depends(get_user)):
    return service.update_flag(
        actor=user, key=key, env=env, enabled=status.enabled, tenants=status.tenants
    )


@router.delete("/{key}", status_code=204)
async def delete_flag(key: str, user: str = Depends(get_user)):
    service.delete_flag(actor=user, key=key)


@router.delete("/{key}/environments/{env}/tenants/{tenant_id}", status_code=204)
async def delete_override(
    key: str, env: Environment, tenant_id: str, user: str = Depends(get_user)
):
    service.delete_override(actor=user, key=key, env=env, tenants=[tenant_id])
