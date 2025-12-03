from datetime import datetime
from typing import List

from pydantic import BaseModel, Field

from schemas.user import Pagination


class SubscriptionGoalCreate(BaseModel):
    name_en: str = Field(..., min_length=2, max_length=255)
    name_ar: str = Field(..., min_length=2, max_length=255)


class SubscriptionGoalUpdate(BaseModel):
    name_en: str | None = Field(None, min_length=2, max_length=255)
    name_ar: str | None = Field(None, min_length=2, max_length=255)


class SubscriptionGoalItem(BaseModel):
    id: int
    name_en: str
    name_ar: str
    created_at: datetime
    active_status: bool


class SubscriptionGoalListResponse(BaseModel):
    message: str
    data: List[SubscriptionGoalItem]
    pagination: Pagination


class SubscriptionGoalResponse(BaseModel):
    message: str
    data: SubscriptionGoalItem


