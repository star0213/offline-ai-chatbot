"""数据访问层 — 每张表一个 Repository 类"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import select, func, delete as sa_delete, update as sa_update
from sqlalchemy.orm import Session

from app.database.models import Conversation, Message, Role, WebhookConfig


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ─── ConversationRepository ────────────────────────────────────────

class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, conv_id: str) -> Conversation | None:
        return self.db.get(Conversation, conv_id)

    def list_all(self, status: str | None = None, limit: int = 50,
                 offset: int = 0) -> Sequence[Conversation]:
        stmt = select(Conversation).order_by(Conversation.updated_at.desc())
        if status:
            stmt = stmt.where(Conversation.status == status)
        return self.db.scalars(stmt.offset(offset).limit(limit)).all()

    def create(self, **kwargs) -> Conversation:
        conv = Conversation(**kwargs)
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def update(self, conv_id: str, **kwargs) -> Conversation | None:
        conv = self.get_by_id(conv_id)
        if not conv:
            return None
        for key, val in kwargs.items():
            if hasattr(conv, key):
                setattr(conv, key, val)
        conv.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def delete(self, conv_id: str) -> bool:
        conv = self.get_by_id(conv_id)
        if not conv:
            return False
        self.db.delete(conv)
        self.db.commit()
        return True


# ─── MessageRepository ─────────────────────────────────────────────

class MessageRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_conversation(self, conv_id: str, limit: int = 50) -> Sequence[Message]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conv_id)
            .order_by(Message.id.asc())
            .limit(limit)
        )
        return self.db.scalars(stmt).all()

    def count_by_conversation(self, conv_id: str) -> int:
        stmt = (
            select(func.count(Message.id))
            .where(Message.conversation_id == conv_id)
        )
        return self.db.scalar(stmt) or 0

    def create(self, conversation_id: str, role: str, content: str,
               token_count: int | None = None) -> Message:
        msg = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            token_count=token_count,
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def delete_by_conversation(self, conv_id: str) -> int:
        stmt = sa_delete(Message).where(Message.conversation_id == conv_id)
        result = self.db.execute(stmt)
        self.db.commit()
        return result.rowcount


# ─── RoleRepository ────────────────────────────────────────────────

class RoleRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, role_id: str) -> Role | None:
        return self.db.get(Role, role_id)

    def get_by_name(self, name: str) -> Role | None:
        stmt = select(Role).where(Role.name == name)
        return self.db.scalar(stmt)

    def get_default(self) -> Role | None:
        stmt = select(Role).where(Role.is_default == True)
        return self.db.scalar(stmt)

    def list_all(self) -> Sequence[Role]:
        stmt = select(Role).order_by(Role.is_default.desc(), Role.created_at.asc())
        return self.db.scalars(stmt).all()

    def create(self, **kwargs) -> Role:
        role = Role(**kwargs)
        self.db.add(role)
        self.db.commit()
        self.db.refresh(role)
        return role

    def update(self, role_id: str, **kwargs) -> Role | None:
        role = self.get_by_id(role_id)
        if not role:
            return None
        for key, val in kwargs.items():
            if hasattr(role, key):
                setattr(role, key, val)
        role.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(role)
        return role

    def delete(self, role_id: str) -> bool:
        role = self.get_by_id(role_id)
        if not role:
            return False
        self.db.delete(role)
        self.db.commit()
        return True

    def count(self) -> int:
        stmt = select(func.count(Role.id))
        return self.db.scalar(stmt) or 0

    def clear_all_defaults(self) -> int:
        """清除所有角色的 is_default 标记，返回受影响行数"""
        stmt = (
            sa_update(Role)
            .where(Role.is_default == True)
            .values(is_default=False)
        )
        result = self.db.execute(stmt)
        self.db.commit()
        return result.rowcount


# ─── WebhookRepository ─────────────────────────────────────────────

class WebhookRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, wh_id: str) -> WebhookConfig | None:
        return self.db.get(WebhookConfig, wh_id)

    def list_all(self) -> Sequence[WebhookConfig]:
        stmt = select(WebhookConfig).order_by(WebhookConfig.created_at.asc())
        return self.db.scalars(stmt).all()

    def list_active_by_event(self, event_type: str) -> Sequence[WebhookConfig]:
        """查找匹配事件类型的活跃 Webhook（JSON 解析后精确匹配，避免子串误判）"""
        stmt = (
            select(WebhookConfig)
            .where(WebhookConfig.is_active == True)
        )
        all_active = self.db.scalars(stmt).all()
        return [
            wh for wh in all_active
            if event_type in self._parse_event_types(wh.event_types)
        ]

    @staticmethod
    def _parse_event_types(raw: str) -> list[str]:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass
        return ["message_sent"]

    def create(self, **kwargs) -> WebhookConfig:
        wh = WebhookConfig(**kwargs)
        self.db.add(wh)
        self.db.commit()
        self.db.refresh(wh)
        return wh

    def update(self, wh_id: str, **kwargs) -> WebhookConfig | None:
        wh = self.get_by_id(wh_id)
        if not wh:
            return None
        for key, val in kwargs.items():
            if hasattr(wh, key):
                setattr(wh, key, val)
        wh.updated_at = _utcnow()
        self.db.commit()
        self.db.refresh(wh)
        return wh

    def delete(self, wh_id: str) -> bool:
        wh = self.get_by_id(wh_id)
        if not wh:
            return False
        self.db.delete(wh)
        self.db.commit()
        return True

    def record_fire(self, wh_id: str, status_code: int) -> None:
        wh = self.get_by_id(wh_id)
        if wh:
            wh.last_fired_at = _utcnow()
            wh.last_status_code = status_code
            self.db.commit()
