"""App factory: wires storage -> services, error mapping, CORS, logging and routers."""

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException

from app.config import Settings
from app.errors import ConflictError, NotFoundError
from app.repository import InMemoryAuditRepository, InMemoryFlagRepository
from app.routers import audit, evaluation, flags
from app.schemas import ErrorResponse, FieldError
from app.services.audit_service import AuditService
from app.services.flag_service import FlagService

logger = logging.getLogger(__name__)


def _configure_logging(level: str) -> None:
    """Send the app's logs ("app.*") to stderr next to uvicorn's, once per process."""
    app_logger = logging.getLogger("app")
    app_logger.setLevel(level.upper())
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        app_logger.addHandler(handler)


def _error(status_code: int, detail: str, errors: list[FieldError] | None = None) -> JSONResponse:
    body = ErrorResponse(detail=detail, errors=errors).model_dump(exclude_none=True)
    return JSONResponse(body, status_code=status_code)


def _register_error_handlers(app: FastAPI) -> None:
    """Every error has the same shape: ``{"detail": str, "errors"?: [...]}``."""

    @app.exception_handler(NotFoundError)
    def not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return _error(status.HTTP_404_NOT_FOUND, str(exc))

    @app.exception_handler(ConflictError)
    def conflict(_: Request, exc: ConflictError) -> JSONResponse:
        return _error(status.HTTP_409_CONFLICT, str(exc))

    @app.exception_handler(RequestValidationError)
    def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [
            FieldError(field=".".join(str(p) for p in e["loc"]), message=e["msg"])
            for e in exc.errors()
        ]
        first = errors[0]
        return _error(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"{first.field}: {first.message}", errors
        )

    @app.exception_handler(HTTPException)
    def http_error(_: Request, exc: HTTPException) -> JSONResponse:
        return _error(exc.status_code, str(exc.detail))

    # Unexpected errors (bugs). A middleware, not exception_handler(Exception): that one runs outside
    # CORS, so the browser would hide the response and the dashboard could not show the error.
    @app.middleware("http")
    async def unexpected_error(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        try:
            return await call_next(request)
        except Exception:
            logger.exception("unexpected error method=%s path=%r", request.method, request.url.path)
            return _error(status.HTTP_500_INTERNAL_SERVER_ERROR, "Internal server error")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    _configure_logging(settings.log_level)
    app = FastAPI(
        title="FF Management",
        summary="Feature flags per environment, with tenant overrides and an audit log.",
        version="1.0.0",
        # Document our error shape instead of FastAPI's default validation-error schema.
        responses={422: {"model": ErrorResponse, "description": "Validation error"}},
    )

    # One instance of each, shared by all requests. To change storage, change these two lines.
    audit_service = AuditService(InMemoryAuditRepository(max_entries=settings.audit_max_entries))
    app.state.settings = settings
    app.state.audit_service = audit_service
    app.state.flag_service = FlagService(InMemoryFlagRepository(), audit_service)

    _register_error_handlers(app)
    app.add_middleware(  # added last = outermost, so error responses get CORS headers too
        CORSMiddleware,
        allow_origin_regex=settings.cors_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(evaluation.router)
    app.include_router(flags.router)
    app.include_router(audit.router)

    @app.get("/health", tags=["ops"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
