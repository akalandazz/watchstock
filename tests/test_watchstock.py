import json
from datetime import date, datetime, timezone

import pytest

from watchstock import __main__ as app
from watchstock import history, report, telegram
from watchstock.config import Stock, load_stocks
from watchstock.prices import Quote

QUOTE = Quote(
    price=110.0,
    time=datetime(2026, 12, 18, 20, 0, tzinfo=timezone.utc),
    closes=[(date(2026, 12, 11), 88.0), (date(2026, 12, 17), 100.0), (date(2026, 12, 18), 110.0)],
)


def write_config(tmp_path, entries):
    path = tmp_path / "stocks.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    return path


def test_load_stocks_normalises_symbol_and_defaults_name(tmp_path):
    path = write_config(tmp_path, [{"symbol": " ant "}])
    assert load_stocks(path) == [Stock("ANT", "ANT")]


@pytest.mark.parametrize(
    "entries",
    [[], {}, [{}], [{"symbol": "../x"}], [{"symbol": "ANT"}, {"symbol": "ant"}]],
)
def test_load_stocks_rejects_bad_config(tmp_path, entries):
    with pytest.raises(ValueError):
        load_stocks(write_config(tmp_path, entries))


def test_calculate_changes():
    changes = report.calculate(QUOTE, last_price=100.0)
    assert changes.since_last == pytest.approx(10.0)
    assert changes.today == pytest.approx(10.0)
    assert changes.week == pytest.approx(25.0)


def test_missing_history_shows_as_not_available():
    quote = Quote(QUOTE.price, QUOTE.time, closes=[])
    text = report.format_block(Stock("ANT", "Anthropic"), quote, report.calculate(quote, None), QUOTE.time)
    assert text.count("n/a") == 4
    assert "$110.00" in text


@pytest.mark.parametrize(
    ("utc", "expected"),
    [
        ((2026, 12, 18, 14, 29), "🔴 Closed"),
        ((2026, 12, 18, 14, 30), "🟢 Open"),  # the opening bell
        ((2026, 12, 18, 20, 59), "🟢 Open"),
        ((2026, 12, 18, 21, 0), "🔴 Closed"),  # the closing bell
        ((2026, 12, 19, 15, 0), "🔴 Closed"),  # Saturday, Friday's session
    ],
)
def test_market_status(utc, expected):
    session = (
        datetime(2026, 12, 18, 14, 30, tzinfo=timezone.utc),
        datetime(2026, 12, 18, 21, 0, tzinfo=timezone.utc),
    )
    quote = Quote(QUOTE.price, QUOTE.time, QUOTE.closes, session)
    now = datetime(*utc, tzinfo=timezone.utc)
    text = report.format_block(Stock("ANT", "Anthropic"), quote, report.calculate(quote, None), now)
    assert f"{'Market:':<18}{expected}" in text


def test_market_status_without_session():
    assert report.market_status(QUOTE, QUOTE.time) == "n/a"


def test_history_round_trip(tmp_path):
    assert history.last_reading(tmp_path, "ANT") is None
    history.append_reading(tmp_path, "ANT", QUOTE.time, 100)
    history.append_reading(tmp_path, "ANT", QUOTE.time, 110)
    assert history.last_reading(tmp_path, "ANT") == (QUOTE.time, 110.0)


@pytest.mark.parametrize(
    ("utc", "expected"),
    [
        ((2026, 12, 18, 14, 7), False),  # winter, 09:07 in New York
        ((2026, 12, 18, 15, 7), True),
        ((2026, 12, 18, 21, 7), True),  # winter, just after the close
        ((2026, 7, 17, 21, 7), False),  # summer, 17:07
        ((2026, 12, 19, 15, 7), False),  # Saturday
    ],
)
def test_market_window(utc, expected):
    assert app.is_market_window(datetime(*utc, tzinfo=timezone.utc)) is expected


def test_split_message_respects_limit():
    messages = telegram.split_message(["a" * 3000, "b" * 3000, "c"])
    assert [len(message) for message in messages] == [3000, 3003]


def test_one_failing_symbol_does_not_stop_the_others(tmp_path, monkeypatch):
    write_config(tmp_path, [{"symbol": "BAD"}, {"symbol": "ANT"}])
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "chat")

    def fetch(symbol):
        if symbol == "BAD":
            raise LookupError("no data")
        return QUOTE

    sent, photos = [], []
    monkeypatch.setattr(app.prices, "fetch_quote", fetch)
    monkeypatch.setattr(app.telegram, "send_message", lambda *args: sent.append(args[2]))
    monkeypatch.setattr(app.telegram, "send_photo", lambda *args: photos.append(args[2]))

    assert app.main(["--force"]) == 1
    assert "ANT" in sent[0] and "Could not get prices for: BAD" in sent[0]
    assert photos[0].startswith(b"\x89PNG")
    assert history.last_reading(tmp_path / "data", "ANT") == (QUOTE.time, 110.0)
