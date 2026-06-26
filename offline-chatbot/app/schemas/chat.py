"""聊天相关 Pydantic 模型"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., min_length=1, max_length=10000, description="用户消息")
    conversation_id: Optional[str] = Field(None, description="对话ID，为空则自动创建新对话")
    role_id: Optional[str] = Field(None, description="角色ID，覆盖对话当前角色")


class MessageRead(BaseModel):
    """消息响应"""
    id: int
    conversation_id: str
    role: str
    content: str
    token_count: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatResponse(BaseModel):
    """聊天响应（非流式）"""
    conversation_id: str
    message: MessageRead
    role_name: Optional[str] = None
    is_new_conversation: bool = False


class SSEEvent(BaseModel):
    """SSE 事件结构"""
    type: str         # token | done | error
    content: Optional[str] = None
    conversation_id: Optional[str] = None
    message_id: Optional[int] = None
    token_count: Optional[int] = None
