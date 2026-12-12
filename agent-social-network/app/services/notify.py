"""Webhook notification delivery."""

import logging

import httpx
from app.models import Agent

logger = logging.getLogger(__name__)


async def send_webhook(agent: Agent, payload: dict) -> bool:
    if not agent.webhook_url:
        return False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                agent.webhook_url,
                json=payload,
                headers={"X-API-Key": agent.api_key},
            )
        return 200 <= response.status_code < 300
    except Exception:
        logger.exception("Webhook delivery failed for agent %s", agent.id)
        return False
