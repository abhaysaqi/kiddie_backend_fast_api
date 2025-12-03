from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


Roles = Literal[
    "super-admin",
    "logistics",
    "kitchen",
    "customer-service",
    "operations-manager",
    "accountant",
]


class UserCreate(BaseModel):
    fullname: str = Field(..., min_length=3, max_length=50)
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=50)
    role: Roles


class UserLogin(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)


class UserOut(BaseModel):
    user_id: int
    fullname: str
    username: str
    role: Roles

    model_config = ConfigDict(from_attributes=True)


class TokenData(BaseModel):
    user_id: int
    role: Roles


# ---------------- RESPONSE SCHEMAS ----------------
class LoginData(BaseModel):
    access_token: str
    userId: int
    role: Roles


class LoginResponse(BaseModel):
    message: str
    data: LoginData


class AddRoleData(BaseModel):
    access_token: str
    userId: int
    role: Roles
    created_by: str


class AddRoleResponse(BaseModel):
    message: str
    data: AddRoleData


class DashboardData(BaseModel):
    user_id: int
    username: str
    fullname: str
    role: Roles


class DashboardResponse(BaseModel):
    message: str
    data: DashboardData


class UserListItem(BaseModel):
    user_id: int
    fullname: str
    username: str
    role: Roles
    active_status: bool


class Pagination(BaseModel):
    page: int
    perPage: int
    pageCount: int
    total: int


class UserListResponse(BaseModel):
    message: str
    data: list[UserListItem]
    pagination: Pagination


class SimpleResponse(BaseModel):
    message: str
    data: dict

