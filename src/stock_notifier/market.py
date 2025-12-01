"""Market hours detection."""

from datetime import datetime, time
from enum import Enum

import pytz


class MarketStatus(Enum):
    """US market status."""
    PREMARKET = "PREMARKET"
    REGULAR = "REGULAR"
    AFTERHOURS = "AFTERHOURS"
    CLOSED = "CLOSED"
    WEEKEND = "WEEKEND"


def get_market_status() -> tuple[bool, str, MarketStatus]:
    """Check US market status.

    Returns:
        Tuple of (is_trading, time_info, status)
    """
    korea_tz = pytz.timezone("Asia/Seoul")
    us_eastern_tz = pytz.timezone("US/Eastern")

    korea_now = datetime.now(korea_tz)
    us_now = korea_now.astimezone(us_eastern_tz)

    korea_time_str = korea_now.strftime("%Y-%m-%d %H:%M:%S KST")
    us_time_str = us_now.strftime("%Y-%m-%d %H:%M:%S EST")

    # Weekend check
    if us_now.weekday() in [5, 6]:
        time_info = f"Korea: {korea_time_str}, US: {us_time_str}, Market: WEEKEND"
        return False, time_info, MarketStatus.WEEKEND

    # Trading hours
    premarket_start = time(4, 0)
    market_open = time(9, 30)
    market_close = time(16, 0)
    afterhours_end = time(20, 0)

    current_time = us_now.time()

    if premarket_start <= current_time < market_open:
        status = MarketStatus.PREMARKET
        is_trading = True
    elif market_open <= current_time <= market_close:
        status = MarketStatus.REGULAR
        is_trading = True
    elif market_close < current_time <= afterhours_end:
        status = MarketStatus.AFTERHOURS
        is_trading = True
    else:
        status = MarketStatus.CLOSED
        is_trading = False

    time_info = f"Korea: {korea_time_str}, US: {us_time_str}, Market: {status.value}"
    return is_trading, time_info, status


def get_status_emoji(status: MarketStatus) -> str:
    """Get emoji for market status."""
    emojis = {
        MarketStatus.PREMARKET: "🟡",
        MarketStatus.REGULAR: "✅",
        MarketStatus.AFTERHOURS: "🟠",
        MarketStatus.CLOSED: "💤",
        MarketStatus.WEEKEND: "🏖️",
    }
    return emojis.get(status, "❓")
