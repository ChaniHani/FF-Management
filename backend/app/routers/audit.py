from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies import AuditServiceDep
from app.schemas import AuditEntryRead, FlagKey

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=list[AuditEntryRead])
def list_audit(
    service: AuditServiceDep,
    flag_key: Annotated[FlagKey | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
):
    """Recent changes, newest first."""
    return [
        AuditEntryRead.model_validate(e, from_attributes=True)
        for e in service.list(flag_key=flag_key, limit=limit)
    ]
