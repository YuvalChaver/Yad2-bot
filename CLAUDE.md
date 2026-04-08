# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Project Does

A Python async bot that polls the Yad2 real-estate rental API for new listings matching configured filters (area + price range), then sends Telegram messages for unseen listings. State is persisted in SQLite so only genuinely new listings trigger notifications.

## Running the Bot

```bash
# Install dependencies
pip install -r requirements.txt

# Create your .env file from the template
cp .env.example .env
# Fill in TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, and Yad2 area/price filters

# Run
python main.py
```

## Architecture

| File | Role |
|---|---|
| `main.py` | Entry point. Runs the `check_once()` loop with `asyncio.sleep`. |
| `scraper.py` | Calls `gw.yad2.co.il` internal API via `curl_cffi` (Chrome TLS impersonation). Returns `list[Listing]`. |
| `database.py` | Async SQLite wrapper (`aiosqlite`). `is_new()` / `mark_seen()` track listing IDs. |
| `notifier.py` | Sends Markdown-formatted Telegram messages via `python-telegram-bot` v20. |
| `config.py` | Loads and validates `.env` variables. All other modules import from here. |

## Key Design Decisions

- **`curl_cffi` over Playwright**: Yad2 uses Cloudflare. `curl_cffi` bypasses it at the TLS handshake level by impersonating Chrome fingerprints — no headless browser needed. If Yad2 starts blocking this too, switch `impersonate="chrome120"` to a newer version or add `AsyncSession(impersonate="chrome", ja3=...)`.
- **Yad2 internal API**: The bot talks to `gw.yad2.co.il/feed-search-legacy/realestate/rent` (the same endpoint the Yad2 website uses). This avoids HTML parsing. If the endpoint changes, check browser DevTools → Network for requests to `gw.yad2.co.il`.
- **Response parsing**: The API nests listings at `data.feed.feed_items`. Items with `type == "ad"` or `"promotion"` are skipped. If the structure changes, `scraper.py:_parse_listing` and the navigation chain in `fetch_listings` are the places to fix.

## Finding Yad2 Area Codes

The `TOP_AREA` and `AREA` values in `.env` come from Yad2's own filter system:
1. Go to `https://www.yad2.co.il/realestate/rent` and apply your area filters in the UI.
2. Open DevTools → Network → filter for `gw.yad2.co.il`.
3. Copy `topArea` and `area` from the query string.

Upper Galilee (גליל עליון) is typically `topArea=7&area=17`.
