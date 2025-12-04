from datetime import date, datetime
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer
from sqlalchemy import and_
from sqlalchemy.orm import Session

from database.db import SessionLocal
from models.daily_meal import DailyMeal
from models.meal import Meal
from models.meal_category import MealCategory
from routers.auth import get_current_user
from schemas.daily_meal import (
    CalendarDaySummary,
    DailyMealCategoryConfig,
    DailyMealsCalendarResponse,
    DailyMealsDayResponse,
    DailyMealsForDay,
)
from schemas.user import UserOut


router = APIRouter(prefix="/daily-meals", tags=["daily-meals"])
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


def parse_date_param(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format, expected YYYY-MM-DD")


@router.get(
    "/calendar",
    dependencies=[Depends(security)],
    response_model=DailyMealsCalendarResponse,
)
def get_meals_calendar(
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
):
    """
    Returns a summary of meals per day for the given month, used by the calendar view.
    """
    first_day = date(year, month, 1)
    if month == 12:
        last_day = date(year + 1, 1, 1)
    else:
        last_day = date(year, month + 1, 1)

    daily_meals: List[DailyMeal] = (
        db.query(DailyMeal)
        .filter(and_(DailyMeal.day_date >= first_day, DailyMeal.day_date < last_day))
        .all()
    )

    # Preload all referenced meals to avoid N+1 queries
    all_meal_ids: set[int] = set()
    for dm in daily_meals:
        all_meal_ids.update(dm.meal_ids or [])
        if dm.default_meal_id:
            all_meal_ids.add(dm.default_meal_id)

    meals_by_id: Dict[int, Meal] = {}
    if all_meal_ids:
        meals: List[Meal] = db.query(Meal).filter(Meal.id.in_(list(all_meal_ids))).all()
        meals_by_id = {m.id: m for m in meals}

    # Aggregate titles per day
    by_date: Dict[date, List[str]] = {}
    for dm in daily_meals:
        titles: List[str] = by_date.setdefault(dm.day_date, [])
        for mid in dm.meal_ids or []:
            meal = meals_by_id.get(mid)
            if meal:
                titles.append(meal.title_en)

    summaries: List[CalendarDaySummary] = [
        CalendarDaySummary(day_date=d, meals=titles) for d, titles in sorted(by_date.items())
    ]

    return DailyMealsCalendarResponse(
        message="Daily meals calendar fetched successfully",
        data=summaries,
    )


@router.get(
    "/{day_date}",
    dependencies=[Depends(security)],
    response_model=DailyMealsDayResponse,
)
def get_meals_for_day(
    day_date: str,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Returns the configuration of meals per category for the selected day.
    """
    target_date = parse_date_param(day_date)

    daily_meals: List[DailyMeal] = (
        db.query(DailyMeal).filter(DailyMeal.day_date == target_date).all()
    )

    categories: List[DailyMealCategoryConfig] = [
        DailyMealCategoryConfig(
            category_id=dm.category_id,
            meal_ids=dm.meal_ids or [],
            default_meal_id=dm.default_meal_id,
        )
        for dm in daily_meals
    ]

    return DailyMealsDayResponse(
        message="Daily meals for day fetched successfully",
        data=DailyMealsForDay(day_date=target_date, categories=categories),
    )


@router.put(
    "/{day_date}",
    dependencies=[Depends(security)],
    response_model=DailyMealsDayResponse,
)
def upsert_meals_for_day(
    day_date: str,
    payload: DailyMealsForDay,
    current_user: UserOut = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    """
    Creates or updates the configuration of meals per category for the selected day.
    The provided payload replaces existing configuration for that day.
    """
    target_date = parse_date_param(day_date)
    if payload.day_date != target_date:
        raise HTTPException(
            status_code=400,
            detail="day_date in path and body must match (YYYY-MM-DD)",
        )

    # Validate that categories exist
    category_ids = [c.category_id for c in payload.categories]
    if category_ids:
        existing_cats = (
            db.query(MealCategory).filter(MealCategory.id.in_(category_ids)).all()
        )
        existing_cat_ids = {c.id for c in existing_cats}
        missing = sorted(set(category_ids) - existing_cat_ids)
        if missing:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown category_id(s): {missing}",
            )

    # Validate meals and default_meal_id
    all_meal_ids: set[int] = set()
    for cfg in payload.categories:
        all_meal_ids.update(cfg.meal_ids)
        if cfg.default_meal_id is not None:
            all_meal_ids.add(cfg.default_meal_id)

    if all_meal_ids:
        existing_meals = db.query(Meal).filter(Meal.id.in_(list(all_meal_ids))).all()
        existing_meal_ids = {m.id for m in existing_meals}
        missing_meals = sorted(all_meal_ids - existing_meal_ids)
        if missing_meals:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown meal_id(s): {missing_meals}",
            )

    # Ensure default_meal_id is among meal_ids when set
    for cfg in payload.categories:
        if cfg.default_meal_id is not None and cfg.default_meal_id not in cfg.meal_ids:
            raise HTTPException(
                status_code=400,
                detail=f"default_meal_id {cfg.default_meal_id} must be in meal_ids for category {cfg.category_id}",
            )

    # Remove existing rows for this date
    db.query(DailyMeal).filter(DailyMeal.day_date == target_date).delete()

    # Insert new configuration
    for cfg in payload.categories:
        dm = DailyMeal(
            day_date=target_date,
            category_id=cfg.category_id,
            meal_ids=list(cfg.meal_ids),
            default_meal_id=cfg.default_meal_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        db.add(dm)

    db.commit()

    return DailyMealsDayResponse(
        message="Daily meals for day saved successfully",
        data=payload,
    )



