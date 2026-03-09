from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, Field


class ServerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    ip_address: str = Field(..., max_length=50)
    ssh_port: int = 22
    credential_id: Optional[int] = None


class ServerCreate(ServerBase):
    pass


class ServerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    ssh_port: Optional[int] = None
    credential_id: Optional[int] = None


class ServerResponse(ServerBase):
    id: int
    status: str
    last_check_at: Optional[datetime] = None
    last_error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ServerAttachRequest(BaseModel):
    """将服务器批量关联到某个服务。"""

    server_ids: List[int] = Field(..., min_length=1)
    # 以下为该批次绑定时的默认监控设置（可选）
    monitor_type: Optional[str] = "tcp"
    monitor_port: Optional[int] = None

