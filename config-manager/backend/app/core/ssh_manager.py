import asyncio
import asyncssh
from typing import Optional, Tuple
from loguru import logger
import tempfile
import os
import hashlib

from app.core.security import decrypt_data, is_credential_decrypt_error
from app.models.credential import SSHCredential
from app.config import settings

def _trunc(s: Optional[str], max_len: int = 4000) -> str:
    if not s:
        return ""
    s = s.strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


class SSHManager:
    async def _get_connection(self, host: str, port: int, username: str, private_key: str, passphrase: Optional[str] = None) -> asyncssh.SSHClientConnection:
        key_file = tempfile.NamedTemporaryFile(mode='w', suffix='.pem', delete=False)
        try:
            key_file.write(private_key)
            key_file.close()
            os.chmod(key_file.name, 0o600)
            connect_options = {
                'host': host, 'port': port, 'username': username,
                'client_keys': [key_file.name], 'known_hosts': None,
                'connect_timeout': settings.SSH_CONNECT_TIMEOUT
            }
            if passphrase:
                connect_options['passphrase'] = passphrase
            return await asyncssh.connect(**connect_options)
        finally:
            try:
                os.unlink(key_file.name)
            except:
                pass

    async def test_connection(self, host: str, port: int, credential: SSHCredential) -> Tuple[bool, str]:
        try:
            private_key = decrypt_data(credential.private_key)
            passphrase = decrypt_data(credential.passphrase) if credential.passphrase else None
            conn = await self._get_connection(host, port, credential.username, private_key, passphrase)
            await conn.run('echo "test"', timeout=10)
            conn.close()
            return True, "连接成功"
        except Exception as e:
            if is_credential_decrypt_error(e):
                logger.warning(
                    "[config_ssh] test_connection decrypt failed | host={} port={} user={} detail={}",
                    host,
                    port,
                    credential.username,
                    str(e)[:500],
                )
                return False, str(e)
            logger.warning(
                "[config_ssh] test_connection failed | host={} port={} user={} err={!r}",
                host,
                port,
                credential.username,
                str(e),
            )
            return False, f"连接失败: {str(e)}"

    async def read_file(self, host: str, port: int, credential: SSHCredential, file_path: str) -> Tuple[bool, str, Optional[str]]:
        # 与 config-manager_bak 一致：仅普通用户 cat（拉取路径需对 SSH 用户可读）
        conn = None
        try:
            private_key = decrypt_data(credential.private_key)
            passphrase = decrypt_data(credential.passphrase) if credential.passphrase else None
            conn = await self._get_connection(host, port, credential.username, private_key, passphrase)
            result = await conn.run(f'cat "{file_path}"', timeout=30)
            if result.exit_status != 0:
                err_out = (result.stderr or result.stdout or "").strip() or f"exit {result.exit_status}"
                logger.warning(
                    "[config_ssh] read_file non-zero exit | host={} port={} user={} path={!r} exit={} stderr={!r} stdout={!r}",
                    host,
                    port,
                    credential.username,
                    file_path,
                    result.exit_status,
                    _trunc(result.stderr, 2000),
                    _trunc(result.stdout, 2000),
                )
                return False, None, f"读取失败（SSH 命令非零退出）: {err_out}"
            return True, result.stdout or "", None
        except Exception as e:
            if is_credential_decrypt_error(e):
                logger.warning(
                    "[config_ssh] read_file decrypt failed | host={} port={} user={} path={!r} detail={}",
                    host,
                    port,
                    credential.username,
                    file_path,
                    str(e)[:800],
                )
                return False, None, str(e)
            logger.exception(
                "[config_ssh] read_file exception | host={} port={} user={} path={!r}",
                host,
                port,
                credential.username,
                file_path,
            )
            return False, None, f"读取失败: {str(e)}"
        finally:
            if conn:
                conn.close()

    async def write_file(self, host: str, port: int, credential: SSHCredential, file_path: str, content: str, use_sudo: bool = True) -> Tuple[bool, Optional[str]]:
        conn = None
        try:
            private_key = decrypt_data(credential.private_key)
            passphrase = decrypt_data(credential.passphrase) if credential.passphrase else None
            sudo_password = decrypt_data(credential.sudo_password) if credential.sudo_password else None
            conn = await self._get_connection(host, port, credential.username, private_key, passphrase)
            
            temp_path = f"/tmp/config_temp_{hashlib.md5(file_path.encode()).hexdigest()}"
            async with conn.start_sftp_client() as sftp:
                async with sftp.open(temp_path, 'w') as f:
                    await f.write(content)
            
            backup_path = f"{file_path}.bak.$(date +%Y%m%d%H%M%S)"
            if use_sudo:
                # 支持两种 sudo 方式：
                # 1）配置了 sudo_password: 通过 echo 密码 | sudo -S 执行；
                # 2）未配置密码但在 sudoers 中设置了 NOPASSWD: 直接 sudo 执行。
                if sudo_password:
                    commands = [
                        f'echo "{sudo_password}" | sudo -S cp "{file_path}" "{backup_path}" 2>/dev/null || true',
                        f'echo "{sudo_password}" | sudo -S cp "{temp_path}" "{file_path}"',
                        f'rm -f "{temp_path}"'
                    ]
                else:
                    commands = [
                        f'sudo cp "{file_path}" "{backup_path}" 2>/dev/null || true',
                        f'sudo cp "{temp_path}" "{file_path}"',
                        f'rm -f "{temp_path}"'
                    ]
            else:
                commands = [
                    f'cp "{file_path}" "{backup_path}" || true',
                    f'cp "{temp_path}" "{file_path}"',
                    f'rm -f "{temp_path}"'
                ]
            
            for i, cmd in enumerate(commands):
                result = await conn.run(cmd, timeout=30)
                if result.exit_status != 0:
                    err = (result.stderr or result.stdout or "").strip() or f"命令执行失败 (exit {result.exit_status})"
                    if "sudo" in cmd and ("password" in err.lower() or "NOPASSWD" in err or "sorry" in err.lower()):
                        err = "需要 sudo 权限但未配置免密或 sudo 密码。请在服务器上为该用户配置 sudoers NOPASSWD，或在凭证中填写 sudo 密码。原始错误: " + err
                    # 不记录完整 cmd（可能含 sudo 密码）
                    logger.warning(
                        "[config_ssh] write_file step failed | host={} port={} user={} target={!r} step_index={} exit={} stderr={!r} stdout={!r}",
                        host,
                        port,
                        credential.username,
                        file_path,
                        i,
                        result.exit_status,
                        _trunc(result.stderr, 2000),
                        _trunc(result.stdout, 2000),
                    )
                    return False, err
            return True, None
        except Exception as e:
            if is_credential_decrypt_error(e):
                logger.warning(
                    "[config_ssh] write_file decrypt failed | host={} port={} user={} target={!r} detail={}",
                    host,
                    port,
                    credential.username,
                    file_path,
                    str(e)[:800],
                )
                return False, str(e)
            logger.exception(
                "[config_ssh] write_file exception | host={} port={} user={} target={!r}",
                host,
                port,
                credential.username,
                file_path,
            )
            return False, f"写入失败: {str(e)}"
        finally:
            if conn:
                conn.close()

    async def execute_command(self, host: str, port: int, credential: SSHCredential, command: str, use_sudo: bool = False) -> Tuple[bool, str, str]:
        conn = None
        requested = command
        try:
            private_key = decrypt_data(credential.private_key)
            passphrase = decrypt_data(credential.passphrase) if credential.passphrase else None
            sudo_password = decrypt_data(credential.sudo_password) if credential.sudo_password else None
            conn = await self._get_connection(host, port, credential.username, private_key, passphrase)
            if use_sudo:
                if sudo_password:
                    command = f'echo "{sudo_password}" | sudo -S {command}'
                else:
                    # 无密码 sudo（需要在 sudoers 中配置 NOPASSWD）
                    command = f"sudo {command}"
            result = await conn.run(command, timeout=settings.SSH_TIMEOUT)
            ok = result.exit_status == 0
            if not ok:
                logger.warning(
                    "[config_ssh] execute_command non-zero exit | host={} port={} user={} requested_cmd={!r} use_sudo={} exit={} stderr={!r} stdout={!r}",
                    host,
                    port,
                    credential.username,
                    requested,
                    use_sudo,
                    result.exit_status,
                    _trunc(result.stderr, 2000),
                    _trunc(result.stdout, 2000),
                )
            return ok, result.stdout or "", result.stderr or ""
        except Exception as e:
            if is_credential_decrypt_error(e):
                logger.warning(
                    "[config_ssh] execute_command decrypt failed | host={} port={} user={} detail={}",
                    host,
                    port,
                    credential.username,
                    str(e)[:800],
                )
                return False, "", str(e)
            logger.exception(
                "[config_ssh] execute_command exception | host={} port={} user={} requested_cmd={!r} use_sudo={}",
                host,
                port,
                credential.username,
                requested,
                use_sudo,
            )
            return False, "", str(e)
        finally:
            if conn:
                conn.close()

ssh_manager = SSHManager()
