from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

from app.config import (
    ALLOWED_DEVICE_TYPES,
    ALLOWED_ERROR_CODES,
    ALLOWED_EVENT_TYPES,
    ALLOWED_NETWORK_TYPES,
    ALLOWED_SOURCE_TYPES,
    DATE_END,
    DATE_START,
)


def format_id(prefix: str, number: int, width: int) -> str:
    return f"{prefix}_{number:0{width}d}"


def sample_session_start(rng: random.Random) -> datetime:
    # Keep enough room for ordered in-session events to stay inside DATE_RANGE.
    latest_start = DATE_END - timedelta(hours=2)
    total_seconds = int((latest_start - DATE_START).total_seconds())
    return DATE_START + timedelta(seconds=rng.randrange(total_seconds + 1))


def add_seconds(base_time: datetime, rng: random.Random, min_seconds: int, max_seconds: int) -> datetime:
    event_time = base_time + timedelta(seconds=rng.randint(min_seconds, max_seconds))
    return min(event_time, DATE_END)


def choose_network_type(device_type: str, rng: random.Random) -> str:
    if device_type == "mobile":
        return rng.choice(["wifi", "cellular"])
    if device_type == "desktop":
        return rng.choice(["wifi", "ethernet"])
    return rng.choice(["wifi", "cellular"])


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def validate_event(event: dict[str, Any]) -> None:
    event_type = event.get("event_type")
    device_type = event.get("device_type")
    network_type = event.get("network_type")
    source_type = event.get("source_type")
    error_code = event.get("error_code")

    if event_type not in ALLOWED_EVENT_TYPES:
        raise ValueError(f"invalid event_type: {event_type}")
    if device_type not in ALLOWED_DEVICE_TYPES:
        raise ValueError(f"invalid device_type: {device_type}")
    if network_type not in ALLOWED_NETWORK_TYPES:
        raise ValueError(f"invalid network_type: {network_type}")
    if source_type is not None and source_type not in ALLOWED_SOURCE_TYPES:
        raise ValueError(f"invalid source_type: {source_type}")
    if error_code is not None and error_code not in ALLOWED_ERROR_CODES:
        raise ValueError(f"invalid error_code: {error_code}")

    if not (DATE_START <= event["event_time"] <= DATE_END):
        raise ValueError(f"event_time out of range: {event['event_time']}")
