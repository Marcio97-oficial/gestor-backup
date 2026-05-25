from __future__ import annotations

import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterable


def now_local() -> datetime:
    return datetime.now()


def format_datetime(value: str | datetime | None) -> str:
    if value is None or value == "":
        return "-"
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    try:
        parsed = datetime.fromisoformat(str(value))
        return parsed.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return str(value)


def format_duration(seconds: float | int | None) -> str:
    if seconds is None:
        return "-"
    seconds = max(int(seconds), 0)
    return str(timedelta(seconds=seconds))


def format_number(value: int | None) -> str:
    if value is None:
        return "0"
    return f"{int(value):,}".replace(",", ".")


def format_gb(value: float | int | None) -> str:
    if value is None:
        return "-"
    return f"{float(value):.2f} GB"


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def open_in_explorer(path: str | Path) -> None:
    os.startfile(str(path))


def export_rows_to_csv(path: Path, headers: Iterable[str], rows: Iterable[Iterable[object]]) -> None:
    ensure_parent(path)
    with path.open("w", encoding="utf-8-sig", newline="") as file_handle:
        writer = csv.writer(file_handle, delimiter=";")
        writer.writerow(list(headers))
        for row in rows:
            writer.writerow(list(row))


def coerce_bool(value: object) -> bool:
    return str(value).strip().lower() in {"1", "true", "sim", "yes", "on"}
