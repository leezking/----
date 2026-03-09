from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ServiceGroupBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    sort_order: int = 0

class ServiceGroupCreate(ServiceGroupBase):
    pass

class ServiceGroupUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    sort_order: Optional[int] = None

class ServiceGroupResponse(ServiceGroupBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class SSHCredentialBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    username: str

class SSHCredentialCreate(SSHCredentialBase):
    private_key: str
    passphrase: Optional[str] = None
    sudo_password: Optional[str] = None

class SSHCredentialUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    username: Optional[str] = None
    private_key: Optional[str] = None
    passphrase: Optional[str] = None
    sudo_password: Optional[str] = None

class SSHCredentialResponse(SSHCredentialBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class ServiceNodeBase(BaseModel):
    name: Optional[str] = None
    ip_address: str
    ssh_port: int = 22
    monitor_port: Optional[int] = None
    monitor_type: str = "tcp"
    config_path: Optional[str] = None
    credential_id: Optional[int] = None

class ServiceNodeCreate(ServiceNodeBase):
    pass

class ServiceNodeUpdate(BaseModel):
    name: Optional[str] = None
    ip_address: Optional[str] = None
    ssh_port: Optional[int] = None
    monitor_port: Optional[int] = None
    monitor_type: Optional[str] = None
    config_path: Optional[str] = None
    credential_id: Optional[int] = None

class ServiceNodeResponse(ServiceNodeBase):
    id: int
    service_id: int
    status: str
    last_check_at: Optional[datetime] = None
    last_error: Optional[str] = None
    last_deploy_at: Optional[datetime] = None
    created_at: datetime
    class Config:
        from_attributes = True

class ServiceNodeWithCredential(ServiceNodeResponse):
    credential: Optional[SSHCredentialResponse] = None

class ServiceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    default_config_path: Optional[str] = None
    config_type: str = "yaml"
    sort_order: int = 0

class ServiceCreate(ServiceBase):
    group_id: Optional[int] = None
    nodes: Optional[List[ServiceNodeCreate]] = None

class ServiceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    group_id: Optional[int] = None
    default_config_path: Optional[str] = None
    config_type: Optional[str] = None
    sort_order: Optional[int] = None

class ServiceResponse(ServiceBase):
    id: int
    group_id: Optional[int] = None
    created_at: datetime
    class Config:
        from_attributes = True

class ServiceWithNodes(ServiceResponse):
    nodes: List[ServiceNodeResponse] = []

class ServiceGroupWithServices(ServiceGroupResponse):
    services: List[ServiceWithNodes] = []
