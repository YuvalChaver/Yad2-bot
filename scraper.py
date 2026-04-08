import logging
from dataclasses import dataclass
from typing import Optional

from curl_cffi.requests import AsyncSession

logger = logging.getLogger(__name__)

API_URL = "https://gw.yad2.co.il/realestate-feed/rent/feed"

HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://www.yad2.co.il",
    "Referer": "https://www.yad2.co.il/realestate/rent/north-and-valleys",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
}


@dataclass
class Listing:
    id: str
    price: Optional[int]
    rooms: Optional[float]
    city: str
    area: str
    street: str
    floor: Optional[int]
    sqm: Optional[int]
    token: str

    @property
    def url(self) -> str:
        return f"https://www.yad2.co.il/item/{self.token}"

    def format_message(self) -> str:
        price_str = f"{self.price:,} ₪" if self.price else "לא צוין"
        rooms_str = str(self.rooms) if self.rooms else "לא צוין"
        sqm_str = f"{self.sqm} מ\"ר" if self.sqm else ""
        floor_str = f"קומה {self.floor}" if self.floor is not None else ""
        details = ", ".join(filter(None, [sqm_str, floor_str]))
        location_parts = filter(None, [self.city])
        location = ", ".join(location_parts) or "לא צוין"

        return (
            f"🏠 *דירה חדשה ביד2*\n\n"
            f"💰 מחיר: {price_str} לחודש\n"
            f"🛏 חדרים: {rooms_str}\n"
            f"📍 מיקום: {location}\n"
            + (f"📐 {details}\n" if details else "")
            + f"\n🔗 [לצפייה במודעה]({self.url})"
        )


def _parse_item(item: dict) -> Optional["Listing"]:
    order_id = item.get("orderId")
    token = item.get("token", "")
    if not order_id or not token:
        return None

    addr = item.get("address", {})
    details = item.get("additionalDetails", {})
    house = addr.get("house", {})

    return Listing(
        id=str(order_id),
        price=item.get("price"),
        rooms=details.get("roomsCount"),
        city=addr.get("city", {}).get("text", ""),
        area=addr.get("area", {}).get("text", ""),
        street=addr.get("street", {}).get("text", ""),
        floor=house.get("floor"),
        sqm=details.get("squareMeter"),
        token=token,
    )


async def _fetch_page(session: AsyncSession, params: dict) -> tuple[list[dict], int]:
    """Fetch a single page. Returns (items, total_pages)."""
    try:
        response = await session.get(API_URL, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except Exception as e:
        logger.error("Yad2 API request failed: %s", e)
        return [], 0

    try:
        data = response.json().get("data", {})
    except Exception as e:
        logger.error("Failed to parse Yad2 response: %s", e)
        return [], 0

    items = data.get("private", []) + data.get("agency", [])
    total_pages = data.get("pagination", {}).get("totalPages", 1)
    logger.info("Page returned %d items, totalPages=%d", len(items), total_pages)
    for it in items[:3]:
        addr = it.get("address", {})
        det = it.get("additionalDetails", {})
        logger.info("  sample → city=%r rooms=%r price=%r",
                    addr.get("city", {}).get("text"),
                    det.get("roomsCount"),
                    it.get("price"))
    return items, total_pages


async def fetch_listings(
    area: int,
    min_price: int,
    max_price: int,
) -> list[Listing]:
    """Fetch all pages from the Yad2 feed API and return filtered listings."""
    base_params = {
        "region": 7,
        "area": area,
        "minPrice": min_price,
        "maxPrice": max_price,
        "settlements": 1,
    }

    all_listings: list[Listing] = []

    def _matches(listing: Listing) -> bool:
        if listing.price is not None:
            if listing.price < min_price or listing.price > max_price:
                return False
        if listing.rooms is not None and listing.rooms <= 2:
            return False
        return True

    async with AsyncSession(impersonate="chrome120") as session:
        # Fetch page 1 first to learn total_pages
        items, total_pages = await _fetch_page(session, {**base_params, "page": 1})
        logger.info("Total pages to scan: %d", total_pages)

        for item in items:
            listing = _parse_item(item)
            if listing and _matches(listing):
                all_listings.append(listing)

        # Fetch remaining pages
        for page in range(2, total_pages + 1):
            items, _ = await _fetch_page(session, {**base_params, "page": page})
            if not items:
                break
            for item in items:
                listing = _parse_item(item)
                if listing and _matches(listing):
                    all_listings.append(listing)
            # Small delay to be polite to the server
            await __import__("asyncio").sleep(0.3)

    logger.info(
        "Fetched %d matching listings across %d pages (area=%s)",
        len(all_listings), total_pages, area,
    )
    return all_listings
