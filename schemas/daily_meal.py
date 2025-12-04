from datetime import date
from typing import List

from pydantic import BaseModel, Field


class DailyMealCategoryConfig(BaseModel):
    category_id: int = Field(..., description="ID of the meal category (e.g. Breakfast)")
    meal_ids: List[int] = Field(
        default_factory=list,
        description="IDs of meals available for this category on the given day",
    )
    default_meal_id: int | None = Field(
        None,
        description="ID of the default meal among meal_ids for this category and day",
    )


class DailyMealsForDay(BaseModel):
    day_date: date
    categories: List[DailyMealCategoryConfig]


class DailyMealsDayResponse(BaseModel):
    message: str
    data: DailyMealsForDay


class CalendarDaySummary(BaseModel):
    day_date: date
    # Short list of meal titles for display in the calendar (flattened per day)
    meals: List[str]


class DailyMealsCalendarResponse(BaseModel):
    message: str
    data: List[CalendarDaySummary]



