from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB

from database.db import Base


class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    role_name = Column(String, unique=True, index=True, nullable=False)
    # Permissions stored as JSON, e.g. list of modules with canView/canEdit/etc.
    permissions = Column(JSONB, nullable=False, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    active_status = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)


