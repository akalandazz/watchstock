# watchstock

A GitHub Actions job that fetches stock prices and sends them to a Telegram chat, with a 30-day chart. It runs hourly while the US market is open, and notifies you only when a price has moved enough since the last check. Each message says whether the New York Stock Exchange was open or closed when the job ran, and when it next closes or opens.

## Add a stock

Add a line to `stocks.json`, using the Yahoo Finance symbol:

```json
[
  { "symbol": "ANT", "name": "Anthropic", "threshold": 2 },
  { "symbol": "MSFT", "name": "Microsoft" }
]
```

The schedule and the `$` sign in messages assume US-listed stocks.

## Notification threshold

`threshold` is the smallest move since the last check, up or down, in percent, that sends a message. Set it for each stock in `stocks.json`. Without it, or with `0`, every new price is sent.

The last check is the previous run, so a slow slide made of moves smaller than the threshold sends nothing. A manual workflow run, or `--force`, ignores the threshold.

## Setup

1. In Telegram, message `@BotFather`, send `/newbot` and copy the token.
2. Send your new bot any message. For a group chat, add the bot to the group and send `/start` there.
3. Open `https://api.telegram.org/bot<TOKEN>/getUpdates` in a browser and copy `chat.id` from the result. Group IDs are negative.
4. Push this project to a GitHub repository.
5. In the repository, open **Settings → Secrets and variables → Actions** and add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
6. Open **Actions → Stock prices → Run workflow** to send a first message.

If the history step cannot push, set **Settings → Actions → General → Workflow permissions** to read and write.

## Price history

Each run appends to `data/<SYMBOL>.csv` and commits it, so run `git pull` before pushing your own changes.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use .venv/bin/activate elsewhere
pip install -r requirements-dev.txt
python -m watchstock --dry-run --force   # print the message; send and save nothing
python -m pytest
```

## Limits

- GitHub can delay or skip scheduled runs.
- Prices come from Yahoo Finance through the unofficial `yfinance` library, which can be rate-limited or stop working.
