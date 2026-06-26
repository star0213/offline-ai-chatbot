"""Webhook 服务 — 异步分发引擎"""

from __future__ import annotations

import asyncio
import hmac
import hashlib
import json
import logging
from typing import Any

import httpx

from app.config import settings
from app.database.repository import WebhookRepository

logger = logging.getLogger(__name__)


class WebhookService:
    """异步 Webhook 分发"""

    def __init__(self, webhook_repo: WebhookRepository):
        self.repo = webhook_repo

    async def dispatch(self, event_type: str, payload: dict[str, Any]) -> None:
        """遍历匹配的 Webhook 配置，异步 POST 消息（fire-and-forget）"""
        configs = self.repo.list_active_by_event(event_type)
        if not configs:
            return

        async with httpx.AsyncClient(timeout=settings.webhook_timeout_seconds) as client:
            tasks = []
            for cfg in configs:
                tasks.append(self._fire_one(client, cfg, event_type, payload))
            # fire-and-forget，不阻塞主流程
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

    async def _fire_one(
        self,
        client: httpx.AsyncClient,
        cfg,
        event_type: str,
        payload: dict[str, Any],
    ) -> None:
        """向单个 Webhook URL 发送 POST 请求，含重试逻辑"""
        body = {
            "event": event_type,
            "timestamp": None,  # 将在发送前设置
            "data": payload,
        }

        # 解析自定义 headers
        try:
            headers = json.loads(cfg.headers_json or "{}")
        except json.JSONDecodeError:
            headers = {}
        headers.setdefault("Content-Type", "application/json")
        headers.setdefault("User-Agent", "OfflineChatbot/1.0")

        last_status = None
        for attempt in range(cfg.retry_count + 1):
            try:
                body["timestamp"] = _utcnow_iso()
                body_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")

                # HMAC 签名
                if cfg.secret:
                    signature = hmac.new(
                        cfg.secret.encode("utf-8"), body_bytes, hashlib.sha256
                    ).hexdigest()
                    headers["X-Webhook-Signature"] = f"sha256={signature}"

                resp = await client.post(cfg.url, content=body_bytes, headers=headers)
                last_status = resp.status_code

                if 200 <= resp.status_code < 300:
                    self.repo.record_fire(cfg.id, resp.status_code)
                    logger.debug("Webhook %s → %s: %d", cfg.name, cfg.url, resp.status_code)
                    return
                else:
                    logger.warning(
                        "Webhook %s returned %d (attempt %d/%d)",
                        cfg.name, resp.status_code, attempt + 1, cfg.retry_count + 1,
                    )

            except httpx.TimeoutException:
                logger.warning(
                    "Webhook %s timeout (attempt %d/%d)",
                    cfg.name, attempt + 1, cfg.retry_count + 1,
                )
            except Exception:
                logger.exception("Webhook %s failed", cfg.name)

            if attempt < cfg.retry_count:
                backoff = settings.webhook_retry_backoff ** (attempt + 1)
                await asyncio.sleep(backoff)

        # 记录最终状态
        if last_status:
            self.repo.record_fire(cfg.id, last_status)

    async def test_fire(self, wh_id: str) -> dict[str, Any]:
        """测试 Webhook — 发送测试 payload 并返回结果"""
        cfg = self.repo.get_by_id(wh_id)
        if not cfg:
            return {"success": False, "error": "Webhook not found"}

        test_payload = {
            "event": "test",
            "data": {"message": "这是一条来自离线聊天机器人的 Webhook 测试消息"},
        }

        async with httpx.AsyncClient(timeout=cfg.timeout_seconds) as client:
            body = {
                "event": "test",
                "timestamp": _utcnow_iso(),
                "data": test_payload["data"],
            }
            try:
                headers = {"Content-Type": "application/json"}
                body_bytes = json.dumps(body, ensure_ascii=False).encode("utf-8")
                resp = await client.post(cfg.url, content=body_bytes, headers=headers)
                return {
                    "success": 200 <= resp.status_code < 300,
                    "status_code": resp.status_code,
                    "response_body": resp.text[:500],
                }
            except Exception as e:
                return {"success": False, "error": str(e)}


def _utcnow_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
