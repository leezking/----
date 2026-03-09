import asyncio
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.service import Service, ServiceNode
from app.schemas.config import NodeStatusResponse, ServiceStatusResponse, MonitorDashboardResponse
from app.core.security import get_current_user
from app.core.wechat_notify import wechat_notifier

router = APIRouter()

async def check_tcp(host: str, port: int, timeout: int = 5) -> tuple[bool, Optional[float]]:
    try:
        start = datetime.now()
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
        response_time = (datetime.now() - start).total_seconds() * 1000
        writer.close()
        await writer.wait_closed()
        return True, response_time
    except:
        return False, None

async def check_node_status(node: ServiceNode) -> NodeStatusResponse:
    """统一使用 TCP 端口检测服务是否在线。

    - 优先使用节点上的 monitor_port；
    - 若未配置，则回退到 SSH 端口（通常是 22，仅用于简单连通性检测）。
    """
    status, response_time, error = "unknown", None, None
    try:
        port = node.monitor_port or node.ssh_port
        success, response_time = await check_tcp(node.ip_address, port)
        status = "online" if success else "offline"
    except Exception as e:
        status, error = "offline", str(e)
    return NodeStatusResponse(
        node_id=node.id,
        ip_address=node.ip_address,
        status=status,
        response_time=response_time,
        last_check_at=datetime.now(),
        error=error,
    )

@router.get("/dashboard", response_model=MonitorDashboardResponse)
async def get_dashboard(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # 预加载 service.group 和 nodes，用于展示“组名：服务名”及节点状态
    result = await db.execute(select(Service).options(selectinload(Service.group), selectinload(Service.nodes)))
    services = result.scalars().all()
    total_services, total_nodes, online_nodes, offline_nodes, unknown_nodes = len(services), 0, 0, 0, 0
    service_statuses = []
    
    for service in services:
        service_total, service_online, service_offline = len(service.nodes), 0, 0
        node_statuses = []
        tasks = [check_node_status(node) for node in service.nodes]
        node_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, node_status in enumerate(node_results):
            if isinstance(node_status, Exception):
                node_status = NodeStatusResponse(node_id=service.nodes[i].id, ip_address=service.nodes[i].ip_address, status="unknown", error=str(node_status))
            node_statuses.append(node_status)
            node = service.nodes[i]
            old_status = node.status
            node.status, node.last_check_at, node.last_error = node_status.status, datetime.now(), node_status.error
            
            if old_status != node_status.status:
                if node_status.status == "offline":
                    await wechat_notifier.send_node_alert(service.name, node.name or node.ip_address, node.ip_address, "offline", node_status.error)
                elif old_status == "offline" and node_status.status == "online":
                    await wechat_notifier.send_node_alert(service.name, node.name or node.ip_address, node.ip_address, "online")
            
            if node_status.status == "online":
                service_online += 1
                online_nodes += 1
            elif node_status.status == "offline":
                service_offline += 1
                offline_nodes += 1
            else:
                unknown_nodes += 1
        
        total_nodes += service_total
        service_statuses.append(
            ServiceStatusResponse(
                service_id=service.id,
                service_name=service.name,
                group_name=service.group.name if getattr(service, "group", None) else None,
                total_nodes=service_total,
                online_nodes=service_online,
                offline_nodes=service_offline,
                nodes=node_statuses,
            )
        )
    
    await db.commit()
    return MonitorDashboardResponse(total_services=total_services, total_nodes=total_nodes, online_nodes=online_nodes, offline_nodes=offline_nodes, unknown_nodes=unknown_nodes, services=service_statuses)

@router.get("/node/{node_id}/status", response_model=NodeStatusResponse)
async def get_node_status(node_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceNode).where(ServiceNode.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        return NodeStatusResponse(node_id=node_id, ip_address="", status="unknown", error="节点不存在")
    status = await check_node_status(node)
    node.status, node.last_check_at, node.last_error = status.status, datetime.now(), status.error
    await db.commit()
    return status

@router.post("/refresh")
async def refresh_all_status(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceNode))
    nodes = result.scalars().all()
    tasks = [check_node_status(node) for node in nodes]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for i, node_status in enumerate(results):
        if not isinstance(node_status, Exception):
            nodes[i].status, nodes[i].last_check_at, nodes[i].last_error = node_status.status, datetime.now(), node_status.error
    await db.commit()
    return {"message": "刷新完成", "checked_nodes": len(nodes)}
