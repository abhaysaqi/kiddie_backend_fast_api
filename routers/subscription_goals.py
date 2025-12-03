from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy import or_

from database.db import SessionLocal
from models.subscription_goal import SubscriptionGoal
from routers.auth import get_current_user
from schemas.subscription_goal import (
    SubscriptionGoalCreate,
    SubscriptionGoalUpdate,
    SubscriptionGoalItem,
    SubscriptionGoalListResponse,
    SubscriptionGoalResponse,
)
from schemas.user import Pagination, UserOut


router = APIRouter(prefix="/subscription-goals", tags=["subscription-goals"])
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


def to_goal_item(goal: SubscriptionGoal) -> SubscriptionGoalItem:
    return SubscriptionGoalItem(
        id=goal.id,
        name_en=goal.name_en,
        name_ar=goal.name_ar,
        created_at=goal.created_at,
        active_status=goal.active_status,
    )


@router.get("/", dependencies=[Depends(security)], response_model=SubscriptionGoalListResponse)
def list_subscription_goals(
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number"),
    perPage: int = Query(10, ge=1, le=100, description="Items per page"),
    search: str | None = Query(None, description="Filter by English or Arabic name"),
):
    query = db.query(SubscriptionGoal).filter(SubscriptionGoal.deleted_at.is_(None))

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                SubscriptionGoal.name_en.ilike(like),
                SubscriptionGoal.name_ar.ilike(like),
            )
        )

    total = query.count()
    goals: List[SubscriptionGoal] = (
        query.order_by(SubscriptionGoal.id.asc())
        .offset((page - 1) * perPage)
        .limit(perPage)
        .all()
    )

    items = [to_goal_item(g) for g in goals]
    pageCount = (total + perPage - 1) // perPage if total > 0 else 0

    pagination = Pagination(page=page, perPage=perPage, pageCount=pageCount, total=total)

    return SubscriptionGoalListResponse(
        message="Subscription goals fetched successfully",
        data=items,
        pagination=pagination,
    )


@router.post("/", dependencies=[Depends(security)], response_model=SubscriptionGoalResponse, status_code=201)
def create_subscription_goal(
    payload: SubscriptionGoalCreate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    goal = SubscriptionGoal(
        name_en=payload.name_en,
        name_ar=payload.name_ar,
        created_at=datetime.utcnow(),
        active_status=True,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)

    return SubscriptionGoalResponse(
        message="Subscription goal created successfully",
        data=to_goal_item(goal),
    )


@router.get("/{goal_id}", dependencies=[Depends(security)], response_model=SubscriptionGoalResponse)
def get_subscription_goal(
    goal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(SubscriptionGoal)
        .filter(SubscriptionGoal.id == goal_id, SubscriptionGoal.deleted_at.is_(None))
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Subscription goal not found")

    return SubscriptionGoalResponse(
        message="Subscription goal fetched successfully",
        data=to_goal_item(goal),
    )


@router.put("/{goal_id}", dependencies=[Depends(security)], response_model=SubscriptionGoalResponse)
def update_subscription_goal(
    goal_id: int,
    payload: SubscriptionGoalUpdate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(SubscriptionGoal)
        .filter(SubscriptionGoal.id == goal_id, SubscriptionGoal.deleted_at.is_(None))
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Subscription goal not found")

    if payload.name_en is not None:
        goal.name_en = payload.name_en
    if payload.name_ar is not None:
        goal.name_ar = payload.name_ar

    db.commit()
    db.refresh(goal)

    return SubscriptionGoalResponse(
        message="Subscription goal updated successfully",
        data=to_goal_item(goal),
    )


@router.patch("/{goal_id}/status", dependencies=[Depends(security)], response_model=SubscriptionGoalResponse)
def toggle_subscription_goal_status(
    goal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(SubscriptionGoal)
        .filter(SubscriptionGoal.id == goal_id, SubscriptionGoal.deleted_at.is_(None))
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Subscription goal not found")

    goal.active_status = not goal.active_status
    db.commit()
    db.refresh(goal)

    return SubscriptionGoalResponse(
        message="Subscription goal status updated successfully",
        data=to_goal_item(goal),
    )


@router.delete("/{goal_id}", dependencies=[Depends(security)], response_model=SubscriptionGoalResponse)
def delete_subscription_goal(
    goal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    goal = (
        db.query(SubscriptionGoal)
        .filter(SubscriptionGoal.id == goal_id, SubscriptionGoal.deleted_at.is_(None))
        .first()
    )
    if not goal:
        raise HTTPException(status_code=404, detail="Subscription goal not found")

    goal.active_status = False
    goal.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(goal)

    return SubscriptionGoalResponse(
        message="Subscription goal deleted successfully",
        data=to_goal_item(goal),
    )


