"""滑动窗口限流中间件"""

from __future__ import annotations

import time
import asyncio
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """基于 IP 的滑动窗口限流

    默认: 每 IP 每分钟最多 30 个请求
    """

    def __init__(self, app, max_requests: int = 30, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._clients: dict[str, list[float]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def dispatch(self, request: Request, call_next: Callable):
        client_ip = request.client.host if request.client else "unknown"

        # 健康检查等路径不限制
        if request.url.path in ("/health", "/api/v1/health"):
            return await call_next(request)

        async with self._lock:
            now = time.time()
            window_start = now - self.window_seconds

            # 清理过期记录
            self._clients[client_ip] = [
                ts for ts in self._clients[client_ip] if ts > window_start
            ]

            if len(self._clients[client_ip]) >= self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "请求过于频繁，请稍后再试",
                        "retry_after_seconds": self.window_seconds,
                    },
                )

            self._clients[client_ip].append(now)

        return await call_next(request)
