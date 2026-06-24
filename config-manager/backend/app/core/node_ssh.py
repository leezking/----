"""从 ServiceNode 解析实际 SSH 目标（IP/端口/凭证）。

通过「服务器挂载到服务」创建的节点带有 server_id：连通性应以 Server 表为准，
凭证优先使用节点上单独绑定的 credential_id，否则回退到关联服务器的凭证。
否则会出现：服务器上已配好 SSH，但节点上 credential_id 为空或 IP 未与服务器同步时拉取失败。
"""
from __future__ import annotations

from typing import Optional, Tuple

from app.models.credential import SSHCredential
from app.models.service import ServiceNode


def resolve_node_ssh_target(node: ServiceNode) -> Tuple[str, int, Optional[SSHCredential]]:
    server = node.server if node.server_id else None
    if server is not None:
        host = server.ip_address
        port = server.ssh_port if server.ssh_port is not None else 22
    else:
        host = node.ip_address
        port = node.ssh_port if node.ssh_port is not None else 22

    cred: Optional[SSHCredential] = None
    if node.credential_id is not None:
        cred = node.credential
    elif server is not None:
        cred = server.credential

    return host, port, cred


def missing_credential_message(node: ServiceNode) -> str:
    if node.server_id:
        return (
            "未配置 SSH 凭证：该节点关联了服务器，请在节点上绑定 SSH 凭证，"
            "或在「服务器管理」中为对应服务器配置 SSH 凭证"
        )
    return "未配置SSH凭证"
