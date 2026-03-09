from fastapi import APIRouter
from app.api import auth, users, services, nodes, configs, credentials, monitor, servers

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(users.router, prefix="/users", tags=["用户管理"])
api_router.include_router(services.router, prefix="/services", tags=["服务管理"])
api_router.include_router(nodes.router, prefix="/nodes", tags=["节点管理"])
api_router.include_router(configs.router, prefix="/configs", tags=["配置管理"])
api_router.include_router(credentials.router, prefix="/credentials", tags=["凭证管理"])
api_router.include_router(servers.router, prefix="/servers", tags=["服务器管理"])
api_router.include_router(monitor.router, prefix="/monitor", tags=["健康监控"])
