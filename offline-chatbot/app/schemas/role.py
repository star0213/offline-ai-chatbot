"""角色相关 Pydantic 模型"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class RoleCreate(BaseModel):
    """创建角色"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = ""
    system_prompt: str = Field(..., min_length=1, max_length=5000)
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(2048, ge=64, le=32768)
    top_p: float = Field(0.9, ge=0.0, le=1.0)
    is_default: bool = False


class RoleUpdate(BaseModel):
    """更新角色"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    system_prompt: Optional[str] = Field(None, max_length=5000)
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=64, le=32768)
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0)
    is_default: Optional[bool] = None


class RoleRead(BaseModel):
    """角色列表/详情"""
    id: str
    name: str
    description: Optional[str] = ""
    system_prompt: str
    temperature: float
    max_tokens: int
    top_p: float
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
