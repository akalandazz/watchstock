"""Entry point: python -m watchstock [--force] [--dry-run]"""

import argparse
import os
import sys
from datetime import datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import history, prices, report, telegram
from .config import load_stocks

ROOT = Path(__file__).resolve().parent.parent
NEW_YORK = ZoneInfo("America/New_York")
CHARTS_PER_IMAGE = 6


def is_market_window(now: datetime) -> bool:
    """US trading hours, plus an hour after the close for late scheduled runs."""
    local = now.astimezone(NEW_YORK)
    return local.weekday() < 5 and time(9, 30) <= local.time() < time(17, 0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="watchstock")
    parser.add_argument("--force", action="store_true", help="run outside market hours")
    parser.add_argument("--dry-run", action="store_true", help="print only; send and save nothing")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    if not args.force and not is_market_window(now):
        print("US market is closed; nothing to do. Use --force to run anyway.")
        return 0

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not args.dry_run and not (token and chat_id):
        print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID.", file=sys.stderr)
        return 2

    data_dir = ROOT / "data"
    blocks: list[str] = []
    charted = []
    failed: list[str] = []
    unsaved = []  # readings to save once their notification has been sent

    for stock in load_stocks(ROOT / "stocks.json"):
        try:
            quote = prices.fetch_quote(stock.symbol)
            last = history.last_reading(data_dir, stock.symbol)
            changes = report.calculate(quote, last[1] if last else None)
            # On market holidays there is no new trade, so there is nothing to report.
            is_new = last is None or quote.time > last[0]
            moved = changes.since_last is None or abs(changes.since_last) >= stock.threshold
            notify = args.force or (is_new and moved)
            if notify:
                blocks.append(report.format_block(stock, quote, changes, now))
                charted.append((stock, quote))
            if is_new and not args.dry_run:
                if notify:
                    unsaved.append((stock.symbol, quote))
                else:
                    history.append_reading(data_dir, stock.symbol, quote.time, quote.price)
        except Exception as error:
            print(f"{stock.symbol}: {type(error).__name__}: {error}", file=sys.stderr)
            failed.append(stock.symbol)

    if not (charted or failed):
        print("No price moved enough to notify.")
        return 0

    if failed:
        blocks.append(f"⚠️ Could not get prices for: {', '.join(failed)}")
    messages = telegram.split_message(blocks)

    if args.dry_run:
        sys.stdout.reconfigure(encoding="utf-8")
        print("\n\n".join(messages))
    else:
        for message in messages:
            telegram.send_message(token, chat_id, message)

    # Saved only after sending, so a failed send is retried on the next run.
    for symbol, quote in unsaved:
        history.append_reading(data_dir, symbol, quote.time, quote.price)

    for start in range(0, len(charted), CHARTS_PER_IMAGE):
        png = report.draw_chart(charted[start : start + CHARTS_PER_IMAGE])
        if not args.dry_run:
            telegram.send_photo(token, chat_id, png)

    # A failed symbol marks the run as failed, so GitHub reports it.
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
