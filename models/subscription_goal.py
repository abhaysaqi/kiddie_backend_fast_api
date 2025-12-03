from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String

from database.db import Base


class SubscriptionGoal(Base):
    __tablename__ = "subscription_goals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name_en = Column(String, nullable=False)
    name_ar = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    active_status = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)


