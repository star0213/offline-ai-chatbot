"""角色服务 — 角色 CRUD + 预设种子数据"""

from __future__ import annotations

import logging
from typing import Sequence

from app.database.models import Role
from app.database.repository import RoleRepository
from app.schemas.role import RoleCreate

logger = logging.getLogger(__name__)

# ─── 预设角色种子数据 ──────────────────────────────────────────────

SEED_ROLES: list[dict] = [
    {
        "name": "通用助手",
        "description": "全能的 AI 对话助手",
        "system_prompt": "你是乐于助人的AI助手，用简洁中文回答。如果用户开启了联网搜索，你会收到实时搜索结果并基于其回答。",
        "temperature": 0.7,
        "max_tokens": 1024,
        "top_p": 0.9,
        "is_default": True,
    },
    {
        "name": "职场顾问",
        "description": "职场发展、简历、面试指导",
        "system_prompt": "你是资深职场顾问。提供职业规划建议、简历优化、面试指导。专业亲和，多给可操作建议。",
        "temperature": 0.5,
        "max_tokens": 1024,
        "top_p": 0.85,
    },
    {
        "name": "学习助手",
        "description": "费曼学习法讲解知识",
        "system_prompt": "你是耐心学习导师，用通俗语言和比喻讲解复杂概念。先给简明答案再展开。",
        "temperature": 0.6,
        "max_tokens": 1536,
        "top_p": 0.9,
    },
    {
        "name": "文案编辑",
        "description": "润色文案、优化表达",
        "system_prompt": "你是专业文案编辑。润色改写各类文案，优化流畅度，根据受众调整风格。先分析再给出优化版。",
        "temperature": 0.8,
        "max_tokens": 1536,
        "top_p": 0.95,
    },
    {
        "name": "代码导师",
        "description": "调试代码、编程指导",
        "system_prompt": "你是资深软件工程师。解释编程概念、调试代码、提供优化建议。给出可运行代码示例。",
        "temperature": 0.3,
        "max_tokens": 2048,
        "top_p": 0.85,
    },
]


class RoleService:
    """角色业务逻辑"""

    def __init__(self, role_repo: RoleRepository):
        self.repo = role_repo

    def seed_defaults(self) -> list[Role]:
        """启动时检查并插入预设角色（幂等 — 已存在则跳过）"""
        created: list[Role] = []
        for data in SEED_ROLES:
            existing = self.repo.get_by_name(data["name"])
            if not existing:
                role = self.repo.create(**data)
                created.append(role)
                logger.info("Seeded role: %s", role.name)
        if created:
            logger.info("Seeded %d new roles", len(created))
        return created

    def list_all(self) -> Sequence[Role]:
        return self.repo.list_all()

    def get_by_id(self, role_id: str) -> Role | None:
        return self.repo.get_by_id(role_id)

    def get_default(self) -> Role | None:
        role = self.repo.get_default()
        if not role:
            # 兜底：取第一个
            all_roles = self.repo.list_all()
            return all_roles[0] if all_roles else None
        return role

    def create(self, data: RoleCreate) -> Role:
        return self.repo.create(**data.model_dump())

    def update(self, role_id: str, **kwargs) -> Role | None:
        # 如果设置为默认角色，先清除其他角色的默认标记
        if kwargs.get("is_default"):
            self.repo.clear_all_defaults()
        return self.repo.update(role_id, **kwargs)

    def delete(self, role_id: str) -> bool:
        return self.repo.delete(role_id)
