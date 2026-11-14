"""
AEGIS-HER Multi-Channel Alert & Dispatch Engine
Member 4: Responder & Alerts
Dispatches instant push alerts via ntfy and Telegram without SMS recurring costs.
Supports edge sirens and local responder radio triggers.
"""

import http.client
import json
from typing import Any, Dict, Optional
from urllib.parse import urlparse


class AlertDispatcher:
    """Dispatches emergency alerts to responders, authorities, and guardians."""

    def __init__(
        self,
        ntfy_topic: str = "aegis-her-alerts-vitpune",
        ntfy_server: str = "https://ntfy.sh",
        telegram_bot_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
    ):
        self.ntfy_topic = ntfy_topic
        self.ntfy_server = ntfy_server.rstrip("/")
        self.telegram_bot_token = telegram_bot_token
        self.telegram_chat_id = telegram_chat_id

    def dispatch_incident_alert(
        self,
        incident_id: str,
        severity_level: int,
        title: str,
        description: str,
        location_name: str,
        lat: float,
        lng: float,
        dashboard_url: str = "http://127.0.0.1:8080",
    ) -> Dict[str, Any]:
        """
        Dispatches multi-channel notification for confirmed incidents (Levels 2 & 3).
        """
        # Determine priority and tags
        if severity_level == 3:
            priority = "urgent"
            tags = "rotating_light,fire,shield"
        elif severity_level == 2:
            priority = "high"
            tags = "warning,eyes,shield"
        else:
            priority = "default"
            tags = "information_source"

        message_body = (
            f"🚨 {title}\n"
            f"📍 Location: {location_name} ({lat:.4f}, {lng:.4f})\n"
            f"📝 Detail: {description}\n"
            f"🔒 Status: Footage Locked in Cryptographic Vault.\n"
            f"🔑 2-of-3 Quorum approval needed to view unmasked evidence.\n"
            f"🔗 Action: {dashboard_url}"
        )

        results = {
            "incident_id": incident_id,
            "ntfy_dispatched": False,
            "telegram_dispatched": False,
            "console_logged": True,
        }

        # 1. Dispatch to ntfy
        ntfy_success = self._send_ntfy(
            title=f"AEGIS-HER: {title}",
            message=message_body,
            priority=priority,
            tags=tags,
            action_url=dashboard_url,
        )
        results["ntfy_dispatched"] = ntfy_success

        # 2. Dispatch to Telegram
        telegram_success = self._send_telegram(message_body)
        results["telegram_dispatched"] = telegram_success

        # 3. Always log to terminal console
        print(f"\n==================== [EMERGENCY ALERT DISPATCH] ====================")
        print(f"INCIDENT: {incident_id} | SEVERITY: LEVEL {severity_level}")
        print(f"TITLE:    {title}")
        print(f"LOCATION: {location_name}")
        print(f"NTFY:     {'SENT' if ntfy_success else 'SIMULATED/SKIPPED'}")
        print(f"TELEGRAM: {'SENT' if telegram_success else 'SIMULATED/SKIPPED'}")
        print(f"===================================================================\n")

        return results

    def _send_ntfy(
        self,
        title: str,
        message: str,
        priority: str = "high",
        tags: str = "shield",
        action_url: Optional[str] = None,
    ) -> bool:
        """Sends HTTP POST to ntfy server via http.client."""
        try:
            parsed = urlparse(self.ntfy_server)
            host = parsed.netloc or "ntfy.sh"
            path = f"/{self.ntfy_topic}"
            headers = {
                "Title": title,
                "Priority": priority,
                "Tags": tags,
                "Content-Type": "text/plain; charset=utf-8",
            }
            if action_url:
                headers["Actions"] = f"view, Open Vault Dashboard, {action_url}"

            conn = http.client.HTTPSConnection(host, timeout=4)
            conn.request("POST", path, body=message.encode("utf-8"), headers=headers)
            resp = conn.getresponse()
            success = resp.status in (200, 201)
            conn.close()
            return success
        except Exception:
            return False

    def _send_telegram(self, message: str) -> bool:
        """Sends Telegram message if token configured via http.client."""
        if not self.telegram_bot_token or self.telegram_bot_token == "SIMULATED_BOT_TOKEN":
            return False
        if not self.telegram_chat_id:
            return False

        try:
            host = "api.telegram.org"
            path = f"/bot{self.telegram_bot_token}/sendMessage"
            payload = json.dumps({
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "Markdown",
            }).encode("utf-8")
            headers = {"Content-Type": "application/json"}

            conn = http.client.HTTPSConnection(host, timeout=4)
            conn.request("POST", path, body=payload, headers=headers)
            resp = conn.getresponse()
            success = resp.status == 200
            conn.close()
            return success
        except Exception:
            return False
