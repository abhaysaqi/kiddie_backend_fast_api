from datetime import datetime
from typing import List, Optional
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from sqlalchemy import or_
from sqlalchemy.orm import Session

from database.db import SessionLocal
from models.meal import Meal
from routers.auth import get_current_user
from schemas.meal import (
    MealCreate,
    MealUpdate,
    MealItem,
    MealListResponse,
    MealResponse,
)
from schemas.user import Pagination, UserOut, SimpleResponse


router = APIRouter(prefix="/meals", tags=["meals"])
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


def validate_nutritionist_email(email: Optional[str]):
    """
    Custom validation so we can return our own message + empty data body.
    - If email is None or empty string -> OK (field is optional)
    - If value is provided but format is invalid -> error
    """
    if email is None or email.strip() == "":
        # Optional field; no validation error when omitted/blank.
        return None

    # Simple email regex; enough for basic validation
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not re.match(pattern, email):
        return JSONResponse(
            status_code=400,
            content={"message": "Invalid nutritionist email format", "data": {}},
        )

    return None


def to_meal_item(meal: Meal) -> MealItem:
    return MealItem(
        id=meal.id,
        title_en=meal.title_en,
        title_ar=meal.title_ar,
        categories=meal.categories or [],
        calories=meal.calories,
        carbs=meal.carbs,
        protein=meal.protein,
        fats=meal.fats,
        photo_url=meal.photo_url,
        nutritionist_email=meal.nutritionist_email,
        sort_order=meal.sort_order,
        created_at=meal.created_at,
        active_status=meal.active_status,
    )


@router.get("/", dependencies=[Depends(security)], response_model=MealListResponse)
def list_meals(
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1, description="Page number"),
    perPage: int = Query(20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(None, description="Search by English/Arabic title or category"),
    sortBy: str = Query(
        "id",
        description="Sort field: one of id,title_en,categories,date_created,status",
    ),
    sortDir: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction: asc or desc"),
):
    query = db.query(Meal).filter(Meal.deleted_at.is_(None))

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                Meal.title_en.ilike(like),
                Meal.title_ar.ilike(like),
            )
        )

    total = query.count()

    # Determine sort column
    sort_field = sortBy.lower()
    if sort_field == "id":
        order_col = Meal.id
    elif sort_field in ("title_en", "title"):
        order_col = Meal.title_en
    elif sort_field == "categories":
        # order by first category text
        order_col = Meal.categories[1]
    elif sort_field in ("date_created", "created_at"):
        order_col = Meal.created_at
    elif sort_field == "status":
        order_col = Meal.active_status
    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid sortBy value. Allowed: id,title_en,categories,date_created,status",
        )

    if sortDir.lower() == "desc":
        order_col = order_col.desc()

    meals: List[Meal] = (
        query.order_by(order_col, Meal.id.asc())
        .offset((page - 1) * perPage)
        .limit(perPage)
        .all()
    )

    items = [to_meal_item(m) for m in meals]
    pageCount = (total + perPage - 1) // perPage if total > 0 else 0

    pagination = Pagination(page=page, perPage=perPage, pageCount=pageCount, total=total)

    return MealListResponse(
        message="Meals fetched successfully",
        data=items,
        pagination=pagination,
    )


@router.post("/", dependencies=[Depends(security)], response_model=MealResponse, status_code=201)
def create_meal(
    payload: MealCreate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    # Custom validation for required business fields so we can control the error shape
    missing_fields: list[str] = []

    if not payload.title_en or not payload.title_en.strip():
        missing_fields.append("title_en")
    if not payload.title_ar or not payload.title_ar.strip():
        missing_fields.append("title_ar")
    if not payload.categories:
        missing_fields.append("categories")
    if payload.calories is None:
        missing_fields.append("calories")
    if payload.carbs is None:
        missing_fields.append("carbs")
    if payload.protein is None:
        missing_fields.append("protein")
    if payload.fats is None:
        missing_fields.append("fats")
    if not payload.photo_url or not str(payload.photo_url).strip():
        missing_fields.append("photo_url")

    if missing_fields:
        field_list = ", ".join(missing_fields)
        return JSONResponse(
            status_code=400,
            content={
                "message": f"The following fields must be filled: {field_list}",
                "data": {},
            },
        )

    # Validate nutritionist email with custom error response (optional but must be valid)
    error_response = validate_nutritionist_email(payload.nutritionist_email)
    if error_response:
        return error_response

    # Determine next sort order (append to bottom)
    max_sort = db.query(Meal.sort_order).order_by(Meal.sort_order.desc()).first()
    next_sort = (max_sort[0] if max_sort and max_sort[0] is not None else 0) + 1

    meal = Meal(
        title_en=payload.title_en,
        title_ar=payload.title_ar,
        categories=payload.categories,
        calories=payload.calories,
        carbs=payload.carbs,
        protein=payload.protein,
        fats=payload.fats,
        photo_url=payload.photo_url,
        nutritionist_email=payload.nutritionist_email,
        sort_order=next_sort,
        created_at=datetime.utcnow(),
        active_status=True,
    )

    db.add(meal)
    db.commit()
    db.refresh(meal)

    return MealResponse(
        message="Meal created successfully",
        data=to_meal_item(meal),
    )


@router.get("/{meal_id}", dependencies=[Depends(security)], response_model=MealResponse)
def get_meal(
    meal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    meal = (
        db.query(Meal)
        .filter(Meal.id == meal_id, Meal.deleted_at.is_(None))
        .first()
    )
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")

    return MealResponse(
        message="Meal fetched successfully",
        data=to_meal_item(meal),
    )


@router.put("/{meal_id}", dependencies=[Depends(security)], response_model=MealResponse)
def update_meal(
    meal_id: int,
    payload: MealUpdate,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    meal = (
        db.query(Meal)
        .filter(Meal.id == meal_id, Meal.deleted_at.is_(None))
        .first()
    )
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")

    update_data = payload.model_dump(exclude_unset=True)
    # If nutritionist_email is in payload, validate it
    if "nutritionist_email" in update_data:
        error_response = validate_nutritionist_email(update_data["nutritionist_email"])
        if error_response:
            return error_response

    for field, value in update_data.items():
        setattr(meal, field, value)

    db.commit()
    db.refresh(meal)

    return MealResponse(
        message="Meal updated successfully",
        data=to_meal_item(meal),
    )


@router.patch("/{meal_id}/status", dependencies=[Depends(security)], response_model=MealResponse)
def toggle_meal_status(
    meal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    meal = (
        db.query(Meal)
        .filter(Meal.id == meal_id, Meal.deleted_at.is_(None))
        .first()
    )
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")

    meal.active_status = not meal.active_status
    db.commit()
    db.refresh(meal)

    return MealResponse(
        message="Meal status updated successfully",
        data=to_meal_item(meal),
    )


@router.delete("/{meal_id}", dependencies=[Depends(security)], response_model=SimpleResponse)
def delete_meal(
    meal_id: int,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    meal = (
        db.query(Meal)
        .filter(Meal.id == meal_id, Meal.deleted_at.is_(None))
        .first()
    )
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")

    # TODO: enforce "cannot delete meals that have daily kids meals associated" once that relation exists.
    meal.active_status = False
    meal.deleted_at = datetime.utcnow()
    db.commit()

    return SimpleResponse(
        message="Meal deleted successfully",
        data={"id": meal.id},
    )


@router.post("/sort", dependencies=[Depends(security)], response_model=SimpleResponse)
def sort_meals(
    ordered_ids: List[int],
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Update meal sort order based on list of IDs from the drag-and-drop UI.
    Body example: [150, 156, 158, 159, ...]
    """
    meals = db.query(Meal).filter(Meal.id.in_(ordered_ids), Meal.deleted_at.is_(None)).all()
    meal_by_id = {m.id: m for m in meals}

    for index, meal_id in enumerate(ordered_ids):
        meal = meal_by_id.get(meal_id)
        if meal:
            meal.sort_order = index + 1

    db.commit()

    return SimpleResponse(
        message="Meals sorted successfully",
        data={"count": len(ordered_ids)},
    )


