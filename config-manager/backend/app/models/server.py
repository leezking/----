from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.database import Base


class Server(Base):
    """物理/虚拟服务器，供多个服务复用。

    一个 Server 表示一台机器（IP + SSH 配置），
    具体某个服务在这台机器上的配置，由 ServiceNode 记录。
    """

    __tablename__ = "servers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    ip_address = Column(String(50), nullable=False, unique=True, index=True)
    ssh_port = Column(Integer, default=22)
    credential_id = Column(Integer, ForeignKey("ssh_credentials.id", ondelete="SET NULL"))

    # 服务器自身只维护基础连通信息，具体服务的端口和监控配置放在 ServiceNode 上
    status = Column(String(20), default="unknown")
    last_check_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    credential = relationship("SSHCredential", back_populates="servers")
    nodes = relationship("ServiceNode", back_populates="server", cascade="all, delete-orphan")

