from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from database.db import SessionLocal
from models.role import Role
from routers.auth import get_current_user
from schemas.role import (
    RoleCreate,
    RoleUpdate,
    RoleItem,
    RoleListResponse,
    RoleResponse,
)
from schemas.user import Pagination, UserOut


router = APIRouter(prefix="/roles", tags=["roles"])
security = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def require_super_admin(current_user: UserOut = Depends(get_current_user)) -> UserOut:
    if current_user.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")
    return current_user


def to_role_item(role: Role) -> RoleItem:
    return RoleItem(
        id=role.id,
        role_name=role.role_name,
        permissions=role.permissions or [],
        created_at=role.created_at.iso8601() if isinstance(role.created_at, datetime) else str(role.created_at),
        active_status=role.active_status,
    )


@router.get("/", dependencies=[Depends(security)], response_model=RoleListResponse)
def list_roles(
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number"),
    perPage: int = Query(10, ge=1, le=100, description="Items per page"),
    search: str | None = Query(None, description="Filter by role name"),
):
    query = db.query(Role).filter(Role.deleted_at.is_(None))

    if search:
        like = f"%{search}%"
        query = query.filter(Role.role_name.ilike(like))

    total = query.count()
    roles: List[Role] = (
        query.order_by(Role.id.asc())
        .offset((page - 1) * perPage)
        .limit(perPage)
        .all()
    )

    items = [to_role_item(r) for r in roles]
    pageCount = (total + perPage - 1) // perPage if total > 0 else 0

    return RoleListResponse(
        message="Roles fetched successfully",
        data=items,
        value={"page": page, "perPage": perPage, "pageCount": pageCount, "total": total},
    )


@router.post("/", dependencies=[Depends(security)], response_model=RoleResponse, status_code=201)
def create_role(
    payload: RoleCreate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Role).filter(Role.role_name == payload.role_name, Role.deleted_at.is_(None)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Role name already exists")

    role = Role(
        role_name=payload.role_name,
        permissions=[perm.model_dump() for perm in payload.permissions],
        created_at=datetime.utcnow(),
        active_status=True,
    )
    db.add(role)
    db.commit()
    db.refresh(role)

    return RoleResponse(
        message="Role created successfully",
        data=toRoleItem(role),
    )


@router.get("/{role_id}", dependencies=[Depends(security)], response_model=RoleResponse)
def get_role(
    role_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.id == role_id, Role.deleted_at.is_(None)).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return RoleResponse(message="Role fetched successfully", data=to_role_item(role))


@router.put("/{role_id}", dependencies=[Depends(security)], response_model=RoleResponse)
def update_role(
    role_id: int,
    payload: RoleUpdate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.id == role_id, Role.deleted_at.is_(None)).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    if payload.role_name and payload.role_name != role.role_name:
        exists = db.query(Role).filter(Role.role_name == payload.role_name, Role.id != role_id).first()
        if exists:
            raise HTTPException(status_code=400, detail="Role name already exists")
        role.role_name = payload.role_name

    if payload.permissions is not None:
        role.permissions = [perm.model_dump() for perm in payload.permissions]

    db.commit()
    db.refresh(role)

    return RoleResponse(
        message="Role updated successfully",
        data=to_role_item(role),
    )


@router.patch("/{role_id}/status", dependencies=[Depends(security)], response_model=RoleResponse)
def toggle_role_status(
    role_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.id == role_id, Role.deleted_at.is_(None)).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    role.active_status = not role.active_status
    db.commit()
    db.refresh(role)

    return RoleResponse(
        message="Role status updated successfully",
        data=to_role_item(role),
    )


@router.delete("/{role_id}", dependencies=[Depends(security)], response_model=RoleResponse)
def delete_role(
    role_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.id == role_id, Role.deleted_at.is_(None)).first()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")

    role.active_status = False
    role.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(role)

    return RoleResponse(
        message="Role deleted successfully",
        data=to_role_item(role),
    )


