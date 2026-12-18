"""New York Stock Exchange hours, including holidays and early closes."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pandas_market_calendars as mcal

NEW_YORK = ZoneInfo("America/New_York")


def status(now: datetime) -> str:
    """Whether the market is open at `now`, and when that next changes."""
    sessions = mcal.get_calendar("XNYS").schedule(
        start_date=now.date() - timedelta(days=1), end_date=now.date() + timedelta(days=14)
    )
    upcoming = sessions[sessions["market_close"] > now].iloc[0]
    is_open = upcoming["market_open"] <= now
    change = upcoming["market_close" if is_open else "market_open"].astimezone(NEW_YORK)
    state = "🟢 Open, closes" if is_open else "🔴 Closed, opens"
    return f"{state} {change:%a %d %b %H:%M %Z}"
