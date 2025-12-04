from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session

from database.db import SessionLocal
from models.meal_category import MealCategory
from routers.auth import get_current_user
from schemas.meal_category import (
    MealCategoryCreate,
    MealCategoryUpdate,
    MealCategoryItem,
    MealCategoryListResponse,
    MealCategoryResponse,
)
from schemas.user import Pagination, UserOut


router = APIRouter(prefix="/meal-categories", tags=["meal-categories"])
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


def to_category_item(category: MealCategory) -> MealCategoryItem:
    return MealCategoryItem(
        id=category.id,
        title_en=category.title_en,
        title_ar=category.title_ar,
        subscription_types_count=category.subscription_types_count,
        created_at=category.created_at,
        active_status=category.active_status,
    )


@router.get("/", dependencies=[Depends(security)], response_model=MealCategoryListResponse)
def list_meal_categories(
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number"),
    perPage: int = Query(10, ge=1, le=100, description="Items per page"),
    search: str | None = Query(None, description="Filter by English or Arabic title"),
    sortBy: str = Query(
        "id",
        description="Sort field: one of id,title_en,subscription_types,date_created,status",
    ),
    sortDir: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction: asc or desc"),
):
    query = db.query(MealCategory).filter(MealCategory.deleted_at.is_(None))

    if search:
        like = f"%{search}%"
        query = query.filter(
            (MealCategory.title_en.ilike(like)) | (MealCategory.title_ar.ilike(like))
        )

    total = query.count()

    sort_field = sortBy.lower()
    if sort_field == "id":
        order_col = MealCategory.id
    elif sort_field in ("title_en", "title"):
        order_col = MealCategory.title_en
    elif sort_field in ("subscription_types", "subscription_types_count"):
        order_col = MealCategory.subscription_types_count
    elif sort_field in ("date_created", "created_at"):
        order_col = MealCategory.created_at
    elif sort_field == "status":
        order_col = MealCategory.active_status
    else:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid sortBy value. Allowed: id,title_en,subscription_types,date_created,status"
            ),
        )

    if sortDir.lower() == "desc":
        order_col = order_col.desc()

    categories: List[MealCategory] = (
        query.order_by(order_col, MealCategory.id.asc())
        .offset((page - 1) * perPage)
        .limit(perPage)
        .all()
    )

    items = [to_category_item(c) for c in categories]
    pageCount = (total + perPage - 1) // perPage if total > 0 else 0

    pagination = Pagination(page=page, perPage=perPage, pageCount=pageCount, total=total)

    return MealCategoryListResponse(
        message="Meal categories fetched successfully",
        data=items,
        pagination=pagination,
    )


@router.post(
    "/", dependencies=[Depends(security)], response_model=MealCategoryResponse, status_code=201
)
def create_meal_category(
    payload: MealCategoryCreate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    category = MealCategory(
        title_en=payload.title_en,
        title_ar=payload.title_ar,
        subscription_types_count=0,
        created_at=datetime.utcnow(),
        active_status=True,
    )
    db.add(category)
    db.commit()
    db.refresh(category)

    return MealCategoryResponse(
        message="Meal category created successfully",
        data=to_category_item(category),
    )


@router.get(
    "/{category_id}", dependencies=[Depends(security)], response_model=MealCategoryResponse
)
def get_meal_category(
    category_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    category = (
        db.query(MealCategory)
        .filter(MealCategory.id == category_id, MealCategory.deleted_at.is_(None))
        .first()
    )
    if not category:
        raise HTTPException(status_code=404, detail="Meal category not found")

    return MealCategoryResponse(
        message="Meal category fetched successfully",
        data=to_category_item(category),
    )


@router.put(
    "/{category_id}", dependencies=[Depends(security)], response_model=MealCategoryResponse
)
def update_meal_category(
    category_id: int,
    payload: MealCategoryUpdate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    category = (
        db.query(MealCategory)
        .filter(MealCategory.id == category_id, MealCategory.deleted_at.is_(None))
        .first()
    )
    if not category:
        raise HTTPException(status_code=404, detail="Meal category not found")

    if payload.title_en is not None:
        category.title_en = payload.title_en
    if payload.title_ar is not None:
        category.title_ar = payload.title_ar

    db.commit()
    db.refresh(category)

    return MealCategoryResponse(
        message="Meal category updated successfully",
        data=to_category_item(category),
    )


@router.patch(
    "/{category_id}/status", dependencies=[Depends(security)], response_model=MealCategoryResponse
)
def toggle_meal_category_status(
    category_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    category = (
        db.query(MealCategory)
        .filter(MealCategory.id == category_id, MealCategory.deleted_at.is_(None))
        .first()
    )
    if not category:
        raise HTTPException(status_code=404, detail="Meal category not found")

    category.active_status = not category.active_status
    db.commit()
    db.refresh(category)

    return MealCategoryResponse(
        message="Meal category status updated successfully",
        data=to_category_item(category),
    )


@router.delete(
    "/{category_id}", dependencies=[Depends(security)], response_model=MealCategoryResponse
)
def delete_meal_category(
    category_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    category = (
        db.query(MealCategory)
        .filter(MealCategory.id == category_id, MealCategory.deleted_at.is_(None))
        .first()
    )
    if not category:
        raise HTTPException(status_code=404, detail="Meal category not found")

    category.active_status = False
    category.deleted_at = datetime.utcnow()
    db.commit()
    db.refresh(category)

    return MealCategoryResponse(
        message="Meal category deleted successfully",
        data=to_category_item(category),
    )



