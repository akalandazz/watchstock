"""Readings saved by earlier runs, one CSV file per symbol."""

import csv
from datetime import datetime
from pathlib import Path


def last_reading(data_dir: Path, symbol: str) -> tuple[datetime, float] | None:
    path = data_dir / f"{symbol}.csv"
    if not path.exists():
        return None
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if not rows:
        return None
    return datetime.fromisoformat(rows[-1]["time"]), float(rows[-1]["price"])


def append_reading(data_dir: Path, symbol: str, when: datetime, price: float) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / f"{symbol}.csv"
    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        if is_new:
            writer.writerow(["time", "price"])
        writer.writerow([when.isoformat(), f"{price:.4f}"])
