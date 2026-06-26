"""聊天 API — POST /chat/send, POST /chat/stream"""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.api.deps import get_chat_service
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/send", response_model=ChatResponse)
async def chat_send(
    req: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """非流式聊天 — 等待完整回复后返回"""
    try:
        result = await chat_service.send_message(
            message=req.message,
            conversation_id=req.conversation_id,
            role_id=req.role_id,
        )
        return ChatResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stream")
async def chat_stream(
    req: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
):
    """流式聊天 — 通过 SSE 逐 token 返回"""
    return StreamingResponse(
        chat_service.stream_message(
            message=req.message,
            conversation_id=req.conversation_id,
            role_id=req.role_id,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",     # 禁用 nginx 缓冲
        },
    )
