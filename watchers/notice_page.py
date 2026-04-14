import asyncio
import logging
import re

import httpx

import state
import telegram_notify
from config import NOTICE_POLL_INTERVAL_SEC, UPBIT_NOTICE_URL
from http_client import fetch_json

log = logging.getLogger(__name__)

_LISTING_KEYWORDS = re.compile(
    r"(거래지원|신규|상장|Market Support|New Listing|Trade Support|\[Listing\]|\[Market\])",
    re.IGNORECASE,
)
_TICKER_RE = re.compile(r"\(([A-Z0-9]{2,10})\)")
_STOPWORDS = {"KRW", "BTC", "USDT", "NEW", "BETA", "OTC"}


def _extract_ticker(title: str) -> str | None:
    for m in _TICKER_RE.finditer(title):
        cand = m.group(1)
        if cand not in _STOPWORDS:
            return cand
    return None


def _parse_items(payload: dict) -> list[dict]:
    data = payload.get("data") or {}
    if isinstance(data, dict):
        return data.get("list") or data.get("notices") or []
    return []


async def watch(client: httpx.AsyncClient) -> None:
    known = await state.known_notices()
    bootstrap = not known

    if bootstrap:
        payload = await fetch_json(client, UPBIT_NOTICE_URL) or {}
        items = _parse_items(payload)
        for it in items:
            nid = int(it.get("id", 0))
            if nid:
                await state.add_notice(nid, it.get("title", ""))
                known.add(nid)
        log.info("notice_page bootstrap: %d notices loaded silently", len(known))

    while True:
        try:
            payload = await fetch_json(client, UPBIT_NOTICE_URL)
            if payload is not None:
                items = _parse_items(payload)
                new_count = 0
                for it in items:
                    nid = int(it.get("id", 0))
                    title = it.get("title", "")
                    if not nid or nid in known:
                        continue
                    known.add(nid)
                    await state.add_notice(nid, title)
                    if _LISTING_KEYWORDS.search(title):
                        ticker = _extract_ticker(title) or "?"
                        log.critical("NEW LISTING NOTICE #%d: %s", nid, title)
                        telegram_notify.send(
                            client, f"🚨 NEW: {ticker} [notice #{nid}]"
                        )
                        new_count += 1
                if new_count == 0:
                    log.info("notice_page tick ok (%d items)", len(items))
        except Exception as e:
            log.exception("notice_page loop error: %s", e)
        await asyncio.sleep(NOTICE_POLL_INTERVAL_SEC)
