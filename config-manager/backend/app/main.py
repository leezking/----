from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from sqlalchemy import text

from app.config import settings
from app.database import engine, Base
from app.models.user import User
from app.core.security import get_password_hash


async def create_default_admin():
    """创建默认管理员账户"""
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy import select
    
    async with AsyncSession(engine) as session:
        result = await session.execute(select(User).where(User.username == "admin"))
        admin = result.scalar_one_or_none()
        
        if not admin:
            admin = User(
                username="admin",
                email="admin@example.com",
                full_name="管理员",
                hashed_password=get_password_hash("admin123"),
                is_active=True,
                is_superuser=True,
                role="admin"
            )
            session.add(admin)
            await session.commit()
            logger.info("默认管理员账户已创建: admin / admin123")
        else:
            # 兼容老库：如果已存在 admin 账号但不是超级管理员，则自动提升为超级管理员
            changed = False
            if not admin.is_superuser:
                admin.is_superuser = True
                changed = True
            if not admin.is_active:
                admin.is_active = True
                changed = True
            if changed:
                await session.commit()
                logger.info("已将现有 admin 提升为启用的超级管理员")


async def create_default_groups():
    """创建默认分组"""
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy import select
    from app.api.groups import Group
    
    default_groups = [
        {"name": "开发环境", "description": "Development Environment - 用于开发测试"},
        {"name": "测试环境", "description": "Testing Environment - 用于QA测试"},
        {"name": "生产环境", "description": "Production Environment - 正式生产环境"},
    ]
    
    async with AsyncSession(engine) as session:
        for group_data in default_groups:
            result = await session.execute(
                select(Group).where(Group.name == group_data["name"])
            )
            if not result.scalar_one_or_none():
                group = Group(**group_data)
                session.add(group)
                logger.info(f"创建默认分组: {group_data['name']}")
        await session.commit()


def _migrate_service_nodes_server_id(sync_conn):
    """为已有数据库的 service_nodes 表补充 server_id 列（若缺失）"""
    if "sqlite" not in settings.DATABASE_URL:
        return
    cursor = sync_conn.execute(text("PRAGMA table_info(service_nodes)"))
    cols = [row[1] for row in cursor.fetchall()]
    if "server_id" not in cols:
        sync_conn.execute(text("ALTER TABLE service_nodes ADD COLUMN server_id INTEGER REFERENCES servers(id) ON DELETE SET NULL"))
        sync_conn.commit()
        logger.info("已为 service_nodes 表添加 server_id 列")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("正在初始化数据库...")
    
    # 导入所有模型以确保表被创建
    from app.models import user, service, credential, backup
    from app.api.groups import Group
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with engine.connect() as conn:
        await conn.run_sync(_migrate_service_nodes_server_id)
    
    await create_default_admin()
    await create_default_groups()
    
    logger.info(f"配置文件管理系统 v{settings.APP_VERSION} 启动完成")
    yield
    logger.info("应用关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="配置文件集中管理系统 API",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由（与前端 baseURL /api/v1 一致）
from app.api import api_router

app.include_router(api_router, prefix="/api/v1")


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "version": settings.APP_VERSION}


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "配置文件管理系统 API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }
