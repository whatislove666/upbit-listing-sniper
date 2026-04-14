import asyncio
import logging

import httpx

from config import TELEGRAM_API, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

log = logging.getLogger(__name__)


async def _post(client: httpx.AsyncClient, text: str) -> None:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.error("Telegram not configured — skipped: %s", text)
        return
    try:
        r = await client.post(
            TELEGRAM_API,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": text,
                "disable_web_page_preview": True,
            },
            timeout=5.0,
        )
        if r.status_code != 200:
            log.error("Telegram %s: %s", r.status_code, r.text[:200])
    except httpx.HTTPError as e:
        log.error("Telegram send failed: %s", e)


def send(client: httpx.AsyncClient, text: str) -> None:
    asyncio.create_task(_post(client, text))
