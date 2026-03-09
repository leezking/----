from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

class Settings(BaseSettings):
    APP_NAME: str = "配置文件管理系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    # 本地/开发可用 SQLite；生产建议 MySQL，例：mysql+asyncmy://用户:密码@主机:3306/库名
    DATABASE_URL: str = "sqlite+aiosqlite:///./config_manager.db"
    SECRET_KEY: str = "your-super-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    SSH_TIMEOUT: int = 30
    SSH_CONNECT_TIMEOUT: int = 10
    MAX_BACKUP_VERSIONS: int = 50
    BACKUP_DIR: str = "./backups"
    HEALTH_CHECK_INTERVAL: int = 60
    PING_TIMEOUT: int = 5
    TELNET_TIMEOUT: int = 5
    WECHAT_WEBHOOK_URL: Optional[str] = None
    WECHAT_ENABLED: bool = False

    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
