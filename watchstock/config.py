"""Load the list of stocks to watch."""

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

# Symbols are used as file names, so only allow ticker characters.
SYMBOL_PATTERN = re.compile(r"\^?[A-Z0-9][A-Z0-9.=-]*")


@dataclass(frozen=True)
class Stock:
    symbol: str
    name: str
    # Smallest move since the last check, in percent, that sends a notification.
    threshold: float = 0.0


def parse_threshold(value: object) -> float:
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not math.isfinite(value) or value < 0:
        raise ValueError(f"'threshold' must be a number, 0 or more: {value!r}")
    return float(value)


def load_stocks(path: Path) -> list[Stock]:
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path.name} must be a non-empty list")

    stocks: list[Stock] = []
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("symbol"), str):
            raise ValueError(f"Each entry needs a text 'symbol': {entry!r}")
        symbol = entry["symbol"].strip().upper()
        if not SYMBOL_PATTERN.fullmatch(symbol):
            raise ValueError(f"Invalid symbol: {entry['symbol']!r}")
        if any(stock.symbol == symbol for stock in stocks):
            raise ValueError(f"Duplicate symbol: {symbol}")
        name = str(entry.get("name") or symbol)
        stocks.append(Stock(symbol, name, parse_threshold(entry.get("threshold", 0))))
    return stocks
