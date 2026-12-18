"""Load the list of stocks to watch."""

import json
import re
from dataclasses import dataclass
from pathlib import Path

# Symbols are used as file names, so only allow ticker characters.
SYMBOL_PATTERN = re.compile(r"\^?[A-Z0-9][A-Z0-9.=-]*")


@dataclass(frozen=True)
class Stock:
    symbol: str
    name: str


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
        stocks.append(Stock(symbol, str(entry.get("name") or symbol)))
    return stocks
