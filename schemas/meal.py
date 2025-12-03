from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from schemas.user import Pagination


class MealBase(BaseModel):
    title_en: str = Field(..., min_length=2, max_length=255)
    title_ar: str = Field(..., min_length=2, max_length=255)
    categories: List[str] = Field(default_factory=list)
    calories: Optional[float] = None
    carbs: Optional[float] = None
    protein: Optional[float] = None
    fats: Optional[float] = None
    photo_url: Optional[str] = None
    # validated manually in router so we can customize error response
    nutritionist_email: Optional[str] = None


class MealCreate(MealBase):
    pass


class MealUpdate(BaseModel):
    title_en: Optional[str] = Field(None, min_length=2, max_length=255)
    title_ar: Optional[str] = Field(None, min_length=2, max_length=255)
    categories: Optional[List[str]] = None
    calories: Optional[float] = None
    carbs: Optional[float] = None
    protein: Optional[float] = None
    fats: Optional[float] = None
    photo_url: Optional[str] = None
    nutritionist_email: Optional[str] = None


class MealItem(MealBase):
    id: int
    sort_order: int
    created_at: datetime
    active_status: bool


class MealListResponse(BaseModel):
    message: str
    data: List[MealItem]
    pagination: Pagination


class MealResponse(BaseModel):
    message: str
    data: MealItem


