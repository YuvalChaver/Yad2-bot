import os
from dotenv import load_dotenv

load_dotenv(encoding="utf-8")

def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(f"Missing required environment variable: {key}")
    return value

TELEGRAM_TOKEN = _require("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = _require("TELEGRAM_CHAT_ID")

AREA = int(os.getenv("AREA", "96"))

MIN_PRICE = int(os.getenv("MIN_PRICE", "4000"))
MAX_PRICE = int(os.getenv("MAX_PRICE", "8000"))

CHECK_INTERVAL_MINUTES = int(os.getenv("CHECK_INTERVAL_MINUTES", "15"))
DB_PATH = os.getenv("DB_PATH", "seen_listings.db")
