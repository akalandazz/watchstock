# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
pip install -r requirements-dev.txt
python -m pytest
python -m pytest tests/test_watchstock.py::test_calculate_changes   # single test
python -m watchstock --dry-run --force   # live prices; sends and saves nothing
```

Without `--dry-run`, the job needs `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` and sends real messages. There is no build or lint step.

## Architecture

A batch job run by `.github/workflows/stocks.yml`; `watchstock/__main__.py` orchestrates it: `stocks.json` → `prices` → `history` → `report` → `telegram`.

- Stocks are data: adding one is a `stocks.json` entry, not a code change.
- A stock is notified only if its move since the last check reaches its `threshold`; `--force` overrides this. Readings for notified stocks are saved after the message is sent, so a failed send is retried.
- `prices.py` is the only module that knows about Yahoo Finance. Replace it there to change provider, keeping the `Quote` shape.
- State lives in `data/<SYMBOL>.csv`, committed by the workflow. It provides "since last check" and detects market holidays (no newer trade, so nothing is sent). Daily and weekly changes and the chart come from the provider's daily closes, not these files.
- The cron is in UTC and deliberately wider than market hours. `is_market_window` applies New York time, so change both together. Manual runs pass `--force`.
- One symbol failing must not stop the others; the run still exits 1.
- `requests` errors contain the bot token in the URL, so `telegram.py` replaces them before they can be logged.
