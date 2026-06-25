# 配置文件管理系统

一个面向内网运维场景的配置集中管理平台，用于统一维护服务器、服务实例、SSH 凭证和远程配置文件。系统支持节点在线状态监控、YAML/JSON 配置拉取、浏览器编辑、语法校验、推送前备份、历史版本查看、配置恢复和独立重启控制，适合管理多项目、多环境、多服务器上的配置变更。

## 项目背景

随着项目数量、部署环境和服务器节点不断增加，配置文件会分散在不同机器、不同目录和不同服务实例中。传统方式通常需要运维人员逐台登录服务器，手动查找路径、备份文件、修改配置、校验格式、重启服务，不仅操作复杂，也容易出现漏改、误改、版本不一致和回滚困难等问题。

本系统的目标是把这些分散操作统一到一个管理平台中：服务器、服务、节点、凭证、配置路径、在线状态、配置历史和推送操作都集中维护。这样可以减少重复登录和手工修改，让多项目配置变更更清晰、更可控，也方便后续审计、回滚和批量处理。

## 界面预览

### 监控大屏

![监控大屏](./docs/images/dashboard.png)

### 服务管理

![服务管理](./docs/images/services.png)

## 核心功能

- **监控大屏**：统计服务总数、节点总数、在线节点、离线节点，并按服务展示每台节点的状态和响应耗时。
- **服务器管理**：维护物理机或虚拟机的名称、IP、SSH 端口和默认 SSH 凭证，服务器可复用到多个服务实例。
- **服务管理**：按分组维护服务，支持默认配置路径、配置类型（YAML/JSON）和多个节点实例。
- **凭证管理**：集中维护 SSH 私钥、passphrase、sudo 密码等连接信息，供服务器或节点使用。
- **配置编辑**：通过 SSH 拉取远端配置，在 Monaco 编辑器中编辑，支持语法校验、推送前 diff、单节点推送和批量推送。线上配置写入、恢复和重启操作均需高危弹窗二次确认，并手动输入“确认”后才会执行。
- **服务重启**：提供独立的重启入口，可对当前节点或选中节点执行自定义重启命令，例如 `systemctl restart xxx`、`docker compose restart xxx`。
- **备份与恢复**：拉取和推送前都会在系统内生成历史版本，推送时还会在远端生成 `.bak.时间戳` 备份，可按版本恢复。
- **用户与权限**：默认创建管理员账号，支持用户管理、登录鉴权和密码修改。
- **可选通知**：后端预留企业微信 Webhook 配置，可用于节点状态和配置变更提醒。

## 技术栈

| 模块 | 技术 |
| --- | --- |
| 前端 | Vue 3、TypeScript、Vite、Vue Router、Pinia、Element Plus、Monaco Editor |
| 后端 | FastAPI、SQLAlchemy 2、Pydantic、Uvicorn |
| SSH 与配置 | asyncssh、paramiko、PyYAML、配置语法校验 |
| 数据库 | 开发默认 SQLite，生产推荐 MySQL |
| 部署 | Docker、Docker Compose、Nginx |

## 项目结构

```text
config-manager
├── backend                 # FastAPI 后端服务
│   ├── app
│   │   ├── api             # 认证、用户、服务、节点、配置、监控等接口
│   │   ├── core            # SSH、鉴权、配置校验、通知等核心能力
│   │   ├── models          # SQLAlchemy 数据模型
│   │   └── schemas         # Pydantic 请求/响应模型
│   ├── scripts             # MySQL 初始化脚本
│   └── requirements.txt
├── frontend                # Vue 3 前端应用
│   ├── src
│   │   ├── api             # Axios 请求封装
│   │   ├── router          # 页面路由
│   │   ├── stores          # Pinia 状态
│   │   └── views           # 页面组件
│   └── package.json
├── docs                    # 项目说明与部署文档
│   └── images              # README 截图素材
├── data                    # 容器挂载数据目录
├── docker-compose.yml
└── README.md
```

## 快速启动

### 方式一：本地开发启动

环境要求：

- Python 3.12
- Node.js 18+

启动后端：

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

启动前端：

```powershell
cd frontend
npm install
npm run dev
```

访问地址：

- 前端页面：http://localhost:3000
- 后端健康检查：http://127.0.0.1:8000/api/health
- 后端接口文档：http://127.0.0.1:8000/docs

首次启动后端会自动创建数据库表、默认管理员和默认环境分组。

默认账号：

```text
用户名：admin
密码：admin123
```

首次登录后建议立即修改默认密码。

### 方式二：Docker Compose 部署

生产或演示环境可使用 Docker Compose。当前 `docker-compose.yml` 使用外部数据库连接，需要先准备 `.env`：

```bash
SECRET_KEY=请替换为强随机密钥
DATABASE_URL=mysql+asyncmy://config_manager:你的密码@host.docker.internal:3306/config_manager?charset=utf8mb4
```

如果使用 MySQL，先执行初始化脚本：

```bash
mysql -u root -p < backend/scripts/init_mysql.sql
```

构建并启动：

```bash
docker compose build --no-cache
docker compose up -d
```

访问地址：

- 前端页面：http://localhost:3000
- 后端 API：http://localhost:8000
- 健康检查：http://localhost:8000/api/health

## 使用流程

1. **登录系统**  
   打开前端页面，使用 `admin / admin123` 登录。

2. **维护 SSH 凭证**  
   进入「凭证管理」，添加用于连接远程服务器的 SSH 私钥、用户名、passphrase 或 sudo 密码。

3. **维护服务器**  
   进入「服务器管理」，添加服务器名称、IP、SSH 端口和默认凭证。服务器代表一台可复用的物理机或虚拟机。

4. **维护服务和节点**  
   进入「服务管理」，先创建分组和服务，再把服务器关联到服务下。服务可配置默认配置路径和配置类型；节点可覆盖配置路径、监控端口等实例级信息。

5. **查看监控状态**  
   进入「监控大屏」，查看服务和节点在线情况。系统会通过 TCP 检测节点状态，并记录响应耗时。

6. **拉取与编辑配置**  
   在服务节点上进入配置编辑页，点击「拉取当前」或「拉取选中」，系统通过 SSH 读取远端配置并保存一条历史版本。配置会显示在 Monaco 编辑器中，可直接编辑并进行 YAML/JSON 语法校验。

7. **推送配置**  
   推送前系统会展示远端当前内容和待推送内容的 diff。确认后，系统先保存历史版本并在远端创建 `.bak.时间戳` 文件，再写入新配置。

8. **按需重启服务**  
   重启操作独立于配置推送，可点击「重启当前」或「重启选中」，填写实际重启命令，例如 `systemctl restart nginx` 或 `docker compose restart usercenter`。系统会通过 SSH 执行命令，方便按需控制配置生效时机。

9. **历史与恢复**  
   在配置编辑页打开「历史版本」，可查看拉取、推送前备份等记录，也可以将某个历史版本恢复到目标节点。

## 关键配置

后端配置来源于 `.env`，常用变量如下：

| 变量 | 说明 | 默认值 |
| --- | --- | --- |
| `APP_NAME` | 应用名称 | `配置文件管理系统` |
| `DATABASE_URL` | 数据库连接，开发可用 SQLite，生产推荐 MySQL | `sqlite+aiosqlite:///./config_manager.db` |
| `SECRET_KEY` | JWT 签名密钥，生产必须替换 | `your-super-secret-key-change-in-production` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 登录令牌有效期 | `1440` |
| `SSH_TIMEOUT` | SSH 操作超时时间 | `30` |
| `SSH_CONNECT_TIMEOUT` | SSH 连接超时时间 | `10` |
| `HEALTH_CHECK_INTERVAL` | 健康检查间隔 | `60` |
| `WECHAT_ENABLED` | 是否启用企业微信通知 | `false` |
| `WECHAT_WEBHOOK_URL` | 企业微信机器人 Webhook | 空 |

开发环境可参考：

```text
backend/.env.example
```

## API 说明

后端使用 FastAPI，主要接口前缀为：

```text
/api/v1
```

常用模块：

- `/api/v1/auth`：登录、获取当前用户、修改密码
- `/api/v1/users`：用户管理
- `/api/v1/servers`：服务器管理、连接测试、服务关联
- `/api/v1/services`：服务、服务分组管理
- `/api/v1/nodes`：服务节点管理、节点连接测试
- `/api/v1/configs`：配置拉取、推送、校验、diff、备份、恢复
- `/api/v1/credentials`：SSH 凭证管理
- `/api/v1/monitor`：监控大屏、节点状态、状态刷新

更多接口可在后端启动后访问 Swagger 文档：

```text
http://127.0.0.1:8000/docs
```

## 数据与备份

- 本地开发默认使用 SQLite，数据库文件位于后端运行目录。
- Docker 部署时 `./data` 会挂载到后端容器 `/app/data`。
- 配置历史版本保存在数据库表 `config_backups` 中。
- 推送配置时，远端原文件会额外生成 `.bak.时间戳` 备份。
- 生产环境建议使用 MySQL，并定期执行数据库备份。

## 安全建议

- 生产环境必须替换 `SECRET_KEY`。
- 首次登录后立即修改默认管理员密码。
- 生产环境建议通过 Nginx、Caddy 或 Traefik 配置 HTTPS。
- 不建议将 3000、8000 端口直接暴露到公网。
- SSH 私钥、sudo 密码、数据库密码等敏感信息不要提交到代码仓库。
- 对生产配置执行推送前，建议先在测试环境拉取、校验和对比。
- 推送、恢复、重启等线上影响操作均需在高危弹窗中输入“确认”后才会执行。

## 相关文档

- [本地启动说明](docs/本地启动说明.md)
- [生产部署说明](docs/生产部署.md)
- [项目审核与规划](docs/项目审核与规划.md)
