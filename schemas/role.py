from typing import List
from pydantic import BaseModel, Field
from schemas.user import Pagination

class RolePermission(BaseModel):
    module: str = Field(..., min_length=2, max_length=100)
    canView: bool = False
    canCreate: bool = False
    canEdit: bool = False
    canDelete: bool = False

class RoleCreate(BaseModel):
    role_name: str = Field(..., min_length=3, max_length=100)
    permissions: List[RolePermission]

class RoleUpdate(BaseModel):
    role_name: str | None = Field(None, min_length=3, max_length=100)
    permissions: List[RolePermission] | None = None

class RoleItem(BaseModel):
    id: int
    role_name: str
    permissions: List[RolePermission]
    created_at: str
    active_status: bool

class RoleListResponse(BaseModel):
    message: str
    data: List[RoleItem]
    pagination: Pagination

class RoleResponse(BaseModel):
    message: str
    data: RoleItem