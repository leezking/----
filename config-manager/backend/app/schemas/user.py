from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal
from datetime import datetime

# 角色：readonly 只读 | editor 可修改 | admin 管理员（与 is_superuser 配合，仅管理员可进用户管理）
RoleType = Literal["readonly", "editor", "admin"]

class UserBase(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: RoleType = Field(default="editor", description="readonly=只读, editor=可修改, admin=管理员")

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[RoleType] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_superuser: bool
    created_at: datetime
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginRequest(BaseModel):
    username: str
    password: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str
