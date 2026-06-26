"""聊天服务 — 核心编排层"""

from __future__ import annotations

import asyncio
import logging
from typing import AsyncGenerator

from langchain_core.messages import HumanMessage, AIMessage, BaseMessage, SystemMessage

from app.config import settings
from app.database.repository import (
    ConversationRepository, MessageRepository, RoleRepository,
)
from app.services.llm_service import LLMFactory, llm_factory as default_llm_factory
from app.services.webhook_service import WebhookService
from app.utils.sse import sse_event, sse_error, sse_done

logger = logging.getLogger(__name__)


class ChatService:
    """聊天编排 — 处理消息发送、历史加载、LLM调用、结果持久化"""

    def __init__(
        self,
        conv_repo: ConversationRepository,
        msg_repo: MessageRepository,
        role_repo: RoleRepository,
        webhook_service: WebhookService,
        llm_factory: LLMFactory | None = None,
    ):
        self.conv_repo = conv_repo
        self.msg_repo = msg_repo
        self.role_repo = role_repo
        self.webhook_service = webhook_service
        self.llm_factory = llm_factory or default_llm_factory

    # ── 非流式 ─────────────────────────────────────────────────────

    async def send_message(
        self,
        message: str,
        conversation_id: str | None = None,
        role_id: str | None = None,
    ) -> dict:
        """发送消息并获取完整回复（非流式）"""
        from app.database.models import Conversation as ConvModel, Role as RoleModel

        # 1. 解析或创建对话
        conv, is_new = self._resolve_conversation(conversation_id)

        # 2. 解析角色
        role = self._resolve_role(role_id, conv.role_id if conv else None)
        if not role:
            raise ValueError("没有可用角色，请先创建一个角色")

        # 3. 如为新对话，关联角色
        if is_new and conv:
            self.conv_repo.update(conv.id, role_id=role.id)
            conv = self.conv_repo.get_by_id(conv.id)

        # 4. 加载历史
        history = self._load_history(conv.id)

        # 5. 保存用户消息
        self.msg_repo.create(conv.id, "user", message)

        # 6. 构建并调用 chain
        chain = self.llm_factory.build_chain(role, history)
        try:
            result = await chain.ainvoke({"input": message, "chat_history": history})
            response_content = result.content if hasattr(result, "content") else str(result)
        except Exception as e:
            logger.error("LLM invoke failed: %s", e)
            response_content = f"抱歉，生成回复时出错了：{e}"

        # 7. 保存助手回复
        token_est = len(response_content) // 2
        saved_msg = self.msg_repo.create(conv.id, "assistant", response_content,
                                          token_count=token_est)

        # 8. 自动标题
        if is_new:
            from app.services.conversation_service import ConversationService
            cs = ConversationService(self.conv_repo, self.msg_repo)
            cs.auto_title(conv.id, message)

        # 9. 异步分发 Webhook
        asyncio.create_task(
            self.webhook_service.dispatch("message_sent", {
                "conversation_id": conv.id,
                "message_id": saved_msg.id,
                "role": "assistant",
                "content": response_content,
            })
        )

        return {
            "conversation_id": conv.id,
            "message": {
                "id": saved_msg.id,
                "conversation_id": conv.id,
                "role": "assistant",
                "content": response_content,
                "token_count": token_est,
                "created_at": saved_msg.created_at.isoformat(),
            },
            "role_name": role.name,
            "is_new_conversation": is_new,
        }

    # ── 流式 (SSE) ─────────────────────────────────────────────────

    async def stream_message(
        self,
        message: str,
        conversation_id: str | None = None,
        role_id: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """流式发送消息，yield SSE 事件字符串"""
        from app.database.models import Role as RoleModel

        # 1. 解析或创建对话
        conv, is_new = self._resolve_conversation(conversation_id)

        # 2. 解析角色
        role = self._resolve_role(role_id, conv.role_id if conv else None)
        if not role:
            yield sse_error("没有可用角色，请先创建一个角色")
            return

        # 3. 关联角色
        if is_new and conv:
            self.conv_repo.update(conv.id, role_id=role.id)
            conv = self.conv_repo.get_by_id(conv.id)

        # 4. 加载历史
        history = self._load_history(conv.id)

        # 5. 保存用户消息
        self.msg_repo.create(conv.id, "user", message)
        yield sse_event("user_saved", {"conversation_id": conv.id})

        # 6. 流式调用 LLM
        chain = self.llm_factory.build_chain(role, history)
        full_response = ""
        try:
            async for chunk in chain.astream(
                {"input": message, "chat_history": history}
            ):
                token = chunk.content if hasattr(chunk, "content") else str(chunk)
                if token:
                    full_response += token
                    yield sse_event("token", {"content": token})
        except asyncio.CancelledError:
            # 客户端断开 — 保存已生成的部分
            logger.info("Stream cancelled, saving partial response (%d chars)",
                         len(full_response))
            if full_response:
                saved = self.msg_repo.create(
                    conv.id, "assistant", full_response,
                    token_count=len(full_response) // 2,
                )
                yield sse_done(
                    conversation_id=conv.id,
                    message_id=saved.id,
                    content=full_response,
                    cancelled=True,
                )
            return
        except Exception as e:
            logger.error("LLM stream failed: %s", e)
            yield sse_error(f"生成回复时出错：{e}")
            return

        # 7. 保存完整回复
        token_est = len(full_response) // 2
        saved_msg = self.msg_repo.create(conv.id, "assistant", full_response,
                                          token_count=token_est)

        # 8. 自动标题
        if is_new:
            from app.services.conversation_service import ConversationService
            cs = ConversationService(self.conv_repo, self.msg_repo)
            cs.auto_title(conv.id, message)

        # 9. 分发 Webhook
        asyncio.create_task(
            self.webhook_service.dispatch("message_sent", {
                "conversation_id": conv.id,
                "message_id": saved_msg.id,
                "role": "assistant",
                "content": full_response,
            })
        )

        yield sse_done(
            conversation_id=conv.id,
            message_id=saved_msg.id,
            content=full_response,
            token_count=token_est,
            role_name=role.name,
            is_new_conversation=is_new,
        )

    # ── 同步版本（供 Gradio 等非异步环境调用） ──────────────────────

    def send_message_sync(
        self,
        message: str,
        conversation_id: str | None = None,
        role_id: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
    ) -> dict:
        """发送消息（同步版），支持运行时覆盖温度和最大长度"""
        from app.database.models import Conversation as ConvModel, Role as RoleModel

        conv, is_new = self._resolve_conversation(conversation_id)
        role = self._resolve_role(role_id, conv.role_id if conv else None)
        if not role:
            raise ValueError("没有可用角色")

        if is_new and conv:
            self.conv_repo.update(conv.id, role_id=role.id)
            conv = self.conv_repo.get_by_id(conv.id)

        history = self._load_history(conv.id)
        self.msg_repo.create(conv.id, "user", message)

        chain = self.llm_factory.build_chain(
            role, history,
            temperature=temperature, max_tokens=max_tokens, model=model,
        )
        try:
            result = chain.invoke({"input": message, "chat_history": history})
            response_content = result.content if hasattr(result, "content") else str(result)
        except Exception as e:
            logger.error("LLM invoke failed: %s", e)
            response_content = f"抱歉，生成回复时出错了：{e}"

        token_est = len(response_content) // 2
        saved_msg = self.msg_repo.create(conv.id, "assistant", response_content,
                                          token_count=token_est)

        if is_new:
            from app.services.conversation_service import ConversationService
            ConversationService(self.conv_repo, self.msg_repo).auto_title(conv.id, message)

        # 同步分发 Webhook（在 Gradio 线程中使用 event loop 执行异步任务）
        self._dispatch_webhook_sync(conv.id, saved_msg.id, response_content)

        return {
            "conversation_id": conv.id,
            "message": {
                "id": saved_msg.id,
                "conversation_id": conv.id,
                "role": "assistant",
                "content": response_content,
                "token_count": token_est,
                "created_at": saved_msg.created_at.isoformat(),
            },
            "role_name": role.name,
            "is_new_conversation": is_new,
        }

    def stream_message_sync(
        self,
        message: str,
        conversation_id: str | None = None,
        role_id: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
        enable_search: bool = False,
    ):
        """流式发送消息（同步 generator）"""
        from app.database.models import Role as RoleModel

        conv, is_new = self._resolve_conversation(conversation_id)
        role = self._resolve_role(role_id, conv.role_id if conv else None)
        if not role:
            yield sse_error("没有可用角色")
            return

        if is_new and conv:
            self.conv_repo.update(conv.id, role_id=role.id)
            conv = self.conv_repo.get_by_id(conv.id)

        # 联网搜索
        search_context = ""
        if enable_search:
            try:
                import asyncio
                from app.services.search_service import search_service
                results = asyncio.run(search_service.search_and_fetch(message, 3))
                search_context = search_service.build_context(results)
                if search_context:
                    yield sse_event("status", {"content": f"🔍 已搜索 {len(results)} 条结果"})
            except Exception as e:
                logger.warning("搜索失败: %s", e)

        history = self._load_history(conv.id)
        self.msg_repo.create(conv.id, "user", message)
        yield sse_event("user_saved", {"conversation_id": conv.id})

        # 构建带搜索结果的临时 role
        if search_context:
            from app.database.models import Role as R
            role_with_search = R(
                id=role.id, name=role.name,
                system_prompt=role.system_prompt + "\n" + search_context,
                temperature=role.temperature, max_tokens=role.max_tokens,
                top_p=role.top_p,
            )
            chain = self.llm_factory.build_chain(
                role_with_search, history,
                temperature=temperature, max_tokens=max_tokens, model=model,
            )
        else:
            chain = self.llm_factory.build_chain(
                role, history,
                temperature=temperature, max_tokens=max_tokens, model=model,
            )
        full_response = ""
        try:
            for chunk in chain.stream({"input": message, "chat_history": history}):
                token = chunk.content if hasattr(chunk, "content") else str(chunk)
                if token:
                    full_response += token
                    yield sse_event("token", {"content": token})
        except GeneratorExit:
            # Gradio 取消生成 — 保存已生成的部分
            logger.info("Sync stream cancelled, saving partial (%d chars)", len(full_response))
            if full_response:
                saved = self.msg_repo.create(
                    conv.id, "assistant", full_response,
                    token_count=len(full_response) // 2,
                )
                yield sse_done(
                    conversation_id=conv.id,
                    message_id=saved.id,
                    content=full_response,
                    cancelled=True,
                )
            return
        except Exception as e:
            logger.error("LLM stream failed: %s", e)
            yield sse_error(f"生成回复时出错：{e}")
            return

        token_est = len(full_response) // 2
        saved_msg = self.msg_repo.create(conv.id, "assistant", full_response,
                                          token_count=token_est)

        if is_new:
            from app.services.conversation_service import ConversationService
            ConversationService(self.conv_repo, self.msg_repo).auto_title(conv.id, message)

        # 同步分发 Webhook
        self._dispatch_webhook_sync(conv.id, saved_msg.id, full_response)

        yield sse_done(
            conversation_id=conv.id,
            message_id=saved_msg.id,
            content=full_response,
            token_count=token_est,
            role_name=role.name,
            is_new_conversation=is_new,
        )

    # ── 内部方法 ────────────────────────────────────────────────────

    def _dispatch_webhook_sync(self, conv_id: str, msg_id: int, content: str) -> None:
        """同步/异步兼容的 Webhook 分发"""
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 在运行中的 event loop 中，用 create_task
                asyncio.ensure_future(
                    self.webhook_service.dispatch("message_sent", {
                        "conversation_id": conv_id,
                        "message_id": msg_id,
                        "role": "assistant",
                        "content": content,
                    })
                )
            else:
                # 没有运行中的 loop，同步运行
                loop.run_until_complete(
                    self.webhook_service.dispatch("message_sent", {
                        "conversation_id": conv_id,
                        "message_id": msg_id,
                        "role": "assistant",
                        "content": content,
                    })
                )
        except RuntimeError:
            # 无 event loop（Gradio 线程），跳过 webhook
            logger.debug("No event loop available, skipping webhook dispatch")

    def _resolve_conversation(self, conv_id: str | None):
        """解析或创建对话，返回 (Conversation, is_new)"""
        from app.database.models import Conversation
        if conv_id:
            conv = self.conv_repo.get_by_id(conv_id)
            if not conv:
                raise ValueError(f"对话 {conv_id} 不存在")
            return conv, False
        else:
            conv = self.conv_repo.create(title="新对话")
            return conv, True

    def _resolve_role(self, request_role_id: str | None,
                      conv_role_id: str | None):
        """解析角色：请求指定 > 对话关联 > 默认角色"""
        from app.database.models import Role
        role = None
        if request_role_id:
            role = self.role_repo.get_by_id(request_role_id)
        if not role and conv_role_id:
            role = self.role_repo.get_by_id(conv_role_id)
        if not role:
            role = self.role_repo.get_default()
        return role

    def _load_history(self, conv_id: str) -> list[BaseMessage]:
        """加载会话历史为 LangChain Message 列表"""
        rows = self.msg_repo.get_by_conversation(conv_id, limit=settings.max_history_messages)
        result: list[BaseMessage] = []
        for row in rows:
            if row.role == "user":
                result.append(HumanMessage(content=row.content))
            elif row.role == "assistant":
                result.append(AIMessage(content=row.content))
            elif row.role == "system":
                result.append(SystemMessage(content=row.content))
        return result
