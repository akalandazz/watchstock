"""Calculate price changes and build the message and chart."""

import io
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

from .config import Stock  # noqa: E402
from .prices import Quote  # noqa: E402

CHART_DAYS = 30


@dataclass(frozen=True)
class Changes:
    since_last: float | None
    today: float | None
    week: float | None


def percent(now: float, before: float | None) -> float | None:
    return (now - before) / before * 100 if before else None


def close_on_or_before(closes: list[tuple[date, float]], day: date) -> float | None:
    return next((close for when, close in reversed(closes) if when <= day), None)


def calculate(quote: Quote, last_price: float | None) -> Changes:
    day = quote.time.date()
    return Changes(
        since_last=percent(quote.price, last_price),
        today=percent(quote.price, close_on_or_before(quote.closes, day - timedelta(days=1))),
        week=percent(quote.price, close_on_or_before(quote.closes, day - timedelta(days=7))),
    )


def market_status(quote: Quote, now: datetime) -> str:
    if quote.session is None:
        return "n/a"
    start, end = quote.session
    return "🟢 Open" if start <= now < end else "🔴 Closed"


def format_block(stock: Stock, quote: Quote, changes: Changes, now: datetime) -> str:
    today = changes.today or 0
    arrow = "📈" if today > 0 else "📉" if today < 0 else "➖"
    rows = [
        ("Since last check:", changes.since_last),
        ("Today:", changes.today),
        ("7 days:", changes.week),
    ]
    lines = [f"{arrow} {stock.symbol} · {stock.name}   ${quote.price:,.2f}"]
    lines.append(f"{'Market:':<18}{market_status(quote, now)}")
    lines += [
        f"{label:<18}{'n/a' if value is None else f'{value:+.2f}%'}" for label, value in rows
    ]
    lines.append(f"As of {quote.time:%d %b %H:%M %Z}")
    return "\n".join(lines)


def draw_chart(items: list[tuple[Stock, Quote]]) -> bytes:
    """One PNG with a panel per stock, since price scales differ."""
    figure, axes = plt.subplots(len(items), 1, figsize=(8, 3 * len(items)), squeeze=False)
    for axis, (stock, quote) in zip(axes[:, 0], items):
        today = quote.time.date()
        start = today - timedelta(days=CHART_DAYS)
        points = [(day, close) for day, close in quote.closes if start <= day < today]
        points.append((today, quote.price))
        days, values = zip(*points)
        color = "green" if values[-1] >= values[0] else "red"
        axis.plot(days, values, color=color, marker=".")
        axis.set_title(f"{stock.symbol}: last {CHART_DAYS} days")
        axis.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
        axis.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        axis.grid(alpha=0.3)
    figure.tight_layout()
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=100)
    plt.close(figure)
    return buffer.getvalue()
