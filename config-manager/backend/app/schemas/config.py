from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class ConfigPullRequest(BaseModel):
    node_ids: List[int] = Field(..., min_length=1)

class ConfigPullResponse(BaseModel):
    node_id: int
    node_name: Optional[str]
    ip_address: str
    config_path: str
    content: str
    success: bool
    error: Optional[str] = None

class ConfigPushRequest(BaseModel):
    node_id: int
    content: str
    remark: Optional[str] = None

class ConfigPushResponse(BaseModel):
    node_id: int
    success: bool
    backup_id: Optional[int] = None
    error: Optional[str] = None

class ConfigRestartRequest(BaseModel):
    node_ids: List[int] = Field(..., min_length=1)
    command: str = Field(..., min_length=1, max_length=500)

class ConfigRestartResponse(BaseModel):
    node_id: int
    node_name: Optional[str] = None
    ip_address: str = ""
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None

class ConfigValidateRequest(BaseModel):
    content: str
    config_type: str = "yaml"

class ConfigValidateResponse(BaseModel):
    valid: bool
    errors: List[str] = []
    warnings: List[str] = []

class ConfigDiffRequest(BaseModel):
    node_ids: List[int] = Field(..., min_length=1, max_length=10)

class ConfigDiffItem(BaseModel):
    node_id: int
    node_name: Optional[str]
    ip_address: str
    content: str

class ConfigDiffResponse(BaseModel):
    configs: List[ConfigDiffItem]

class ConfigBackupResponse(BaseModel):
    id: int
    node_id: int
    config_path: str
    content: str
    version: int
    operator: Optional[str]
    operation: str
    remark: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class ConfigRestoreRequest(BaseModel):
    backup_id: int
    remark: Optional[str] = None

class NodeStatusResponse(BaseModel):
    node_id: int
    ip_address: str
    status: str
    response_time: Optional[float] = None
    last_check_at: Optional[datetime] = None
    error: Optional[str] = None

class ServiceStatusResponse(BaseModel):
    service_id: int
    service_name: str
    group_name: Optional[str] = None
    total_nodes: int
    online_nodes: int
    offline_nodes: int
    nodes: List[NodeStatusResponse]

class MonitorDashboardResponse(BaseModel):
    total_services: int
    total_nodes: int
    online_nodes: int
    offline_nodes: int
    unknown_nodes: int
    services: List[ServiceStatusResponse]

class OperationLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    username: Optional[str]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[int]
    resource_name: Optional[str]
    detail: Optional[str]
    ip_address: Optional[str]
    status: str
    error_message: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True
