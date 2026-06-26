"""SSE (Server-Sent Events) 格式化工具"""

import json
from typing import Any


def sse_event(event_type: str, data: dict[str, Any]) -> str:
    """格式化为 SSE 事件字符串，type 作为 JSON 字段写入载荷"""
    payload = json.dumps({"type": event_type, **data}, ensure_ascii=False)
    return f"data: {payload}\n\n"


def sse_error(message: str) -> str:
    """格式化为 SSE 错误事件"""
    return sse_event("error", {"content": message})


def sse_done(**kwargs: Any) -> str:
    """格式化为 SSE 完成事件"""
    return sse_event("done", kwargs)
