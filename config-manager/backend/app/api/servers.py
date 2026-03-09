from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.user import User
from app.models.server import Server
from app.models.service import Service, ServiceNode
from app.schemas.server import ServerCreate, ServerUpdate, ServerResponse, ServerAttachRequest
from app.schemas.service import ServiceNodeResponse
from app.core.security import get_current_user, require_can_edit
from app.core.ssh_manager import ssh_manager


router = APIRouter()


@router.get("", response_model=List[ServerResponse])
async def list_servers(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Server).order_by(Server.id.desc()))
    return result.scalars().all()


@router.post("", response_model=ServerResponse)
async def create_server(
    server_data: ServerCreate,
    current_user: User = Depends(require_can_edit),
    db: AsyncSession = Depends(get_db),
):
    server = Server(**server_data.model_dump())
    db.add(server)
    await db.commit()
    await db.refresh(server)
    return server


@router.put("/{server_id}", response_model=ServerResponse)
async def update_server(
    server_id: int,
    server_data: ServerUpdate,
    current_user: User = Depends(require_can_edit),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Server).where(Server.id == server_id))
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="服务器不存在")
    for field, value in server_data.model_dump(exclude_unset=True).items():
        setattr(server, field, value)
    await db.commit()
    await db.refresh(server)
    return server


@router.delete("/{server_id}")
async def delete_server(
    server_id: int,
    current_user: User = Depends(require_can_edit),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Server).where(Server.id == server_id))
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="服务器不存在")
    await db.delete(server)
    await db.commit()
    return {"message": "删除成功"}


@router.post("/{server_id}/test-connection")
async def test_server_connection(
    server_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # 和节点测试保持一致，预加载 SSH 凭证，避免异步会话下的懒加载问题
    result = await db.execute(
        select(Server).options(selectinload(Server.credential)).where(Server.id == server_id)
    )
    server = result.scalar_one_or_none()
    if not server:
        raise HTTPException(status_code=404, detail="服务器不存在")
    if not server.credential:
        raise HTTPException(status_code=400, detail="服务器未配置 SSH 凭证")

    success, message = await ssh_manager.test_connection(
        server.ip_address, server.ssh_port, server.credential
    )
    return {"success": success, "message": message}


@router.post("/service/{service_id}/attach", response_model=List[ServiceNodeResponse])
async def attach_servers_to_service(
    service_id: int,
    body: ServerAttachRequest,
    current_user: User = Depends(require_can_edit),
    db: AsyncSession = Depends(get_db),
):
    """将一批服务器挂到某个服务下。

    - 服务器只在 Server 表里维护一次（IP、SSH、监控配置等）；
    - 这里为每个 server_id 创建一条 ServiceNode，用于记录该服务在该服务器上的实例。
    """
    # 确认服务存在
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")

    # 查服务器列表
    result = await db.execute(select(Server).where(Server.id.in_(body.server_ids)))
    servers = result.scalars().all()
    server_map = {s.id: s for s in servers}

    nodes: list[ServiceNode] = []
    for sid in body.server_ids:
        server = server_map.get(sid)
        if not server:
            continue

        # 检查是否已存在该服务-服务器的节点，避免重复
        exist_q = await db.execute(
            select(ServiceNode).where(
                ServiceNode.service_id == service_id,
                ServiceNode.server_id == sid,
            )
        )
        if exist_q.scalar_one_or_none():
            continue

        node = ServiceNode(
            service_id=service_id,
            server_id=sid,
            name=server.name,
            ip_address=server.ip_address,
            ssh_port=server.ssh_port,
            credential_id=server.credential_id,
            # 监控端口是“服务实例”级别的，由 ServiceNode 单独维护。
            # 这里根据请求中的默认值初始化，后续仍可在服务界面按节点单独调整。
            monitor_type=body.monitor_type or "tcp",
            monitor_port=body.monitor_port,
            # 配置路径默认留空，前端可单独编辑；为空时使用 Service.default_config_path
        )
        db.add(node)
        nodes.append(node)

    await db.commit()

    if not nodes:
        return []

    # 返回刚创建的节点详情
    ids = [n.id for n in nodes]
    result = await db.execute(
        select(ServiceNode).where(ServiceNode.id.in_(ids)).order_by(ServiceNode.id)
    )
    return result.scalars().all()

