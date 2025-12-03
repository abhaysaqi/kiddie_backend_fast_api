from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import or_

from database.db import SessionLocal
from models.user import User
from routers.auth import get_current_user
from schemas.user import (
    UserOut,
    UserCreate,
    DashboardResponse,
    DashboardData,
    UserListResponse,
    UserListItem,
    SimpleResponse,
)

router = APIRouter(tags=["admin"])
dashboard_router = APIRouter(tags=["admin"])
security = HTTPBearer()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@dashboard_router.get("/dashboard", dependencies=[Depends(security)], response_model=DashboardResponse)
def admin_dashboard(current_user: UserOut = Depends(get_current_user)):
    if current_user.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    return DashboardResponse(
        message="Welcome, super-admin!",
        data=DashboardData(
            user_id=current_user.user_id,
            username=current_user.username,
            fullname=current_user.fullname,
            role=current_user.role,
        ),
    )


@router.get("/admins", dependencies=[Depends(security)], response_model=UserListResponse)
def list_admins(
    current_admin: UserOut = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number (starting from 1)"),
    per_page: int = Query(10, ge=1, le=100, alias="perPage", description="Items per page"),
    search: str | None = Query(None, description="Search by username, fullname or role"),
):
    """List all non-deleted admins/users for the admin table."""
    if current_admin.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    query = db.query(User).filter(User.deleted_at.is_(None))

    if search:
        like_pattern = f"%{search}%"
        query = query.filter(
            or_(
                User.username.ilike(like_pattern),
                User.fullname.ilike(like_pattern),
                User.role.ilike(like_pattern),
            )
        )

    total = query.count()
    admins = (
        query.order_by(User.user_id.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    items = [
        UserListItem(
            user_id=a.user_id,
            fullname=a.fullname,
            username=a.username,
            role=a.role,
            active_status=a.active_status,
        )
        for a in admins
    ]

    page_count = (total + per_page - 1) // per_page if total > 0 else 0

    return UserListResponse(
        message="Admins fetched successfully",
        data=items,
        pagination={"page": page, "perPage": per_page, "pageCount": page_count, "total": total},
    )


@router.put("/admins/{user_id}", dependencies=[Depends(security)], response_model=SimpleResponse)
def update_admin(
    user_id: int,
    payload: UserCreate,
    current_admin: UserOut = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Edit full name, username, role of an admin."""
    if current_admin.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    user = db.query(User).filter(User.user_id == user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent duplicate username (except for this user)
    if (
        payload.username != user.username
        and db.query(User).filter(User.username == payload.username, User.deleted_at.is_(None)).first()
    ):
        raise HTTPException(status_code=400, detail="Username already taken")

    user.fullname = payload.fullname
    user.username = payload.username
    user.role = payload.role

    db.commit()

    return SimpleResponse(
        message="Admin updated successfully",
        data={
            "userId": user.user_id,
            "fullname": user.fullname,
            "username": user.username,
            "role": user.role,
        },
    )


@router.patch("/admins/{user_id}/status", dependencies=[Depends(security)], response_model=SimpleResponse)
def toggle_admin_status(
    user_id: int,
    current_admin: UserOut = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Toggle active_status for an admin (Active/Inactive button)."""
    if current_admin.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    user = db.query(User).filter(User.user_id == user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.active_status = not user.active_status
    db.commit()

    return SimpleResponse(
        message="Admin status updated successfully",
        data={
            "userId": user.user_id,
            "active_status": user.active_status,
        },
    )


@router.delete("/admins/{user_id}", dependencies=[Depends(security)], response_model=SimpleResponse)
def delete_admin(
    user_id: int,
    current_admin: UserOut = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Soft delete an admin (trash icon)."""
    if current_admin.role != "super-admin":
        raise HTTPException(status_code=403, detail="Access denied: only super-admin")

    user = db.query(User).filter(User.user_id == user_id, User.deleted_at.is_(None)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.active_status = False
    user.deleted_by = current_admin.username
    user.deleted_at = datetime.utcnow()

    db.commit()

    return SimpleResponse(
        message="Admin deleted successfully",
        data={"userId": user.user_id},
    )


