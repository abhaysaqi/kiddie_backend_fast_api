from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from database.db import Base


class MealCategory(Base):
    __tablename__ = "meal_categories"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # Category titles
    title_en = Column(String, nullable=False)
    title_ar = Column(String, nullable=False)

    # Number of subscription types attached to this category.
    # For now this is a simple counter that can be managed from the UI/backoffice.
    subscription_types_count = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    active_status = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)



