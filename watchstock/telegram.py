"""Minimal Telegram Bot API client."""

import requests

MESSAGE_LIMIT = 4096


class TelegramError(RuntimeError):
    pass


def split_message(blocks: list[str]) -> list[str]:
    """Join blocks into as few messages as Telegram's length limit allows."""
    messages: list[str] = []
    for block in blocks:
        if messages and len(messages[-1]) + len(block) + 2 <= MESSAGE_LIMIT:
            messages[-1] += "\n\n" + block
        else:
            messages.append(block[:MESSAGE_LIMIT])
    return messages


def send_message(token: str, chat_id: str, text: str) -> None:
    _call(token, "sendMessage", {"chat_id": chat_id, "text": text})


def send_photo(token: str, chat_id: str, png: bytes) -> None:
    _call(token, "sendPhoto", {"chat_id": chat_id}, {"photo": ("chart.png", png, "image/png")})


def _call(token: str, method: str, data: dict, files: dict | None = None) -> None:
    # The URL contains the token, so never let requests' own errors reach the log.
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/{method}", data=data, files=files, timeout=30
        )
    except requests.RequestException as error:
        raise TelegramError(f"{method} failed: {type(error).__name__}") from None
    if not response.ok:
        raise TelegramError(f"{method} failed: HTTP {response.status_code} {response.text[:200]}")
