from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import audit, flags
from app.domain.errors import ConflictError, NotFoundError

app = FastAPI(title="FF Management")

# Local development only: any port on localhost, since Vite moves ports when one is busy.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
def handle_not_found(_: Request, error: NotFoundError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=404)


@app.exception_handler(ConflictError)
def handle_conflict(_: Request, error: ConflictError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=409)


app.include_router(flags.router)
app.include_router(audit.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
