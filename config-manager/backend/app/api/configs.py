from typing import List
from datetime import datetime
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.user import User
from app.models.service import ServiceNode
from app.models.server import Server
from app.models.backup import ConfigBackup, OperationLog
from app.schemas.config import (ConfigPullRequest, ConfigPullResponse, ConfigPushRequest, ConfigPushResponse,
                                 ConfigRestartRequest, ConfigRestartResponse,
                                 ConfigValidateRequest, ConfigValidateResponse, ConfigDiffRequest, ConfigDiffResponse,
                                 ConfigDiffItem, ConfigBackupResponse, ConfigRestoreRequest)
from app.core.security import get_current_user, require_can_edit
from app.core.ssh_manager import ssh_manager
from app.core.node_ssh import resolve_node_ssh_target, missing_credential_message
from app.core.config_validator import config_validator
from app.core.wechat_notify import wechat_notifier

router = APIRouter()

@router.post("/pull", response_model=List[ConfigPullResponse])
async def pull_configs(request: Request, pull_data: ConfigPullRequest, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    results = []
    for node_id in pull_data.node_ids:
        result = await db.execute(
            select(ServiceNode)
            .options(
                selectinload(ServiceNode.credential),
                selectinload(ServiceNode.service),
                selectinload(ServiceNode.server).selectinload(Server.credential),
            )
            .where(ServiceNode.id == node_id)
        )
        node = result.scalar_one_or_none()
        if not node:
            logger.warning(
                "[config_api] pull failed | operator={} reason=node_not_found node_id={}",
                current_user.username,
                node_id,
            )
            results.append(ConfigPullResponse(node_id=node_id, node_name=None, ip_address="", config_path="", content="", success=False, error="节点不存在"))
            continue
        config_path = node.config_path or node.service.default_config_path
        host, port, cred = resolve_node_ssh_target(node)
        if not config_path:
            logger.warning(
                "[config_api] pull skipped | operator={} node_id={} node_name={!r} target={}:{} reason=no_config_path",
                current_user.username,
                node_id,
                node.name,
                host,
                port,
            )
            results.append(
                ConfigPullResponse(
                    node_id=node_id,
                    node_name=node.name,
                    ip_address=host,
                    config_path="",
                    content="",
                    success=False,
                    error="未配置配置文件路径（节点未填路径且服务未设置默认路径）",
                )
            )
            continue
        if not cred:
            logger.warning(
                "[config_api] pull skipped | operator={} node_id={} node_name={!r} target={}:{} path={!r} reason=no_ssh_credential server_id={}",
                current_user.username,
                node_id,
                node.name,
                host,
                port,
                config_path,
                node.server_id,
            )
            results.append(
                ConfigPullResponse(
                    node_id=node_id,
                    node_name=node.name,
                    ip_address=host,
                    config_path=config_path,
                    content="",
                    success=False,
                    error=missing_credential_message(node),
                )
            )
            continue
        success, content, error = await ssh_manager.read_file(host, port, cred, config_path)
        if not success and error:
            logger.warning(
                "[config_api] pull read failed | operator={} node_id={} service={} node_name={!r} ssh_user={} target={}:{} path={!r} detail={}",
                current_user.username,
                node_id,
                node.service.name if node.service else None,
                node.name,
                cred.username,
                host,
                port,
                config_path,
                error,
            )
        if success:
            version_result = await db.execute(select(ConfigBackup.version).where(ConfigBackup.node_id == node_id).order_by(desc(ConfigBackup.version)).limit(1))
            last_version = version_result.scalar() or 0
            backup = ConfigBackup(node_id=node_id, config_path=config_path, content=content, content_hash=hashlib.md5(content.encode()).hexdigest(),
                                  version=last_version + 1, operator=current_user.username, operation="pull", remark="拉取配置")
            db.add(backup)
        if error:
            error = f"{host}:{port} → {config_path} — {error}"
        results.append(ConfigPullResponse(node_id=node_id, node_name=node.name, ip_address=host, config_path=config_path, content=content or "", success=success, error=error))
    db.add(OperationLog(user_id=current_user.id, username=current_user.username, action="pull_config", resource_type="config",
                        detail=f"拉取配置，节点ID: {pull_data.node_ids}", ip_address=request.client.host if request.client else None, status="success"))
    await db.commit()
    return results

@router.post("/push", response_model=ConfigPushResponse)
async def push_config(request: Request, push_data: ConfigPushRequest, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ServiceNode)
        .options(
            selectinload(ServiceNode.credential),
            selectinload(ServiceNode.service),
            selectinload(ServiceNode.server).selectinload(Server.credential),
        )
        .where(ServiceNode.id == push_data.node_id)
    )
    node = result.scalar_one_or_none()
    if not node:
        logger.warning(
            "[config_api] push failed | operator={} reason=node_not_found node_id={}",
            current_user.username,
            push_data.node_id,
        )
        raise HTTPException(status_code=404, detail="节点不存在")
    config_path = node.config_path or node.service.default_config_path
    if not config_path:
        logger.warning(
            "[config_api] push failed | operator={} node_id={} reason=no_config_path",
            current_user.username,
            push_data.node_id,
        )
        raise HTTPException(status_code=400, detail="未配置配置文件路径")
    host, port, cred = resolve_node_ssh_target(node)
    if not cred:
        logger.warning(
            "[config_api] push failed | operator={} node_id={} target={}:{} reason=no_ssh_credential server_id={}",
            current_user.username,
            push_data.node_id,
            host,
            port,
            node.server_id,
        )
        raise HTTPException(status_code=400, detail=missing_credential_message(node))
    
    valid, errors, _ = config_validator.validate(push_data.content, node.service.config_type)
    if not valid:
        raise HTTPException(status_code=400, detail=f"配置格式错误: {'; '.join(errors)}")
    
    success, old_content, read_err = await ssh_manager.read_file(host, port, cred, config_path)
    backup_id = None
    if not success and read_err:
        logger.info(
            "[config_api] push pre-backup read skipped | operator={} node_id={} ssh_user={} target={}:{} path={!r} ssh_detail={}",
            current_user.username,
            push_data.node_id,
            cred.username,
            host,
            port,
            config_path,
            read_err,
        )
    if success and old_content:
        version_result = await db.execute(select(ConfigBackup.version).where(ConfigBackup.node_id == push_data.node_id).order_by(desc(ConfigBackup.version)).limit(1))
        last_version = version_result.scalar() or 0
        backup = ConfigBackup(node_id=push_data.node_id, config_path=config_path, content=old_content, content_hash=hashlib.md5(old_content.encode()).hexdigest(),
                              version=last_version + 1, operator=current_user.username, operation="push", remark=push_data.remark or "推送配置前备份")
        db.add(backup)
        await db.flush()
        backup_id = backup.id
    
    write_ok, write_err = await ssh_manager.write_file(host, port, cred, config_path, push_data.content, use_sudo=True)
    if not write_ok:
        logger.error(
            "[config_api] push write failed | operator={} node_id={} service={} node_name={!r} ssh_user={} target={}:{} path={!r} err={}",
            current_user.username,
            push_data.node_id,
            node.service.name if node.service else None,
            node.name,
            cred.username,
            host,
            port,
            config_path,
            write_err,
        )
        raise HTTPException(
            status_code=500,
            detail=f"推送失败 [{host}:{port} {config_path}]（用户 {cred.username}）: {write_err or '写入远端文件未成功'}",
        )

    # 记录该节点最后一次成功推送配置的时间
    node.last_deploy_at = datetime.utcnow()
    
    db.add(OperationLog(user_id=current_user.id, username=current_user.username, action="push_config", resource_type="config",
                        resource_id=push_data.node_id, resource_name=f"{node.service.name}/{node.name or host}",
                        detail=f"推送配置到 {host}:{config_path}", ip_address=request.client.host if request.client else None, status="success"))
    await db.commit()
    await wechat_notifier.send_config_change_alert(current_user.username, node.service.name, node.name or host, host, config_path, "push")
    return ConfigPushResponse(
        node_id=push_data.node_id,
        success=True,
        backup_id=backup_id,
        error=None,
    )

@router.post("/restart", response_model=List[ConfigRestartResponse])
async def restart_nodes(request: Request, restart_data: ConfigRestartRequest, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    command = restart_data.command.strip()
    if not command:
        raise HTTPException(status_code=400, detail="请填写重启命令")

    results: list[ConfigRestartResponse] = []
    for node_id in restart_data.node_ids:
        result = await db.execute(
            select(ServiceNode)
            .options(
                selectinload(ServiceNode.credential),
                selectinload(ServiceNode.service),
                selectinload(ServiceNode.server).selectinload(Server.credential),
            )
            .where(ServiceNode.id == node_id)
        )
        node = result.scalar_one_or_none()
        if not node:
            results.append(ConfigRestartResponse(node_id=node_id, success=False, error="节点不存在"))
            continue

        host, port, cred = resolve_node_ssh_target(node)
        if not cred:
            results.append(
                ConfigRestartResponse(
                    node_id=node_id,
                    node_name=node.name,
                    ip_address=host,
                    success=False,
                    error=missing_credential_message(node),
                )
            )
            continue

        ok, out, err = await ssh_manager.execute_command(host, port, cred, command, use_sudo=True)
        if not ok:
            logger.warning(
                "[config_api] restart command failed | operator={} node_id={} service={} node_name={!r} target={}:{} cmd={!r} ssh_user={} stderr={!r} stdout={!r}",
                current_user.username,
                node_id,
                node.service.name if node.service else None,
                node.name,
                host,
                port,
                command,
                cred.username,
                (err or "")[:2000],
                (out or "")[:2000],
            )

        results.append(
            ConfigRestartResponse(
                node_id=node_id,
                node_name=node.name,
                ip_address=host,
                success=ok,
                output=(out or None),
                error=(err or None) if not ok else None,
            )
        )

        db.add(
            OperationLog(
                user_id=current_user.id,
                username=current_user.username,
                action="restart_service",
                resource_type="node",
                resource_id=node_id,
                resource_name=f"{node.service.name if node.service else ''}/{node.name or host}",
                detail=f"执行重启命令: {command}",
                ip_address=request.client.host if request.client else None,
                status="success" if ok else "failed",
                error_message=(err or None) if not ok else None,
            )
        )

    await db.commit()
    return results

@router.post("/validate", response_model=ConfigValidateResponse)
async def validate_config(validate_data: ConfigValidateRequest, current_user: User = Depends(get_current_user)):
    valid, errors, warnings = config_validator.validate(validate_data.content, validate_data.config_type)
    return ConfigValidateResponse(valid=valid, errors=errors, warnings=warnings)

@router.post("/diff", response_model=ConfigDiffResponse)
async def diff_configs(diff_data: ConfigDiffRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    configs = []
    for node_id in diff_data.node_ids:
        result = await db.execute(
            select(ServiceNode)
            .options(
                selectinload(ServiceNode.credential),
                selectinload(ServiceNode.service),
                selectinload(ServiceNode.server).selectinload(Server.credential),
            )
            .where(ServiceNode.id == node_id)
        )
        node = result.scalar_one_or_none()
        if not node:
            continue
        config_path = node.config_path or node.service.default_config_path
        if not config_path:
            continue
        host, port, cred = resolve_node_ssh_target(node)
        if not cred:
            continue
        success, content, _ = await ssh_manager.read_file(host, port, cred, config_path)
        if success:
            configs.append(ConfigDiffItem(node_id=node_id, node_name=node.name, ip_address=host, content=content))
    return ConfigDiffResponse(configs=configs)

@router.get("/backups/{node_id}", response_model=List[ConfigBackupResponse])
async def list_backups(node_id: int, limit: int = 20, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ConfigBackup).where(ConfigBackup.node_id == node_id).order_by(desc(ConfigBackup.version)).limit(limit))
    return result.scalars().all()

@router.get("/backup/{backup_id}", response_model=ConfigBackupResponse)
async def get_backup(backup_id: int, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ConfigBackup).where(ConfigBackup.id == backup_id))
    backup = result.scalar_one_or_none()
    if not backup:
        raise HTTPException(status_code=404, detail="备份不存在")
    return backup

@router.post("/restore", response_model=ConfigPushResponse)
async def restore_config(request: Request, restore_data: ConfigRestoreRequest, current_user: User = Depends(require_can_edit), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ConfigBackup).where(ConfigBackup.id == restore_data.backup_id))
    backup = result.scalar_one_or_none()
    if not backup:
        raise HTTPException(status_code=404, detail="备份不存在")
    push_request = ConfigPushRequest(node_id=backup.node_id, content=backup.content, remark=restore_data.remark or f"恢复到版本 {backup.version}")
    return await push_config(request, push_request, current_user, db)
