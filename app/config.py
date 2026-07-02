from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()


ALLOWED_EVENT_TYPES = (
    "app_opened",
    "track_play_started",
    "track_skipped",
    "track_completed",
    "track_liked",
    "track_saved",
    "playlist_created",
    "track_added_to_playlist",
    "playlist_play_started",
    "playback_error",
)

PLAYBACK_TERMINAL_EVENTS = (
    "track_completed",
    "track_skipped",
    "playback_error",
)

LIBRARY_PLAYLIST_EVENTS = (
    "track_liked",
    "track_saved",
    "playlist_created",
    "track_added_to_playlist",
    "playlist_play_started",
)

ALLOWED_SOURCE_TYPES = ("search", "recommendation", "playlist", "autoplay")
ALLOWED_DEVICE_TYPES = ("mobile", "desktop", "tablet")
ALLOWED_NETWORK_TYPES = ("wifi", "cellular", "ethernet")
ALLOWED_ERROR_CODES = (
    "NETWORK_UNSTABLE",
    "BUFFERING_TIMEOUT",
    "STREAM_UNAVAILABLE",
    "DRM_LICENSE_ERROR",
    "UNKNOWN_PLAYBACK_ERROR",
)
ALLOWED_AGE_GROUPS = ("18-24", "25-34", "35-44", "45+")
ALLOWED_GENDERS = ("male", "female", "non_binary", "prefer_not_to_say")
ALLOWED_COUNTRIES = ("KR", "US", "JP", "FR")
ALLOWED_SUBSCRIPTION_TYPES = ("free", "premium")
ALLOWED_GENRES = ("pop", "hiphop", "rock", "jazz", "classical", "electronic", "indie")

DATE_START = datetime(2026, 1, 1, 0, 0, 0)
DATE_END = datetime(2026, 1, 7, 23, 59, 59)

RESULTS_DIR = "outputs/results"
FIGURES_DIR = "outputs/figures"


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    num_users: int
    num_tracks: int
    num_sessions: int
    random_seed: int | None


def _optional_int(name: str) -> int | None:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return None
    return int(value)


def get_settings() -> Settings:
    return Settings(
        db_host=os.getenv("DB_HOST", "db"),
        db_port=int(os.getenv("DB_PORT", "3306")),
        db_name=os.getenv("DB_NAME", "music_events"),
        db_user=os.getenv("DB_USER", "app"),
        db_password=os.getenv("DB_PASSWORD", "app_password"),
        num_users=int(os.getenv("NUM_USERS", "100")),
        num_tracks=int(os.getenv("NUM_TRACKS", "200")),
        num_sessions=int(os.getenv("NUM_SESSIONS", "2000")),
        random_seed=_optional_int("RANDOM_SEED"),
    )
