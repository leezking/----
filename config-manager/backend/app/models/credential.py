from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base


class SSHCredential(Base):
    __tablename__ = "ssh_credentials"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    username = Column(String(100), nullable=False)
    private_key = Column(Text, nullable=False)
    passphrase = Column(String(255))
    sudo_password = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # 通过节点直接引用的服务器
    nodes = relationship("ServiceNode", back_populates="credential")
    # 抽象出来的物理服务器
    servers = relationship("Server", back_populates="credential")

