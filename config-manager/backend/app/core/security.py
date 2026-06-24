from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from cryptography.fernet import Fernet, InvalidToken
import base64
import hashlib

from app.config import settings
from app.database import get_db
from app.models.user import User

security = HTTPBearer()


def get_fernet_key() -> bytes:
    key = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
    return base64.urlsafe_b64encode(key)


fernet = Fernet(get_fernet_key())


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8")
    )


def get_password_hash(password: str) -> str:
    """生成密码哈希"""
    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def encrypt_data(data: str) -> str:
    """加密数据"""
    return fernet.encrypt(data.encode()).decode()


def decrypt_data(encrypted_data: str) -> str:
    """解密数据（SSH 私钥等）。失败多为 SECRET_KEY 与入库时不一致。"""
    if not encrypted_data or not str(encrypted_data).strip():
        raise ValueError("待解密内容为空，请检查数据库中凭证字段是否完整")
    try:
        return fernet.decrypt(encrypted_data.encode()).decode()
    except InvalidToken as e:
        raise ValueError(
            "无法解密 SSH 凭证：当前环境的 SECRET_KEY 与保存私钥时使用的密钥不一致，或密文已损坏。"
            "请固定部署中的 SECRET_KEY（与当初录入凭证时相同）；若已更换过密钥，请在「SSH 凭证」中重新粘贴并保存私钥（及可选密码）。"
        ) from e


def is_credential_decrypt_error(exc: BaseException) -> bool:
    """是否为可预期的凭证解密失败（便于日志降级为 warning）。"""
    if not isinstance(exc, ValueError):
        return False
    s = str(exc)
    return "无法解密 SSH 凭证" in s or "待解密内容为空" in s


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """创建访问令牌"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    """解码令牌"""
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """获取当前用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"}
    )
    
    payload = decode_token(credentials.credentials)
    if payload is None:
        raise credentials_exception
    
    username = payload.get("sub")
    user_id = payload.get("user_id")
    
    if not username or not user_id:
        raise credentials_exception
    
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="用户已被禁用")
    
    return user


async def get_current_active_superuser(
    current_user: User = Depends(get_current_user)
) -> User:
    """获取当前超级用户（仅管理员可访问用户管理等）"""
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="权限不足")
    return current_user


def require_can_edit(current_user: User = Depends(get_current_user)) -> User:
    """要求当前用户具备「可修改」权限：管理员或角色为 admin/editor/user，只读用户(readonly)不可写。"""
    if current_user.is_superuser:
        return current_user
    role = getattr(current_user, "role", None)
    if role in ("admin", "editor", "user"):
        return current_user
    raise HTTPException(status_code=403, detail="当前为只读账号，无修改权限")
