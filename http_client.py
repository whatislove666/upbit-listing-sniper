import asyncio
import logging
import random
from typing import Any

import httpx

from config import USER_AGENTS, UPBIT_HEADERS_BASE

log = logging.getLogger(__name__)

_BACKOFF_START = 1.0
_BACKOFF_MAX = 30.0


def _headers() -> dict[str, str]:
    return {**UPBIT_HEADERS_BASE, "User-Agent": random.choice(USER_AGENTS)}


def build_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        http2=True,
        timeout=httpx.Timeout(connect=3.0, read=5.0, write=5.0, pool=5.0),
        limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
    )


async def fetch_json(client: httpx.AsyncClient, url: str) -> Any | None:
    backoff = _BACKOFF_START
    while True:
        try:
            r = await client.get(url, headers=_headers())
            if r.status_code == 429 or r.status_code >= 500:
                log.warning("HTTP %s on %s — backoff %.1fs", r.status_code, url, backoff)
            else:
                r.raise_for_status()
                return r.json()
        except (httpx.HTTPError, httpx.TransportError) as e:
            log.warning("Request failed %s (%s) — backoff %.1fs", url, e, backoff)
        await asyncio.sleep(backoff)
        backoff = min(backoff * 2, _BACKOFF_MAX)
