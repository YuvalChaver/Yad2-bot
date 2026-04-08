import argparse
import asyncio
import logging

import config
from database import init_db, is_new, mark_seen, clear_seen
from notifier import send_listing, send_startup_message
from scraper import fetch_listings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


async def check_once() -> None:
    logger.info(
        "Checking Yad2 — area=%s price=%s-%s ILS",
        config.AREA,
        config.MIN_PRICE,
        config.MAX_PRICE,
    )

    listings = await fetch_listings(
        area=config.AREA,
        min_price=config.MIN_PRICE,
        max_price=config.MAX_PRICE,
    )

    new_count = 0
    for listing in listings:
        if await is_new(listing.id):
            success = await send_listing(listing)
            if success:
                await mark_seen(listing.id)
                new_count += 1
                await asyncio.sleep(0.5)  # stay under Telegram's 30 msg/sec limit

    logger.info("Done — %d new listing(s) sent", new_count)


async def main(reset: bool) -> None:
    logger.info("Initializing database...")
    await init_db()

    if reset:
        deleted = await clear_seen()
        logger.info("Reset: cleared %d seen listing(s) from database.", deleted)

    logger.info("Sending startup notification...")
    await send_startup_message()

    interval = config.CHECK_INTERVAL_MINUTES * 60

    while True:
        try:
            await check_once()
        except Exception:
            logger.exception("Unexpected error during check cycle")

        logger.info("Sleeping for %d minutes...", config.CHECK_INTERVAL_MINUTES)
        await asyncio.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear seen listings so all current listings are re-sent.",
    )
    args = parser.parse_args()
    asyncio.run(main(reset=args.reset))
