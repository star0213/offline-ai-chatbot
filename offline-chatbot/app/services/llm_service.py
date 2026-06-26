"""LLM 服务 — ChatOllama 工厂 + LangChain Chain 构建"""

import logging
from typing import Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnableSerializable
from langchain_ollama import ChatOllama

from app.config import settings
from app.database.models import Role

logger = logging.getLogger(__name__)


class LLMFactory:
    """根据角色配置创建 ChatOllama 实例和 LangChain Chain"""

    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or settings.ollama_base_url

    def build_llm(
        self,
        role: "Role",
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
    ) -> ChatOllama:
        """基于角色参数创建 ChatOllama 实例，支持运行时覆盖"""
        return ChatOllama(
            model=model or settings.ollama_default_model,
            base_url=self.base_url,
            temperature=temperature if temperature is not None else role.temperature,
            num_predict=max_tokens if max_tokens is not None else role.max_tokens,
            top_p=role.top_p,
            timeout=settings.ollama_request_timeout,
        )

    def build_chain(
        self,
        role: "Role",
        history: list[BaseMessage],
        temperature: float | None = None,
        max_tokens: int | None = None,
        model: str | None = None,
    ) -> RunnableSerializable:
        """构建 LCEL chain，支持运行时覆盖角色参数

        Chain 结构:
            [system]  角色系统提示词
            [placeholder]  历史消息
            [human]   当前用户输入
            → ChatOllama
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", role.system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])
        llm = self.build_llm(role, temperature=temperature,
                             max_tokens=max_tokens, model=model)
        return prompt | llm


# 全局工厂实例
llm_factory = LLMFactory()
