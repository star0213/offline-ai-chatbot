"""Ollama 模型列表 API"""

import logging

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import settings

router = APIRouter(tags=["Models"])
logger = logging.getLogger(__name__)


class ModelInfo(BaseModel):
    name: str
    size_mb: float | None = None
    modified_at: str | None = None


@router.get("/models", response_model=list[ModelInfo])
async def list_models():
    """列出本地 Ollama 可用的模型"""
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(f"{settings.ollama_base_url}/api/tags")
            resp.raise_for_status()
            data = resp.json()
    except httpx.ConnectError:
        raise HTTPException(
            status_code=503,
            detail=f"无法连接 Ollama ({settings.ollama_base_url})，请确认 Ollama 已启动",
        )
    except Exception as e:
        logger.error("Failed to list Ollama models: %s", e)
        raise HTTPException(status_code=502, detail=str(e))

    models = []
    for m in data.get("models", []):
        size = m.get("size")
        models.append(ModelInfo(
            name=m.get("name", "unknown"),
            size_mb=round(size / 1024 / 1024, 1) if size else None,
            modified_at=m.get("modified_at"),
        ))
    return models
