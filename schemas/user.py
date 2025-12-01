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


