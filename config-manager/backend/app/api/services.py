from typing import List, Optional
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.config import settings
from app.models.user import User
from app.models.service import ServiceGroup, Service, ServiceNode
from app.schemas.service import (ServiceGroupCreate, ServiceGroupUpdate, ServiceGroupResponse, ServiceGroupWithServices,
                                  ServiceCreate, ServiceUpdate, ServiceResponse, ServiceWithNodes)
from app.core.security import get_current_user, require_can_edit

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/groups", response_model=List[ServiceGroupWithServices])
async def list_service_groups(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceGroup).options(selectinload(ServiceGroup.services).selectinload(Service.nodes)).order_by(ServiceGroup.sort_order, ServiceGroup.id))
    return result.scalars().all()

@router.post("/groups", response_model=ServiceGroupResponse)
async def create_service_group(group_data: ServiceGroupCreate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    group = ServiceGroup(**group_data.model_dump())
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return group

@router.put("/groups/{group_id}", response_model=ServiceGroupResponse)
async def update_service_group(group_id: int, group_data: ServiceGroupUpdate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceGroup).where(ServiceGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="分组不存在")
    for field, value in group_data.model_dump(exclude_unset=True).items():
        setattr(group, field, value)
    await db.commit()
    await db.refresh(group)
    return group

@router.delete("/groups/{group_id}")
async def delete_service_group(group_id: int, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceGroup).where(ServiceGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="分组不存在")
    await db.delete(group)
    await db.commit()
    return {"message": "删除成功"}

@router.get("", response_model=List[ServiceWithNodes])
async def list_services(group_id: Optional[int] = None, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    query = select(Service).options(selectinload(Service.nodes))
    if group_id:
        query = query.where(Service.group_id == group_id)
    result = await db.execute(query.order_by(Service.sort_order, Service.id))
    return result.scalars().all()

@router.post("", response_model=ServiceWithNodes)
async def create_service(service_data: ServiceCreate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    try:
        service_dict = service_data.model_dump(exclude={'nodes'})
        # 确保 group_id 存在，避免 DB 非空约束报错
        if service_dict.get("group_id") is None:
            raise HTTPException(status_code=400, detail="请选择所属分组")
        service = Service(**service_dict)
        db.add(service)
        await db.flush()
        if service_data.nodes:
            for node_data in service_data.nodes:
                db.add(ServiceNode(service_id=service.id, **node_data.model_dump()))
        await db.commit()
        result = await db.execute(select(Service).options(selectinload(Service.nodes)).where(Service.id == service.id))
        return result.scalar_one()
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("创建服务失败")
        await db.rollback()
        detail = str(e) if settings.DEBUG else "创建服务失败，请稍后重试"
        raise HTTPException(status_code=500, detail=detail)

@router.get("/{service_id}", response_model=ServiceWithNodes)
async def get_service(service_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).options(selectinload(Service.nodes)).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")
    return service

@router.put("/{service_id}", response_model=ServiceResponse)
async def update_service(service_id: int, service_data: ServiceUpdate, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")
    for field, value in service_data.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    await db.commit()
    await db.refresh(service)
    return service

@router.delete("/{service_id}")
async def delete_service(service_id: int, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).where(Service.id == service_id))
    service = result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="服务不存在")
    await db.delete(service)
    await db.commit()
    return {"message": "删除成功"}
