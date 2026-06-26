"""API 路由聚合"""

from fastapi import APIRouter

from app.api import chat, conversations, roles, webhooks, models, health

api_router = APIRouter(prefix="/api/v1")

# 注册子路由
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(roles.router)
api_router.include_router(webhooks.router)
api_router.include_router(models.router)
api_router.include_router(health.router)
