from __future__ import annotations

from collections import Counter
from pathlib import Path

from app.config import ALLOWED_EVENT_TYPES, FIGURES_DIR, RESULTS_DIR, get_settings
from app.db import (
    count_rows,
    ensure_tables,
    insert_events,
    insert_playlists,
    insert_tracks,
    insert_users,
    reset_tables,
    wait_for_db,
)
from app.generator import EventGenerator
from app.queries import run_queries
from app.visualize import create_figures


def clean_output_files() -> None:
    for output_dir, pattern in ((Path(RESULTS_DIR), "*.csv"), (Path(FIGURES_DIR), "*.png")):
        output_dir.mkdir(parents=True, exist_ok=True)
        for path in output_dir.glob(pattern):
            path.unlink()


def main() -> None:
    settings = get_settings()
    Path(RESULTS_DIR).mkdir(parents=True, exist_ok=True)
    Path(FIGURES_DIR).mkdir(parents=True, exist_ok=True)
    clean_output_files()

    print("Starting Music Streaming Event Log Pipeline")
    print(
        "Config: "
        f"NUM_USERS={settings.num_users}, "
        f"NUM_TRACKS={settings.num_tracks}, "
        f"NUM_SESSIONS={settings.num_sessions}, "
        f"RANDOM_SEED={settings.random_seed}"
    )

    connection = wait_for_db(settings)
    try:
        ensure_tables(connection)
        reset_tables(connection)

        generator = EventGenerator(settings)
        generated_data = generator.generate()
        event_type_counts = Counter(event["event_type"] for event in generated_data.events)

        missing_event_types = [
            event_type for event_type in ALLOWED_EVENT_TYPES if event_type_counts[event_type] == 0
        ]
        if missing_event_types:
            raise RuntimeError(f"Missing event types after generation: {missing_event_types}")

        insert_users(connection, generated_data.users)
        insert_tracks(connection, generated_data.tracks)
        insert_playlists(connection, generated_data.playlists)
        insert_events(connection, generated_data.events)
        print(f"Inserted users: {count_rows(connection, 'users')}")
        print(f"Inserted tracks: {count_rows(connection, 'tracks')}")
        print(f"Inserted playlists: {count_rows(connection, 'playlists')}")
        print(f"Inserted events: {count_rows(connection, 'events')}")
        print("Event type coverage:")
        for event_type in ALLOWED_EVENT_TYPES:
            print(f"  - {event_type}: {event_type_counts[event_type]}")

        results = run_queries(connection)
        create_figures(results)
        print("Pipeline completed successfully.")
        print(f"CSV outputs: {RESULTS_DIR}")
        print(f"PNG outputs: {FIGURES_DIR}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
