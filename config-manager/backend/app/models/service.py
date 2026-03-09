from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base


class ServiceGroup(Base):
    __tablename__ = "service_groups"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    services = relationship("Service", back_populates="group", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    group_id = Column(Integer, ForeignKey("service_groups.id", ondelete="CASCADE"))
    name = Column(String(100), nullable=False)
    description = Column(Text)
    default_config_path = Column(String(500))
    config_type = Column(String(20), default="yaml")
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    group = relationship("ServiceGroup", back_populates="services")
    nodes = relationship("ServiceNode", back_populates="service", cascade="all, delete-orphan")


class ServiceNode(Base):
    """服务在某一台服务器上的一个实例。

    为了满足“服务器只添加一次”的需求：
    - 公共的服务器信息（IP、SSH、监控）放在 Server 表；
    - ServiceNode 通过 server_id 关联 Server，并记录该服务在该服务器上的特有配置（如 config_path）。
    """

    __tablename__ = "service_nodes"

    id = Column(Integer, primary_key=True, index=True)

    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"))
    # 可选：关联到复用的物理服务器
    server_id = Column(Integer, ForeignKey("servers.id", ondelete="SET NULL"), nullable=True)

    credential_id = Column(Integer, ForeignKey("ssh_credentials.id", ondelete="SET NULL"))

    name = Column(String(100))
    ip_address = Column(String(50), nullable=False)
    ssh_port = Column(Integer, default=22)

    monitor_port = Column(Integer)
    monitor_type = Column(String(20), default="tcp")

    # 该服务在此服务器上的配置路径（为空则使用 Service.default_config_path）
    config_path = Column(String(500))

    status = Column(String(20), default="unknown")
    last_check_at = Column(DateTime)
    last_error = Column(Text)

    # 最后一次成功推送配置的时间
    last_deploy_at = Column(DateTime)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    service = relationship("Service", back_populates="nodes")
    server = relationship("Server", back_populates="nodes")
    credential = relationship("SSHCredential", back_populates="nodes")
    backups = relationship("ConfigBackup", back_populates="node", cascade="all, delete-orphan")

