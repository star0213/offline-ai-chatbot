"""对话服务 — 对话生命周期管理"""

from __future__ import annotations

import logging
from typing import Sequence

from app.database.models import Conversation
from app.database.repository import ConversationRepository, MessageRepository

logger = logging.getLogger(__name__)


class ConversationService:
    def __init__(self, conv_repo: ConversationRepository, msg_repo: MessageRepository):
        self.conv_repo = conv_repo
        self.msg_repo = msg_repo

    def list_all(self, status: str | None = None,
                 limit: int = 50, offset: int = 0) -> Sequence[Conversation]:
        return self.conv_repo.list_all(status=status, limit=limit, offset=offset)

    def get_by_id(self, conv_id: str) -> Conversation | None:
        return self.conv_repo.get_by_id(conv_id)

    def get_detail(self, conv_id: str) -> dict | None:
        """获取对话详情（含消息数量和角色名）"""
        conv = self.conv_repo.get_by_id(conv_id)
        if not conv:
            return None
        msg_count = self.msg_repo.count_by_conversation(conv_id)
        result = {
            "id": conv.id,
            "title": conv.title,
            "role_id": conv.role_id,
            "role_name": conv.role.name if conv.role else None,
            "status": conv.status,
            "message_count": msg_count,
            "metadata_json": conv.metadata_json,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
        }
        return result

    def create(self, title: str | None = None, role_id: str | None = None) -> Conversation:
        kwargs: dict = {}
        if title:
            kwargs["title"] = title
        if role_id:
            kwargs["role_id"] = role_id
        return self.conv_repo.create(**kwargs)

    def update(self, conv_id: str, **kwargs) -> Conversation | None:
        return self.conv_repo.update(conv_id, **kwargs)

    def delete(self, conv_id: str) -> bool:
        return self.conv_repo.delete(conv_id)

    def auto_title(self, conv_id: str, first_message: str) -> Conversation | None:
        """用首条用户消息的前30字符作为对话标题"""
        conv = self.conv_repo.get_by_id(conv_id)
        if not conv or conv.title != "新对话":
            return conv
        title = first_message[:30].strip().replace("\n", " ")
        if len(first_message) > 30:
            title += "…"
        return self.conv_repo.update(conv_id, title=title)
