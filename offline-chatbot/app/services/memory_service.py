"""记忆服务 — 自定义 BaseChatMessageHistory，SQLite 持久化"""

from __future__ import annotations

import logging
from typing import Sequence

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage,
)

from app.config import settings
from app.database.repository import MessageRepository

logger = logging.getLogger(__name__)

# LangChain 消息类型 → DB role 字符串映射
_MSG_TYPE_TO_ROLE = {
    HumanMessage: "user",
    AIMessage: "assistant",
    SystemMessage: "system",
}
_ROLE_TO_MSG_CLS = {
    "user": HumanMessage,
    "assistant": AIMessage,
    "system": SystemMessage,
}


class SQLiteBackedHistory(BaseChatMessageHistory):
    """自定义聊天历史 — 通过 MessageRepository 读写 SQLite

    注意: 调用者负责管理 DB session 的生命周期。
    ChatService 直接使用 _load_history() + msg_repo.create()，
    此类可供将来通过 LangChain RunnableWithMessageHistory 使用。
    """

    def __init__(self, conversation_id: str, message_repo: MessageRepository):
        self._conversation_id = conversation_id
        self._repo = message_repo

    @property
    def messages(self) -> list[BaseMessage]:
        """从 SQLite 加载历史消息"""
        rows = self._repo.get_by_conversation(
            self._conversation_id,
            limit=settings.max_history_messages,
        )
        result: list[BaseMessage] = []
        for row in rows:
            msg_cls = _ROLE_TO_MSG_CLS.get(row.role)
            if msg_cls:
                result.append(msg_cls(content=row.content))
        self._cached = result
        return result

    def add_messages(self, messages: Sequence[BaseMessage]) -> None:
        """保存消息到 SQLite"""
        for msg in messages:
            role = _MSG_TYPE_TO_ROLE.get(type(msg), "unknown")
            # 估算 token 数 (粗略: 中文约 1.5 字符/token, 英文约 4 字符/token)
            content = msg.content if isinstance(msg.content, str) else str(msg.content)
            token_est = len(content) // 2   # 粗略中文估算
            self._repo.create(
                conversation_id=self._conversation_id,
                role=role,
                content=content,
                token_count=token_est,
            )

    def clear(self) -> None:
        """清空当前对话历史"""
        deleted = self._repo.delete_by_conversation(self._conversation_id)
        self._cached.clear()
        logger.info("Cleared %d messages from conversation %s",
                     deleted, self._conversation_id)
