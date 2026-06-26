"""Webhook 相关 Pydantic 模型"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class WebhookCreate(BaseModel):
    """注册 Webhook"""
    name: str = Field(..., min_length=1, max_length=100)
    url: str = Field(..., min_length=1, max_length=2048)
    secret: Optional[str] = Field(None, max_length=255)
    event_types: list[str] = Field(default_factory=lambda: ["message_sent"])
    headers_json: Optional[str] = "{}"
    is_active: bool = True
    retry_count: int = Field(3, ge=0, le=10)
    timeout_seconds: int = Field(30, ge=1, le=120)


class WebhookUpdate(BaseModel):
    """更新 Webhook 配置"""
    name: Optional[str] = Field(None, max_length=100)
    url: Optional[str] = Field(None, max_length=2048)
    secret: Optional[str] = Field(None, max_length=255)
    event_types: Optional[list[str]] = None
    headers_json: Optional[str] = None
    is_active: Optional[bool] = None
    retry_count: Optional[int] = Field(None, ge=0, le=10)
    timeout_seconds: Optional[int] = Field(None, ge=1, le=120)


class WebhookRead(BaseModel):
    """Webhook 列表/详情"""
    id: str
    name: str
    url: str
    event_types: str   # JSON 字符串
    is_active: bool
    retry_count: int
    timeout_seconds: int
    last_fired_at: Optional[datetime] = None
    last_status_code: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WebhookTestResult(BaseModel):
    """Webhook 测试结果"""
    success: bool
    status_code: Optional[int] = None
    response_body: Optional[str] = None
    error: Optional[str] = None
