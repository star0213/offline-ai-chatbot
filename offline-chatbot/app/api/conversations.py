"""对话 API — CRUD"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_conversation_service, get_db
from app.schemas.conversation import (
    ConversationCreate, ConversationUpdate,
    ConversationRead, ConversationDetail,
)
from app.schemas.chat import MessageRead
from app.services.conversation_service import ConversationService
from app.database.repository import MessageRepository
from sqlalchemy.orm import Session

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.get("", response_model=list[ConversationRead])
def list_conversations(
    status: str | None = Query(None, pattern="^(active|archived)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    service: ConversationService = Depends(get_conversation_service),
):
    convs = service.list_all(status=status, limit=limit, offset=offset)
    return [
        ConversationRead(
            id=c.id, title=c.title, role_id=c.role_id,
            status=c.status,
            message_count=service.msg_repo.count_by_conversation(c.id),
            created_at=c.created_at, updated_at=c.updated_at,
        )
        for c in convs
    ]


@router.post("", response_model=ConversationRead, status_code=201)
def create_conversation(
    body: ConversationCreate,
    service: ConversationService = Depends(get_conversation_service),
):
    conv = service.create(title=body.title, role_id=body.role_id)
    return ConversationRead(
        id=conv.id, title=conv.title, role_id=conv.role_id,
        status=conv.status, message_count=0,
        created_at=conv.created_at, updated_at=conv.updated_at,
    )


@router.get("/{conv_id}", response_model=ConversationDetail)
def get_conversation(
    conv_id: str,
    service: ConversationService = Depends(get_conversation_service),
):
    detail = service.get_detail(conv_id)
    if not detail:
        raise HTTPException(status_code=404, detail="对话不存在")
    return ConversationDetail(**detail)


@router.get("/{conv_id}/messages", response_model=list[MessageRead])
def get_messages(
    conv_id: str,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    repo = MessageRepository(db)
    msgs = repo.get_by_conversation(conv_id, limit=limit)
    return [MessageRead.model_validate(m) for m in msgs]


@router.patch("/{conv_id}", response_model=ConversationRead)
def update_conversation(
    conv_id: str,
    body: ConversationUpdate,
    service: ConversationService = Depends(get_conversation_service),
):
    kwargs = body.model_dump(exclude_none=True)
    if not kwargs:
        raise HTTPException(status_code=400, detail="没有可更新的字段")
    conv = service.update(conv_id, **kwargs)
    if not conv:
        raise HTTPException(status_code=404, detail="对话不存在")
    return ConversationRead(
        id=conv.id, title=conv.title, role_id=conv.role_id,
        status=conv.status,
        message_count=service.msg_repo.count_by_conversation(conv.id),
        created_at=conv.created_at, updated_at=conv.updated_at,
    )


@router.delete("/{conv_id}", status_code=204)
def delete_conversation(
    conv_id: str,
    service: ConversationService = Depends(get_conversation_service),
):
    if not service.delete(conv_id):
        raise HTTPException(status_code=404, detail="对话不存在")
