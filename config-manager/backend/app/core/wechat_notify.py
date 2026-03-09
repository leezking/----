import httpx
from typing import Optional, List
from loguru import logger
from app.config import settings

class WeChatNotifier:
    def __init__(self):
        self.webhook_url = settings.WECHAT_WEBHOOK_URL
        self.enabled = settings.WECHAT_ENABLED

    async def send_markdown(self, content: str) -> bool:
        if not self.enabled or not self.webhook_url:
            return False
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.webhook_url, json={"msgtype": "markdown", "markdown": {"content": content}}, timeout=10)
                return response.json().get("errcode") == 0
        except Exception as e:
            logger.error(f"企业微信通知发送异常: {e}")
            return False

    async def send_node_alert(self, service_name: str, node_name: str, ip_address: str, status: str, error: Optional[str] = None):
        status_text = "离线 🔴" if status == "offline" else "恢复在线 🟢"
        color = "warning" if status == "offline" else "info"
        content = f"""### 服务节点状态告警
> **服务名称**: {service_name}
> **节点名称**: {node_name}
> **IP地址**: {ip_address}
> **当前状态**: <font color="{color}">{status_text}</font>
"""
        if error:
            content += f"> **错误信息**: {error}\n"
        await self.send_markdown(content)

    async def send_config_change_alert(self, operator: str, service_name: str, node_name: str, ip_address: str, config_path: str, action: str):
        action_text = {"push": "推送配置", "restore": "恢复配置"}.get(action, action)
        content = f"""### 配置变更通知
> **操作人**: {operator}
> **操作类型**: {action_text}
> **服务名称**: {service_name}
> **节点名称**: {node_name}
> **IP地址**: {ip_address}
> **配置路径**: {config_path}
"""
        await self.send_markdown(content)

wechat_notifier = WeChatNotifier()
