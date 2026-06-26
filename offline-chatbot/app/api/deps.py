"""FastAPI 依赖注入"""

from typing import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.engine import create_engine_and_session_factory
from app.database.repository import (
    ConversationRepository, MessageRepository,
    RoleRepository, WebhookRepository,
)
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService
from app.services.role_service import RoleService
from app.services.webhook_service import WebhookService
from app.services.llm_service import llm_factory


# ── 数据库引擎（应用级单例） ──────────────────────────────────────
_engine, _SessionLocal = create_engine_and_session_factory()


def get_db() -> Generator[Session, None, None]:
    """每个请求一个 DB 会话"""
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Repository ─────────────────────────────────────────────────────

def get_conv_repo(db: Session = Depends(get_db)) -> ConversationRepository:
    return ConversationRepository(db)


def get_msg_repo(db: Session = Depends(get_db)) -> MessageRepository:
    return MessageRepository(db)


def get_role_repo(db: Session = Depends(get_db)) -> RoleRepository:
    return RoleRepository(db)


def get_wh_repo(db: Session = Depends(get_db)) -> WebhookRepository:
    return WebhookRepository(db)


# ── Service ────────────────────────────────────────────────────────

def get_webhook_service(
    wh_repo: WebhookRepository = Depends(get_wh_repo),
) -> WebhookService:
    return WebhookService(wh_repo)


def get_chat_service(
    db: Session = Depends(get_db),
) -> ChatService:
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)
    role_repo = RoleRepository(db)
    wh_repo = WebhookRepository(db)
    wh_service = WebhookService(wh_repo)
    return ChatService(conv_repo, msg_repo, role_repo, wh_service, llm_factory)


def get_conversation_service(
    db: Session = Depends(get_db),
) -> ConversationService:
    return ConversationService(
        ConversationRepository(db),
        MessageRepository(db),
    )


def get_role_service(
    db: Session = Depends(get_db),
) -> RoleService:
    return RoleService(RoleRepository(db))


def get_session_factory():
    """返回用于创建 Session 的工厂 (给 Gradio 等非 FastAPI 组件使用)"""
    return _SessionLocal
