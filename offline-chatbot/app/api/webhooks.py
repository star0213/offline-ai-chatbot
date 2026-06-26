"""Webhook API — 管理 + 测试"""

import json

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_wh_repo, get_webhook_service
from app.database.repository import WebhookRepository
from app.schemas.webhook import (
    WebhookCreate, WebhookUpdate, WebhookRead, WebhookTestResult,
)
from app.services.webhook_service import WebhookService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.get("", response_model=list[WebhookRead])
def list_webhooks(repo: WebhookRepository = Depends(get_wh_repo)):
    return [WebhookRead.model_validate(w) for w in repo.list_all()]


@router.post("", response_model=WebhookRead, status_code=201)
def create_webhook(
    body: WebhookCreate,
    repo: WebhookRepository = Depends(get_wh_repo),
):
    wh = repo.create(
        name=body.name,
        url=body.url,
        secret=body.secret,
        event_types=json.dumps(body.event_types, ensure_ascii=False),
        headers_json=body.headers_json or "{}",
        is_active=body.is_active,
        retry_count=body.retry_count,
        timeout_seconds=body.timeout_seconds,
    )
    return WebhookRead.model_validate(wh)


@router.get("/{wh_id}", response_model=WebhookRead)
def get_webhook(wh_id: str, repo: WebhookRepository = Depends(get_wh_repo)):
    wh = repo.get_by_id(wh_id)
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook 不存在")
    return WebhookRead.model_validate(wh)


@router.put("/{wh_id}", response_model=WebhookRead)
def update_webhook(
    wh_id: str,
    body: WebhookUpdate,
    repo: WebhookRepository = Depends(get_wh_repo),
):
    kwargs = body.model_dump(exclude_none=True)
    # 序列化 event_types
    if "event_types" in kwargs:
        kwargs["event_types"] = json.dumps(kwargs["event_types"], ensure_ascii=False)
    wh = repo.update(wh_id, **kwargs)
    if not wh:
        raise HTTPException(status_code=404, detail="Webhook 不存在")
    return WebhookRead.model_validate(wh)


@router.delete("/{wh_id}", status_code=204)
def delete_webhook(wh_id: str, repo: WebhookRepository = Depends(get_wh_repo)):
    if not repo.delete(wh_id):
        raise HTTPException(status_code=404, detail="Webhook 不存在")


@router.post("/{wh_id}/test", response_model=WebhookTestResult)
async def test_webhook(
    wh_id: str,
    service: WebhookService = Depends(get_webhook_service),
):
    result = await service.test_fire(wh_id)
    if "error" in result and result.get("status_code") is None:
        raise HTTPException(status_code=502, detail=result)
    return WebhookTestResult(**result)
