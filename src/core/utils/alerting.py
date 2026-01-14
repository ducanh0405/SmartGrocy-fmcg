
import requests
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

def send_slack_alert(message: str, level: str = "INFO", webhook_url: Optional[str] = None) -> None:
    """
    Send an alert to the team's Slack channel.
    
    Args:
        message: The message content to send.
        level: Severity level ("INFO", "WARNING", "ERROR", "CRITICAL").
        webhook_url: Optional override for the webhook URL. Defaults to env var SLACK_WEBHOOK_URL.
    """
    url = webhook_url or os.getenv("SLACK_WEBHOOK_URL")
    if not url:
        logger.warning("SLACK_WEBHOOK_URL not set. Skipping alert.")
        return

    # Color coding based on severity
    colors = {
        "INFO": "#36a64f",      # Green
        "WARNING": "#ffcc00",   # Yellow
        "ERROR": "#ff0000",     # Red
        "CRITICAL": "#7a0019"   # Dark Red
    }
    color = colors.get(level.upper(), "#36a64f")
    
    payload = {
        "text": f"[{level}] SmartGrocy Alert",
        "attachments": [
            {
                "color": color,
                "text": message,
                "footer": "SmartGrocy Orchestrator"
            }
        ]
    }
    
    try:
        response = requests.post(url, json=payload, timeout=5)
        if response.status_code != 200:
            logger.error(f"Failed to send Slack alert: {response.text}")
    except Exception as e:
        # Don't let alerting failures crash the main application
        logger.error(f"Error sending Slack alert: {e}")
