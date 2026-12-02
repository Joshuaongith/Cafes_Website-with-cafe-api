"""
Filtering, sorting, and formatting helpers for the Cafe Website.
"""

from decimal import Decimal

AMENITY_KEYS = ("has_wifi", "has_sockets", "has_toilet", "can_take_calls")

def parse_numeric_price(price_str: str | None) -> float | None:
    """Converts a stored price string like '£2.40' to a float for sorting."""
    if not price_str:
        return None

    cleaned = str(price_str).strip().removeprefix("£").strip()
    if not cleaned:
        return None

    try:
        value = float(cleaned)
    except ValueError:
        return None

    return value if value > 0 else None


def format_price_for_api(price_value: Decimal | float | None) -> str | None:
    """
    Formats a validated form price for the API.
    Returns None (skipping the '£' prefix) when blank or <= 0.
    """
    if price_value is None or price_value <= 0:
        return None
    return f"£{price_value:.2f}"


def filter_cafes(cafes: list[dict], filters: dict) -> list[dict]:
    """Filters cafes against every ticked amenity checkbox."""
    active_amenities = [key for key in AMENITY_KEYS if filters.get(key)]
    if not active_amenities:
        return list(cafes)

    return [
        cafe for cafe in cafes
        if all(bool(cafe.get(key)) for key in active_amenities)
    ]


def split_and_sort_cafes(
    cafes: list[dict],
    sort_order: str = "",
) -> tuple[list[dict], list[dict]]:
    """
    Splits cafes into priced and unpriced lists, sorting only the priced list
    when 'price_asc' or 'price_desc' is selected.
    """
    priced: list[tuple[float, dict]] = []
    unpriced: list[dict] = []

    for cafe in cafes:
        numeric_price = parse_numeric_price(cafe.get("coffee_price"))
        if numeric_price is None:
            unpriced.append(cafe)
        else:
            priced.append((numeric_price, cafe))

    if sort_order == "price_asc":
        priced.sort(key=lambda item: item[0])
    elif sort_order == "price_desc":
        priced.sort(key=lambda item: item[0], reverse=True)

    return [cafe for _, cafe in priced], unpriced