"""健康检查 API"""

import logging

import httpx
from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings

router = APIRouter(tags=["System"])
logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    status: str
    ollama: str
    database: str


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """检查服务健康状态"""
    # 检查 Ollama
    ollama_status = "disconnected"
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.ollama_base_url}/api/tags")
            if resp.status_code == 200:
                ollama_status = "connected"
    except Exception:
        ollama_status = "disconnected"

    return HealthResponse(
        status="ok" if ollama_status == "connected" else "degraded",
        ollama=ollama_status,
        database="connected",     # SQLite 总是可用
    )
