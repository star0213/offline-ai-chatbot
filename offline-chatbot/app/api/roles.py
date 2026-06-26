"""角色 API — CRUD"""

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_role_service
from app.schemas.role import RoleCreate, RoleUpdate, RoleRead
from app.services.role_service import RoleService

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("", response_model=list[RoleRead])
def list_roles(service: RoleService = Depends(get_role_service)):
    roles = service.list_all()
    return [RoleRead.model_validate(r) for r in roles]


@router.post("", response_model=RoleRead, status_code=201)
def create_role(
    body: RoleCreate,
    service: RoleService = Depends(get_role_service),
):
    # 检查重名
    existing = service.repo.get_by_name(body.name)
    if existing:
        raise HTTPException(status_code=409, detail=f"角色 '{body.name}' 已存在")
    role = service.create(body)
    return RoleRead.model_validate(role)


@router.get("/{role_id}", response_model=RoleRead)
def get_role(role_id: str, service: RoleService = Depends(get_role_service)):
    role = service.get_by_id(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    return RoleRead.model_validate(role)


@router.put("/{role_id}", response_model=RoleRead)
def update_role(
    role_id: str,
    body: RoleUpdate,
    service: RoleService = Depends(get_role_service),
):
    kwargs = body.model_dump(exclude_none=True)
    if not kwargs:
        raise HTTPException(status_code=400, detail="没有可更新的字段")
    role = service.update(role_id, **kwargs)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    return RoleRead.model_validate(role)


@router.delete("/{role_id}", status_code=204)
def delete_role(
    role_id: str,
    service: RoleService = Depends(get_role_service),
):
    # 检查是否为默认角色
    role = service.get_by_id(role_id)
    if not role:
        raise HTTPException(status_code=404, detail="角色不存在")
    if role.is_default:
        raise HTTPException(status_code=400, detail="不能删除默认角色，请先设置另一个角色为默认")
    if not service.delete(role_id):
        raise HTTPException(status_code=404, detail="角色不存在")
