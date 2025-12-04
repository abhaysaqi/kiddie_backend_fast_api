from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import ARRAY

from database.db import Base


class DailyMeal(Base):
    """
    Represents the configuration of meals for a given day and category.
    One row per (date, category).
    """

    __tablename__ = "daily_meals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # Calendar day this configuration applies to
    day_date = Column(Date, nullable=False, index=True)

    # Link to meal_categories.id
    category_id = Column(Integer, ForeignKey("meal_categories.id"), nullable=False)

    # Selected meals for that category & day (list of meal IDs)
    meal_ids = Column(ARRAY(Integer), nullable=False, default=list)

    # Default meal among selected meals
    default_meal_id = Column(Integer, ForeignKey("meals.id"), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)



