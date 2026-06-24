from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select
from app.database import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.core.security import get_current_active_superuser, get_password_hash

router = APIRouter()

@router.get("", response_model=List[UserResponse])
async def list_users(skip: int = 0, limit: int = 100, current_user: User = Depends(get_current_active_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).offset(skip).limit(limit))
    return result.scalars().all()

@router.post("", response_model=UserResponse)
async def create_user(user_data: UserCreate, current_user: User = Depends(get_current_active_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == user_data.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    if len(user_data.password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="密码至少 6 位")
    # 若角色为 admin，则同时标记为超级管理员，具备用户管理等权限
    is_superuser = user_data.role == "admin"
    user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=get_password_hash(user_data.password),
        role=user_data.role,
        is_superuser=is_superuser,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: int, user_data: UserUpdate, current_user: User = Depends(get_current_active_superuser), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    update_data = user_data.model_dump(exclude_unset=True)

    if user_id == current_user.id:
        if "password" in update_data:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="当前账号密码请通过右上角“修改密码”功能修改")
        if update_data.get("is_active") is False:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能禁用当前登录账号")
        if "role" in update_data and update_data["role"] != "admin":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能降低当前登录账号的管理员权限")

    if "password" in update_data:
        if len(update_data["password"]) < 6:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="密码至少 6 位")
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

    target_is_superuser = user.is_superuser
    target_is_active = user.is_active
    new_role = update_data.get("role")
    if new_role is not None:
        target_is_superuser = new_role == "admin"
        update_data["is_superuser"] = target_is_superuser
    if "is_active" in update_data:
        target_is_active = bool(update_data["is_active"])

    if user.is_superuser and (not target_is_superuser or not target_is_active):
        result = await db.execute(
            select(func.count())
            .select_from(User)
            .where(User.id != user.id, User.is_superuser == True, User.is_active == True)
        )
        if (result.scalar() or 0) == 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="至少需要保留一个启用的管理员账号")

    for field, value in update_data.items():
        setattr(user, field, value)
    await db.commit()
    await db.refresh(user)
    return user

@router.delete("/{user_id}")
async def delete_user(user_id: int, current_user: User = Depends(get_current_active_superuser), db: AsyncSession = Depends(get_db)):
    if user_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能删除自己")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    await db.delete(user)
    await db.commit()
    return {"message": "删除成功"}
