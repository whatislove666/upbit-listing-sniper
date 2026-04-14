import asyncio
import logging

import httpx

import state
import telegram_notify
from config import POLL_INTERVAL_SEC, UPBIT_MARKET_URL
from http_client import fetch_json

log = logging.getLogger(__name__)


async def watch(client: httpx.AsyncClient) -> None:
    known = await state.known_markets()
    bootstrap = not known

    if bootstrap:
        data = await fetch_json(client, UPBIT_MARKET_URL) or []
        symbols = [m["market"] for m in data]
        await state.add_markets(symbols)
        known = set(symbols)
        log.info("market_api bootstrap: %d symbols loaded silently", len(symbols))

    while True:
        try:
            data = await fetch_json(client, UPBIT_MARKET_URL)
            if data is not None:
                current = {m["market"] for m in data}
                new = current - known
                if new:
                    for sym in sorted(new):
                        log.critical("NEW MARKET DETECTED: %s", sym)
                        telegram_notify.send(client, f"🚨 NEW: {sym} [market_api]")
                    await state.add_markets(list(new))
                    known |= new
                else:
                    log.info("market_api tick ok (%d markets)", len(current))
        except Exception as e:
            log.exception("market_api loop error: %s", e)
        await asyncio.sleep(POLL_INTERVAL_SEC)
