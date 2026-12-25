"""Request-scoped dependencies: services and the acting user."""

from typing import Annotated
from urllib.parse import unquote

from fastapi import Depends, Header, Request

from app.schemas import MAX_NAME_LENGTH
from app.services.audit_service import AuditService
from app.services.flag_service import FlagService


def get_flag_service(request: Request) -> FlagService:
    return request.app.state.flag_service


def get_audit_service(request: Request) -> AuditService:
    return request.app.state.audit_service


def get_actor(
    request: Request,
    x_user_name: Annotated[
        str | None,
        Header(
            max_length=256, description="Who is acting. Labels the audit log; not authentication."
        ),
    ] = None,
) -> str:
    # The UI URI-encodes the name so non-ASCII names survive HTTP headers.
    name = unquote(x_user_name).strip()[:MAX_NAME_LENGTH] if x_user_name else ""
    return name or request.app.state.settings.default_actor


FlagServiceDep = Annotated[FlagService, Depends(get_flag_service)]
AuditServiceDep = Annotated[AuditService, Depends(get_audit_service)]
ActorDep = Annotated[str, Depends(get_actor)]
