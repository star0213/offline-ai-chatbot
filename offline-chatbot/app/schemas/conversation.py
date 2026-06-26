"""对话相关 Pydantic 模型"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    """创建对话"""
    title: Optional[str] = Field(None, max_length=255)
    role_id: Optional[str] = None
    metadata_json: Optional[str] = "{}"


class ConversationUpdate(BaseModel):
    """更新对话"""
    title: Optional[str] = Field(None, max_length=255)
    role_id: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(active|archived)$")


class ConversationRead(BaseModel):
    """对话列表项"""
    id: str
    title: Optional[str] = "新对话"
    role_id: Optional[str] = None
    status: str
    message_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationDetail(BaseModel):
    """对话详情（含完整角色信息）"""
    id: str
    title: Optional[str]
    role_id: Optional[str] = None
    role_name: Optional[str] = None
    status: str
    message_count: int = 0
    metadata_json: Optional[str] = "{}"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
