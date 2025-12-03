from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String
from sqlalchemy.dialects.postgresql import ARRAY

from database.db import Base


class Meal(Base):
    __tablename__ = "meals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    title_en = Column(String, nullable=False)
    title_ar = Column(String, nullable=False)

    # List of category names, e.g. ["Back to school", "Snack"]
    categories = Column(ARRAY(String), nullable=False, default=list)

    calories = Column(Float, nullable=True)
    carbs = Column(Float, nullable=True)
    protein = Column(Float, nullable=True)
    fats = Column(Float, nullable=True)

    # Optional image URL or file path
    photo_url = Column(String, nullable=True)

    nutritionist_email = Column(String, nullable=True)

    sort_order = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    active_status = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)


