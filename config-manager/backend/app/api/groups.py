from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func as sql_func
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db, Base
from app.models.user import User
from app.models.service import Service
from app.core.security import get_current_user

router = APIRouter()


# ==================== 分组数据库模型 ====================

class Group(Base):
    """分组模型"""
    __tablename__ = "groups"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=sql_func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=sql_func.now())


# ==================== Pydantic 模型 ====================

class GroupBase(BaseModel):
    name: str
    description: Optional[str] = None


class GroupCreate(GroupBase):
    pass


class GroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class GroupResponse(GroupBase):
    id: int
    service_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ==================== API 路由 ====================

@router.get("", response_model=List[GroupResponse])
async def get_groups(
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取分组列表"""
    query = select(Group)
    
    if search:
        query = query.where(Group.name.contains(search))
    
    query = query.offset(skip).limit(limit).order_by(Group.id.desc())
    result = await db.execute(query)
    groups = result.scalars().all()
    
    # 获取每个分组的服务数量
    response = []
    for group in groups:
        count_query = select(func.count(Service.id)).where(Service.group_id == group.id)
        count_result = await db.execute(count_query)
        service_count = count_result.scalar() or 0
        
        response.append(GroupResponse(
            id=group.id,
            name=group.name,
            description=group.description,
            service_count=service_count,
            created_at=group.created_at,
            updated_at=group.updated_at
        ))
    
    return response


@router.post("", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    group_data: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """创建分组"""
    # 检查名称是否已存在
    existing = await db.execute(select(Group).where(Group.name == group_data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="分组名称已存在")
    
    group = Group(**group_data.model_dump())
    db.add(group)
    await db.commit()
    await db.refresh(group)
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        service_count=0,
        created_at=group.created_at,
        updated_at=group.updated_at
    )


@router.get("/{group_id}", response_model=GroupResponse)
async def get_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取分组详情"""
    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(status_code=404, detail="分组不存在")
    
    # 获取服务数量
    count_query = select(func.count(Service.id)).where(Service.group_id == group_id)
    count_result = await db.execute(count_query)
    service_count = count_result.scalar() or 0
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        service_count=service_count,
        created_at=group.created_at,
        updated_at=group.updated_at
    )


@router.put("/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: int,
    group_data: GroupUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """更新分组"""
    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(status_code=404, detail="分组不存在")
    
    # 检查名称是否重复
    if group_data.name and group_data.name != group.name:
        existing = await db.execute(select(Group).where(Group.name == group_data.name))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="分组名称已存在")
    
    update_data = group_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(group, key, value)
    
    await db.commit()
    await db.refresh(group)
    
    # 获取服务数量
    count_query = select(func.count(Service.id)).where(Service.group_id == group_id)
    count_result = await db.execute(count_query)
    service_count = count_result.scalar() or 0
    
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        service_count=service_count,
        created_at=group.created_at,
        updated_at=group.updated_at
    )


@router.delete("/{group_id}")
async def delete_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除分组"""
    result = await db.execute(select(Group).where(Group.id == group_id))
    group = result.scalar_one_or_none()
    
    if not group:
        raise HTTPException(status_code=404, detail="分组不存在")
    
    # 检查是否有关联的服务
    count_query = select(func.count(Service.id)).where(Service.group_id == group_id)
    count_result = await db.execute(count_query)
    service_count = count_result.scalar() or 0
    
    if service_count > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"该分组下有 {service_count} 个服务，无法删除。请先删除或移动相关服务。"
        )
    
    await db.delete(group)
    await db.commit()
    
    return {"message": "分组删除成功"}
