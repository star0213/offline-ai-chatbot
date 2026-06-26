"""Gradio 事件处理函数 — 通过 ChatService 调用后端"""

from __future__ import annotations

import logging
from typing import Generator

import gradio as gr

from app.api.deps import get_session_factory, get_conv_repo, get_msg_repo, get_role_repo
from app.services.chat_service import ChatService
from app.database.repository import (
    ConversationRepository, MessageRepository, RoleRepository,
)
from app.services.llm_service import llm_factory
from app.services.webhook_service import WebhookService
from app.database.repository import WebhookRepository

logger = logging.getLogger(__name__)

SessionLocal = get_session_factory()

# 角色图标映射
ROLE_ICONS = {
    "通用助手": "🤖",
    "职场顾问": "💼",
    "学习助手": "📚",
    "文案编辑": "✍️",
    "代码导师": "💻",
}
_DEFAULT_ICON = "🤖"


def _get_role_icon(role_id: str | None) -> str:
    """根据角色ID获取图标"""
    if not role_id:
        return _DEFAULT_ICON
    db = SessionLocal()
    try:
        from app.database.repository import RoleRepository
        repo = RoleRepository(db)
        role = repo.get_by_id(role_id)
        if role:
            return ROLE_ICONS.get(role.name, _DEFAULT_ICON)
    finally:
        db.close()
    return _DEFAULT_ICON


def _make_services():
    """创建一次性的服务实例（每次 handler 调用创建新的 DB session）"""
    db = SessionLocal()
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)
    role_repo = RoleRepository(db)
    wh_repo = WebhookRepository(db)
    wh_service = WebhookService(wh_repo)
    chat_service = ChatService(conv_repo, msg_repo, role_repo, wh_service, llm_factory)
    return db, chat_service, role_repo


# ── 数据加载 ───────────────────────────────────────────────────────

def load_roles() -> list[tuple[str, str]]:
    """加载角色列表 → [(名称, id), ...]"""
    db = SessionLocal()
    try:
        repo = RoleRepository(db)
        roles = repo.list_all()
        return [(r.name, r.id) for r in roles]
    finally:
        db.close()


def load_models() -> list[str]:
    """加载 Ollama 模型列表"""
    import httpx
    from app.config import settings
    try:
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
        data = resp.json()
        return [m["name"] for m in data.get("models", [])]
    except Exception:
        return [settings.ollama_default_model]


def load_conversations() -> list[tuple[str, str]]:
    """加载对话列表 → [(标题, id), ...]"""
    db = SessionLocal()
    try:
        repo = ConversationRepository(db)
        convs = repo.list_all(status="active", limit=50)
        return [(c.title or "新对话", c.id) for c in convs]
    finally:
        db.close()


# ── 核心聊天 ───────────────────────────────────────────────────────

def handle_send(
    message: str,
    history: list[dict],
    conv_id: str | None,
    role_id: str | None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    model: str | None = None,
    enable_search: bool = False,
) -> Generator[tuple[list[dict], str | None], None, None]:
    """流式发送消息，支持联网搜索"""
    if not message or not message.strip():
        yield history, conv_id
        return

    db, chat_service, role_repo = _make_services()

    try:
        history.append({"role": "user", "content": message})
        full_response = ""
        icon = _get_role_icon(role_id)
        history.append({"role": "assistant", "content": f"{icon} "})
        yield history, conv_id

        for sse_str in chat_service.stream_message_sync(
            message=message,
            conversation_id=conv_id,
            role_id=role_id,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model,
            enable_search=enable_search,
        ):
            # 解析 SSE
            import json
            if sse_str.startswith("data: "):
                try:
                    event = json.loads(sse_str[6:])
                except json.JSONDecodeError:
                    continue

                if event["type"] == "status":
                    # 搜索状态提示：短暂显示后继续
                    history[-1] = {"role": "assistant", "content": f"{icon} {event['content']}"}
                    yield history, conv_id
                elif event["type"] == "token":
                    full_response += event["content"]
                    history[-1] = {"role": "assistant", "content": f"{icon} {full_response}"}
                    yield history, conv_id
                elif event["type"] == "done":
                    if conv_id is None and event.get("conversation_id"):
                        conv_id = event["conversation_id"]
                    yield history, conv_id
                    return
                elif event["type"] == "error":
                    history[-1] = {"role": "assistant", "content": f"❌ {event['content']}"}
                    yield history, conv_id
                    return
    except Exception as e:
        logger.exception("Chat handler error")
        history.append({"role": "assistant", "content": f"❌ 出错了: {e}"})
        yield history, conv_id
    finally:
        db.close()


def handle_send_sync(
    message: str,
    history: list[dict],
    conv_id: str | None,
    role_id: str | None,
) -> tuple[list[dict], str | None]:
    """非流式发送（Gradio 不支持原生 generator 方式时的回退方案）"""
    if not message or not message.strip():
        return history, conv_id

    db, chat_service, role_repo = _make_services()

    try:
        history.append({"role": "user", "content": message})

        result = chat_service.send_message_sync(
            message=message,
            conversation_id=conv_id,
            role_id=role_id,
        )
        history.append({"role": "assistant", "content": result["message"]["content"]})
        new_conv_id = result["conversation_id"]
        return history, new_conv_id
    except Exception as e:
        logger.exception("Chat handler error")
        history.append({"role": "assistant", "content": f"❌ 出错了: {e}"})
        return history, conv_id
    finally:
        db.close()


# ── 对话管理 ───────────────────────────────────────────────────────

def handle_new_chat() -> tuple[list[dict], None, list[tuple[str, str]]]:
    """创建新对话 — 清空聊天区"""
    convs = load_conversations()
    return [], None, convs


def handle_select_conversation(
    conv_id: str | None,
    evt: gr.SelectData | None = None,
) -> tuple[list[dict], str | None, str | None]:
    """选中对话 → 加载消息历史"""
    if not conv_id:
        return [], None, None

    db = SessionLocal()
    try:
        msg_repo = MessageRepository(db)
        msgs = msg_repo.get_by_conversation(conv_id, limit=100)
        history = []
        role_id = None

        # 获取对话的 role_id
        conv_repo = ConversationRepository(db)
        conv = conv_repo.get_by_id(conv_id)
        if conv:
            role_id = conv.role_id

        for m in msgs:
            history.append({"role": m.role, "content": m.content})
        return history, conv_id, role_id
    finally:
        db.close()


def handle_delete_conversation(conv_id: str | None) -> tuple[list[dict], None, list[tuple[str, str]]]:
    """删除选中的对话"""
    if not conv_id:
        return [], None, load_conversations()
    db = SessionLocal()
    try:
        conv_repo = ConversationRepository(db)
        conv_repo.delete(conv_id)
    finally:
        db.close()
    return [], None, load_conversations()
