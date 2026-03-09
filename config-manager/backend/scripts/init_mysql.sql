-- 在本地已有 MySQL 上执行一次即可
-- 创建库、用户并授权；表结构由应用首次启动时自动创建（create_all）

CREATE DATABASE IF NOT EXISTS config_manager
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

-- 创建用户（请将 'your_password' 改为实际密码）
CREATE USER IF NOT EXISTS 'config_manager'@'%' IDENTIFIED BY 'your_password';

GRANT ALL PRIVILEGES ON config_manager.* TO 'config_manager'@'%';
FLUSH PRIVILEGES;
