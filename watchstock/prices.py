"""Price source. This is the only module that knows about Yahoo Finance."""

import time
from dataclasses import dataclass
from datetime import date, datetime

import yfinance as yf

ATTEMPTS = 3


@dataclass(frozen=True)
class Quote:
    price: float
    time: datetime  # time of the last trade, timezone-aware
    closes: list[tuple[date, float]]  # daily closes, oldest first
    # Regular trading hours of the current or most recent session.
    session: tuple[datetime, datetime] | None = None


def fetch_quote(symbol: str) -> Quote:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return _fetch(symbol)
        except Exception:
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)


def _fetch(symbol: str) -> Quote:
    ticker = yf.Ticker(symbol)
    daily = ticker.history(period="3mo", interval="1d")
    minutes = ticker.history(period="5d", interval="1m")
    if daily.empty or minutes.empty:
        raise LookupError(f"No price data for {symbol}")

    latest = minutes["Close"].dropna()
    period = ticker.history_metadata.get("currentTradingPeriod") or {}
    regular = period.get("regular")
    return Quote(
        price=float(latest.iloc[-1]),
        time=latest.index[-1].to_pydatetime(),
        closes=[(day.date(), float(close)) for day, close in daily["Close"].dropna().items()],
        session=(regular["start"], regular["end"]) if regular else None,
    )
