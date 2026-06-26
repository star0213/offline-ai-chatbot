"""SQLAlchemy ORM 模型 — 4张核心表"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Text, DateTime, ForeignKey, Index, Boolean,
)
from sqlalchemy.orm import DeclarativeBase, relationship


def _uuid() -> str:
    return uuid.uuid4().hex


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Conversation(Base):
    """对话会话"""
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True, default=_uuid)
    title = Column(String(255), nullable=True, default="新对话")
    role_id = Column(String(36), ForeignKey("roles.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(20), nullable=False, default="active")   # active | archived
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    # 关系
    role = relationship("Role", back_populates="conversations", lazy="selectin")
    messages = relationship("Message", back_populates="conversation",
                            cascade="all, delete-orphan", lazy="raise",
                            order_by="Message.id")

    __table_args__ = (
        Index("idx_conv_status_updated", "status", "updated_at"),
    )


class Message(Base):
    """消息记录"""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id", ondelete="CASCADE"),
                             nullable=False)
    role = Column(String(20), nullable=False)      # user | assistant | system
    content = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=True)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime, nullable=False, default=_utcnow)

    conversation = relationship("Conversation", back_populates="messages")

    __table_args__ = (
        Index("idx_msg_conv_id", "conversation_id", "id"),
    )


class Role(Base):
    """角色/人设"""
    __tablename__ = "roles"

    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True, default="")
    system_prompt = Column(Text, nullable=False)
    temperature = Column(Float, nullable=False, default=0.7)
    max_tokens = Column(Integer, nullable=False, default=2048)
    top_p = Column(Float, nullable=False, default=0.9)
    is_default = Column(Boolean, nullable=False, default=False)
    metadata_json = Column(Text, nullable=True, default="{}")
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)

    conversations = relationship("Conversation", back_populates="role")


class WebhookConfig(Base):
    """Webhook 配置"""
    __tablename__ = "webhook_configs"

    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(100), nullable=False)
    url = Column(String(2048), nullable=False)
    secret = Column(String(255), nullable=True)
    event_types = Column(Text, nullable=False, default='["message_sent"]')  # JSON 数组
    headers_json = Column(Text, nullable=True, default="{}")
    is_active = Column(Boolean, nullable=False, default=True)
    retry_count = Column(Integer, nullable=False, default=3)
    timeout_seconds = Column(Integer, nullable=False, default=30)
    last_fired_at = Column(DateTime, nullable=True)
    last_status_code = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=_utcnow)
    updated_at = Column(DateTime, nullable=False, default=_utcnow, onupdate=_utcnow)
