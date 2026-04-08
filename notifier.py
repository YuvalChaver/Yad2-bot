import logging

from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
from scraper import Listing

logger = logging.getLogger(__name__)

_bot = Bot(token=TELEGRAM_TOKEN)


async def send_listing(listing: Listing) -> bool:
    """Send a listing notification to the configured Telegram chat. Returns True on success."""
    try:
        await _bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=listing.format_message(),
            parse_mode=ParseMode.MARKDOWN,
            disable_web_page_preview=False,
        )
        logger.info("Sent notification for listing %s", listing.id)
        return True
    except TelegramError as e:
        logger.error("Telegram send failed for listing %s: %s", listing.id, e)
        return False


async def send_startup_message() -> None:
    try:
        await _bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text="✅ *Yad2 Monitor started*\nI'll notify you when new matching listings appear.",
            parse_mode=ParseMode.MARKDOWN,
        )
    except TelegramError as e:
        logger.warning("Could not send startup message: %s", e)
