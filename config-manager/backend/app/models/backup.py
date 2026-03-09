from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database import Base

class ConfigBackup(Base):
    __tablename__ = "config_backups"
    id = Column(Integer, primary_key=True, index=True)
    node_id = Column(Integer, ForeignKey("service_nodes.id", ondelete="CASCADE"))
    config_path = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64))
    version = Column(Integer, default=1)
    operator = Column(String(100))
    operation = Column(String(20))
    remark = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    node = relationship("ServiceNode", back_populates="backups")

class OperationLog(Base):
    __tablename__ = "operation_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"))
    username = Column(String(50))
    action = Column(String(50), nullable=False)
    resource_type = Column(String(50))
    resource_id = Column(Integer)
    resource_name = Column(String(200))
    detail = Column(Text)
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    status = Column(String(20), default="success")
    error_message = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
