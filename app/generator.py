from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from app.config import (
    ALLOWED_AGE_GROUPS,
    ALLOWED_COUNTRIES,
    ALLOWED_DEVICE_TYPES,
    ALLOWED_ERROR_CODES,
    ALLOWED_EVENT_TYPES,
    ALLOWED_GENDERS,
    ALLOWED_GENRES,
    ALLOWED_SUBSCRIPTION_TYPES,
    DATE_START,
    PLAYBACK_TERMINAL_EVENTS,
    Settings,
)
from app.utils import add_seconds, choose_network_type, clamp, format_id, sample_session_start, validate_event


@dataclass
class GeneratedData:
    users: list[dict[str, Any]]
    tracks: list[dict[str, Any]]
    playlists: list[dict[str, Any]]
    events: list[dict[str, Any]]


class EventGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.rng = random.Random(settings.random_seed)
        self.event_counter = 0
        self.play_counter = 0
        self.playlist_counter = 0
        self.run_error_base = self.rng.uniform(0.03, 0.12)
        self.run_skip_base = self.rng.uniform(0.18, 0.40)
        self.run_completion_base = 1 - self.run_error_base - self.run_skip_base
        self.playlists: list[dict[str, Any]] = []

    def generate(self) -> GeneratedData:
        users = self._generate_users()
        tracks = self._generate_tracks()
        events: list[dict[str, Any]] = []
        for session_number in range(1, self.settings.num_sessions + 1):
            events.extend(self._generate_session(session_number))

        self._ensure_minimum_event_type_coverage(events)
        events.sort(key=lambda row: (row["event_time"], row["event_id"]))
        for event in events:
            validate_event(event)
        return GeneratedData(users=users, tracks=tracks, playlists=self.playlists, events=events)

    def _generate_users(self) -> list[dict[str, Any]]:
        users = []
        max_signup_offset_days = 730
        for user_number in range(1, self.settings.num_users + 1):
            user_id = format_id("user", user_number, 4)
            signup_date = DATE_START - timedelta(
                days=self.rng.randint(1, max_signup_offset_days),
                seconds=self.rng.randint(0, 86_399),
            )
            users.append(
                {
                    "user_id": user_id,
                    "email": f"{user_id}@example.com",
                    "age_group": self.rng.choice(ALLOWED_AGE_GROUPS),
                    "gender": self.rng.choice(ALLOWED_GENDERS),
                    "country": self.rng.choice(ALLOWED_COUNTRIES),
                    "subscription_type": self.rng.choice(ALLOWED_SUBSCRIPTION_TYPES),
                    "signup_date": signup_date,
                }
            )
        return users

    def _generate_tracks(self) -> list[dict[str, Any]]:
        tracks = []
        for track_number in range(1, self.settings.num_tracks + 1):
            track_id = format_id("track", track_number, 4)
            artist_number = self.rng.randint(1, 50)
            tracks.append(
                {
                    "track_id": track_id,
                    "track_title": f"Track {track_number:04d}",
                    "artist_id": format_id("artist", artist_number, 4),
                    "artist_name": f"Artist {artist_number:04d}",
                    "genre": self.rng.choice(ALLOWED_GENRES),
                    "duration_sec": self.rng.randint(90, 420),
                }
            )
        return tracks

    def _generate_session(self, session_number: int) -> list[dict[str, Any]]:
        session_id = format_id("session", session_number, 6)
        user_id = format_id("user", self.rng.randint(1, self.settings.num_users), 4)
        device_type = self.rng.choice(ALLOWED_DEVICE_TYPES)
        network_type = choose_network_type(device_type, self.rng)
        current_time = sample_session_start(self.rng)
        session_events: list[dict[str, Any]] = []
        played_tracks: list[str] = []
        playlist_ids: list[str] = []
        playlist_context_started = False
        session_completion_prob, session_skip_prob, session_error_prob = self._sample_terminal_probabilities()
        like_prob, save_prob, add_to_playlist_prob = self._sample_engagement_probabilities()
        playlist_intent = self.rng.random() < self.rng.uniform(0.05, 0.25)
        create_playlist_prob = self.rng.uniform(0.05, 0.30) if playlist_intent else 0.0
        playlist_start_prob = self.rng.uniform(0.10, 0.45) if playlist_intent else 0.0

        session_events.append(
            self._event(
                current_time,
                "app_opened",
                user_id,
                session_id,
                device_type,
                network_type,
            )
        )

        if playlist_intent and self.rng.random() < create_playlist_prob:
            current_time = add_seconds(current_time, self.rng, 5, 45)
            playlist_id = self._create_playlist(user_id, current_time)
            playlist_ids.append(playlist_id)
            session_events.append(
                self._event(
                    current_time,
                    "playlist_created",
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    playlist_id=playlist_id,
                )
            )

        flow_count = self.rng.randint(1, 5)
        for flow_index in range(flow_count):
            if playlist_ids and not playlist_context_started and self.rng.random() < playlist_start_prob:
                current_time = add_seconds(current_time, self.rng, 5, 45)
                session_events.append(
                    self._event(
                        current_time,
                        "playlist_play_started",
                        user_id,
                        session_id,
                        device_type,
                        network_type,
                        playlist_id=self.rng.choice(playlist_ids),
                    )
                )
                playlist_context_started = True

            source_type = self._choose_source_type(flow_index, playlist_context_started)
            track_id = format_id("track", self.rng.randint(1, self.settings.num_tracks), 4)
            play_id = self._next_play_id()
            current_time = add_seconds(current_time, self.rng, 10, 90)
            session_events.append(
                self._event(
                    current_time,
                    "track_play_started",
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    play_id=play_id,
                    track_id=track_id,
                    source_type=source_type,
                )
            )
            played_tracks.append(track_id)

            terminal_event = self.rng.choices(
                PLAYBACK_TERMINAL_EVENTS,
                weights=[session_completion_prob, session_skip_prob, session_error_prob],
                k=1,
            )[0]
            current_time = add_seconds(current_time, self.rng, 20, 240)
            session_events.append(
                self._event(
                    current_time,
                    terminal_event,
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    play_id=play_id,
                    track_id=track_id,
                    source_type=source_type,
                    error_code=self.rng.choice(ALLOWED_ERROR_CODES)
                    if terminal_event == "playback_error"
                    else None,
                )
            )

            if terminal_event != "playback_error" and self.rng.random() < like_prob:
                current_time = add_seconds(current_time, self.rng, 3, 35)
                session_events.append(
                    self._event(
                        current_time,
                        "track_liked",
                        user_id,
                        session_id,
                        device_type,
                        network_type,
                        track_id=track_id,
                    )
                )

            if terminal_event != "playback_error" and self.rng.random() < save_prob:
                current_time = add_seconds(current_time, self.rng, 3, 35)
                session_events.append(
                    self._event(
                        current_time,
                        "track_saved",
                        user_id,
                        session_id,
                        device_type,
                        network_type,
                        track_id=track_id,
                    )
                )

            if playlist_intent and playlist_ids and self.rng.random() < add_to_playlist_prob:
                current_time = add_seconds(current_time, self.rng, 3, 30)
                session_events.append(
                    self._event(
                        current_time,
                        "track_added_to_playlist",
                        user_id,
                        session_id,
                        device_type,
                        network_type,
                        playlist_id=self.rng.choice(playlist_ids),
                        track_id=self.rng.choice(played_tracks),
                    )
                )

        return session_events

    def _sample_terminal_probabilities(self) -> tuple[float, float, float]:
        error_prob = clamp(self.run_error_base + self.rng.uniform(-0.03, 0.03), 0.01, 0.18)
        skip_prob = clamp(self.run_skip_base + self.rng.uniform(-0.10, 0.10), 0.10, 0.55)
        completion_prob = 1 - error_prob - skip_prob
        if completion_prob < 0.30:
            shortage = 0.30 - completion_prob
            skip_prob = max(0.10, skip_prob - shortage)
            completion_prob = 1 - error_prob - skip_prob
        return completion_prob, skip_prob, error_prob

    def _sample_engagement_probabilities(self) -> tuple[float, float, float]:
        engagement_bias = self.rng.uniform(0.3, 1.7)
        like_prob = clamp(self.rng.uniform(0.03, 0.16) * engagement_bias, 0.01, 0.25)
        save_prob = clamp(self.rng.uniform(0.02, 0.14) * engagement_bias, 0.01, 0.22)
        add_to_playlist_prob = clamp(self.rng.uniform(0.01, 0.10) * engagement_bias, 0.00, 0.18)
        return like_prob, save_prob, add_to_playlist_prob

    def _choose_source_type(self, flow_index: int, playlist_context_started: bool) -> str:
        allowed = ["search", "recommendation"]
        if flow_index > 0:
            allowed.append("autoplay")
        if playlist_context_started:
            allowed.append("playlist")
        return self.rng.choice(allowed)

    def _event(
        self,
        event_time: datetime,
        event_type: str,
        user_id: str,
        session_id: str,
        device_type: str,
        network_type: str,
        play_id: str | None = None,
        track_id: str | None = None,
        playlist_id: str | None = None,
        source_type: str | None = None,
        error_code: str | None = None,
    ) -> dict[str, Any]:
        self.event_counter += 1
        return {
            "event_id": format_id("event", self.event_counter, 6),
            "event_time": event_time,
            "event_type": event_type,
            "user_id": user_id,
            "session_id": session_id,
            "device_type": device_type,
            "network_type": network_type,
            "play_id": play_id,
            "track_id": track_id,
            "playlist_id": playlist_id,
            "source_type": source_type,
            "error_code": error_code,
        }

    def _next_play_id(self) -> str:
        self.play_counter += 1
        return format_id("play", self.play_counter, 6)

    def _create_playlist(self, owner_user_id: str, created_at: datetime) -> str:
        self.playlist_counter += 1
        playlist_id = format_id("playlist", self.playlist_counter, 6)
        self.playlists.append(
            {
                "playlist_id": playlist_id,
                "owner_user_id": owner_user_id,
                "playlist_name": f"Playlist {self.playlist_counter:06d}",
                "primary_genre": self.rng.choice(ALLOWED_GENRES),
                "created_at": created_at,
            }
        )
        return playlist_id

    def _ensure_minimum_event_type_coverage(self, events: list[dict[str, Any]]) -> None:
        counts = Counter(event["event_type"] for event in events)
        missing = [event_type for event_type in ALLOWED_EVENT_TYPES if counts[event_type] == 0]
        if not missing:
            return

        session_number = self.settings.num_sessions + 1
        session_id = format_id("session", session_number, 6)
        user_id = format_id("user", 1, 4)
        device_type = "mobile"
        network_type = "wifi"
        current_time = datetime(2026, 1, 1, 0, 0, 0)
        playlist_id = self._create_playlist(user_id, current_time)
        track_id = format_id("track", 1, 4)
        baseline_play_id = self._next_play_id()

        events.append(self._event(current_time, "app_opened", user_id, session_id, device_type, network_type))
        current_time = add_seconds(current_time, self.rng, 1, 5)
        events.append(
            self._event(
                current_time,
                "track_play_started",
                user_id,
                session_id,
                device_type,
                network_type,
                play_id=baseline_play_id,
                track_id=track_id,
                source_type="search",
            )
        )
        current_time = add_seconds(current_time, self.rng, 1, 5)
        events.append(
            self._event(
                current_time,
                "track_completed",
                user_id,
                session_id,
                device_type,
                network_type,
                play_id=baseline_play_id,
                track_id=track_id,
                source_type="search",
            )
        )

        if any(event_type in missing for event_type in ("playlist_created", "track_added_to_playlist", "playlist_play_started")):
            current_time = add_seconds(current_time, self.rng, 1, 5)
            events.append(
                self._event(current_time, "playlist_created", user_id, session_id, device_type, network_type, playlist_id=playlist_id)
            )
            current_time = add_seconds(current_time, self.rng, 1, 5)
            events.append(
                self._event(
                    current_time,
                    "track_added_to_playlist",
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    playlist_id=playlist_id,
                    track_id=track_id,
                )
            )
            current_time = add_seconds(current_time, self.rng, 1, 5)
            events.append(
                self._event(current_time, "playlist_play_started", user_id, session_id, device_type, network_type, playlist_id=playlist_id)
            )

        for terminal_event in ("track_completed", "track_skipped", "playback_error"):
            if terminal_event not in missing:
                continue
            play_id = self._next_play_id()
            current_time = add_seconds(current_time, self.rng, 1, 5)
            events.append(
                self._event(
                    current_time,
                    "track_play_started",
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    play_id=play_id,
                    track_id=track_id,
                    source_type="search",
                )
            )
            current_time = add_seconds(current_time, self.rng, 1, 5)
            events.append(
                self._event(
                    current_time,
                    terminal_event,
                    user_id,
                    session_id,
                    device_type,
                    network_type,
                    play_id=play_id,
                    track_id=track_id,
                    source_type="search",
                    error_code="UNKNOWN_PLAYBACK_ERROR" if terminal_event == "playback_error" else None,
                )
            )

        for action_event in ("track_liked", "track_saved"):
            if action_event in missing:
                current_time = add_seconds(current_time, self.rng, 1, 5)
                events.append(
                    self._event(
                        current_time,
                        action_event,
                        user_id,
                        session_id,
                        device_type,
                        network_type,
                        track_id=track_id,
                    )
                )
