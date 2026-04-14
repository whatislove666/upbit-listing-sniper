import asyncio
import logging

import state
from config import LOG_LEVEL
from http_client import build_client
from watchers import market_api, notice_page

logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s.%(msecs)03d [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("sniper")


async def run() -> None:
    await state.init()
    async with build_client() as client:
        log.info("Upbit Listing Sniper started")
        try:
            await asyncio.gather(
                market_api.watch(client),
                notice_page.watch(client),
            )
        except asyncio.CancelledError:
            log.info("Shutdown requested")
            raise


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
