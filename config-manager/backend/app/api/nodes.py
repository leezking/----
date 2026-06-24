from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.service import ServiceNode, Service
from app.models.server import Server
from app.schemas.service import ServiceNodeCreate, ServiceNodeUpdate, ServiceNodeResponse, ServiceNodeWithCredential
from app.core.security import get_current_user, require_can_edit
from app.core.ssh_manager import ssh_manager
from app.core.node_ssh import resolve_node_ssh_target, missing_credential_message

router = APIRouter()

@router.get("/{node_id}", response_model=ServiceNodeWithCredential)
async def get_node(node_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceNode).options(selectinload(ServiceNode.credential)).where(ServiceNode.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    return node

@router.post("/service/{service_id}", response_model=ServiceNodeResponse)
async def create_node(service_id: int, node_data: ServiceNodeCreate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).where(Service.id == service_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="服务不存在")
    node = ServiceNode(service_id=service_id, **node_data.model_dump())
    db.add(node)
    await db.commit()
    await db.refresh(node)
    return node

@router.put("/{node_id}", response_model=ServiceNodeResponse)
async def update_node(node_id: int, node_data: ServiceNodeUpdate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceNode).where(ServiceNode.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    for field, value in node_data.model_dump(exclude_unset=True).items():
        setattr(node, field, value)
    await db.commit()
    await db.refresh(node)
    return node

@router.delete("/{node_id}")
async def delete_node(node_id: int, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceNode).where(ServiceNode.id == node_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    await db.delete(node)
    await db.commit()
    return {"message": "删除成功"}

@router.post("/{node_id}/test-connection")
async def test_node_connection(node_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ServiceNode)
        .options(
            selectinload(ServiceNode.credential),
            selectinload(ServiceNode.server).selectinload(Server.credential),
        )
        .where(ServiceNode.id == node_id)
    )
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="节点不存在")
    host, port, cred = resolve_node_ssh_target(node)
    if not cred:
        raise HTTPException(status_code=400, detail=missing_credential_message(node))
    success, message = await ssh_manager.test_connection(host, port, cred)
    return {"success": success, "message": message}
