from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.models.backup import OperationLog
from app.schemas.user import LoginRequest, Token, UserResponse, ChangePasswordRequest
from app.core.security import verify_password, create_access_token, get_current_user, get_password_hash
from app.config import settings

router = APIRouter()

@router.post("/login", response_model=Token)
async def login(request: Request, login_data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == login_data.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="用户已被禁用")
    access_token = create_access_token(data={"sub": user.username, "user_id": user.id})
    log = OperationLog(user_id=user.id, username=user.username, action="login", resource_type="user", 
                       ip_address=request.client.host if request.client else None, status="success")
    db.add(log)
    await db.commit()
    return Token(access_token=access_token)

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/change-password")
async def change_password(body: ChangePasswordRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """当前登录用户自主修改密码"""
    if not verify_password(body.old_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="原密码错误")
    if len(body.new_password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="新密码至少 6 位")
    current_user.hashed_password = get_password_hash(body.new_password)
    await db.commit()
    return {"message": "密码修改成功"}
