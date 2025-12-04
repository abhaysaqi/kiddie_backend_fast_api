from datetime import datetime
from typing import List

from pydantic import BaseModel, Field

from schemas.user import Pagination


class MealCategoryCreate(BaseModel):
    title_en: str = Field(..., min_length=2, max_length=255)
    title_ar: str = Field(..., min_length=2, max_length=255)


class MealCategoryUpdate(BaseModel):
    title_en: str | None = Field(None, min_length=2, max_length=255)
    title_ar: str | None = Field(None, min_length=2, max_length=255)


class MealCategoryItem(BaseModel):
    id: int
    title_en: str
    title_ar: str
    subscription_types_count: int
    created_at: datetime
    active_status: bool


class MealCategoryListResponse(BaseModel):
    message: str
    data: List[MealCategoryItem]
    pagination: Pagination


class MealCategoryResponse(BaseModel):
    message: str
    data: MealCategoryItem



