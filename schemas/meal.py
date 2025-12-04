from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from schemas.user import Pagination


class MealBase(BaseModel):
    # Titles are still required at schema level
    title_en: str = Field(..., min_length=2, max_length=255)
    title_ar: str = Field(..., min_length=2, max_length=255)
    # Categories list itself is optional here; we enforce "at least one" in the router
    categories: List[str] = Field(default_factory=list)
    # Nutrition values + photo_url are optional at schema level so we can
    # return custom 400 messages instead of FastAPI's default 422.
    calories: Optional[float] = None
    carbs: Optional[float] = None
    protein: Optional[float] = None
    fats: Optional[float] = None
    photo_url: Optional[str] = None
    # validated manually in router so we can customize error response
    nutritionist_email: Optional[str] = None


class MealCreate(MealBase):
    """
    Used for creating meals. Required fields for business rules are enforced
    in the router so we can provide custom error responses.
    """
    pass


class MealUpdate(BaseModel):
    # All fields remain optional on update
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


