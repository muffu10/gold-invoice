
import time
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.utils import timezone

_cache = {"t": 0, "data": None}
Q = Decimal("0.001")


def get_rates(force=False):
    """
    Fetch gold prices from Dar Al Sabaek.

    Returns:
    {
        'rates': {
            '24': '36.881',
            '22': '33.807',
            '21': '32.271',
            '18': '27.661',
            '999.9': '36.877'
        },
        'fetched_at': '15:17:00'
    }
    """

    fresh = (
        time.time() - _cache["t"]
        < settings.GOLD_RATE_CACHE_SECONDS
    )

    if _cache["data"] and fresh and not force:
        return _cache["data"]

    try:
        response = requests.get(
            settings.GOLD_API_URL,
            timeout=10
        )

        response.raise_for_status()

        payload = response.json()

        if not payload.get("isSuccess"):
            raise RuntimeError(
                f"Gold API error: {payload.get('message')}"
            )

        metals = payload.get("result", [])

        # Find gold (metalType = 1)
        gold = next(
            (
                metal for metal in metals
                if str(metal.get("metalType")) == "1"
            ),
            None
        )

        if gold is None:
            raise RuntimeError("Gold price not found in API response")

        # Extract 24K price
        g24 = Decimal(str(gold["buyPrice24"]))

        if not g24.is_finite() or g24 <= 0:
            raise RuntimeError("Invalid 24K gold price received")

        # Calculate other karat prices
        rates = {
            "24": g24,
            "22": g24 * Decimal("22") / Decimal("24"),
            "21": g24 * Decimal("21") / Decimal("24"),
            "20": g24 * Decimal("20") / Decimal("24"),
            "18": g24 * Decimal("18") / Decimal("24"),
            "14": g24 * Decimal("14") / Decimal("24"),
            "999.9": g24 * Decimal("0.9999"),
        }

        data = {
            "rates": {
                karat: str(price.quantize(Q))
                for karat, price in rates.items()
            },
            "fetched_at": timezone.localtime().strftime("%H:%M:%S"),
        }

        # Update cache only after successful response
        _cache.update(
            t=time.time(),
            data=data
        )

        return data

    except (requests.RequestException, ValueError, KeyError,
            InvalidOperation) as e:
        raise RuntimeError(
            f"Unable to fetch gold rates: {e}"
        ) from e
