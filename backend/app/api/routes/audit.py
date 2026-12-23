from fastapi import APIRouter

from app.api.dependencies import service

router = APIRouter()


@router.get("/audit")
async def list_audit():
    return service.list_audit()
