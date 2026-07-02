from __future__ import annotations

from pathlib import Path

import pandas as pd
from pymysql.connections import Connection

from app.config import RESULTS_DIR
from app.db import fetch_dataframe


QUERIES: dict[str, tuple[str, str]] = {
    "event_type_counts": (
        "event_type_counts.csv",
        """
        SELECT
            event_type,
            COUNT(*) AS event_count
        FROM events
        GROUP BY event_type
        ORDER BY event_count DESC, event_type;
        """,
    ),
    "source_type_playback_rates": (
        "source_type_playback_rates.csv",
        """
        SELECT
            source_type,
            SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END) AS play_count,
            SUM(CASE WHEN event_type = 'track_skipped' THEN 1 ELSE 0 END) AS skip_count,
            SUM(CASE WHEN event_type = 'track_completed' THEN 1 ELSE 0 END) AS completed_count,
            ROUND(
                SUM(CASE WHEN event_type = 'track_skipped' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS skip_rate,
            ROUND(
                SUM(CASE WHEN event_type = 'track_completed' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS completion_rate
        FROM events
        WHERE source_type IS NOT NULL
        GROUP BY source_type
        ORDER BY source_type;
        """,
    ),
    "age_group_source_type_playback_rates": (
        "age_group_source_type_playback_rates.csv",
        """
        SELECT
            u.age_group,
            e.source_type,
            SUM(CASE WHEN e.event_type = 'track_play_started' THEN 1 ELSE 0 END) AS play_count,
            SUM(CASE WHEN e.event_type = 'track_skipped' THEN 1 ELSE 0 END) AS skip_count,
            SUM(CASE WHEN e.event_type = 'track_completed' THEN 1 ELSE 0 END) AS completed_count,
            ROUND(
                SUM(CASE WHEN e.event_type = 'track_skipped' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN e.event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS skip_rate,
            ROUND(
                SUM(CASE WHEN e.event_type = 'track_completed' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN e.event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS completion_rate
        FROM events e
        JOIN users u ON e.user_id = u.user_id
        WHERE e.source_type IS NOT NULL
        GROUP BY u.age_group, e.source_type
        ORDER BY u.age_group, e.source_type;
        """,
    ),
    "library_playlist_event_counts": (
        "library_playlist_event_counts.csv",
        """
        SELECT
            event_type,
            COUNT(*) AS event_count
        FROM events
        WHERE event_type IN (
            'track_liked',
            'track_saved',
            'playlist_created',
            'track_added_to_playlist',
            'playlist_play_started'
        )
        GROUP BY event_type
        ORDER BY event_count DESC, event_type;
        """,
    ),
    "gender_engagement_rates": (
        "gender_engagement_rates.csv",
        """
        SELECT
            u.gender,
            COUNT(DISTINCT u.user_id) AS user_count,
            SUM(CASE WHEN e.event_type = 'track_play_started' THEN 1 ELSE 0 END) AS play_count,
            SUM(CASE WHEN e.event_type = 'track_liked' THEN 1 ELSE 0 END) AS liked_count,
            SUM(CASE WHEN e.event_type = 'track_saved' THEN 1 ELSE 0 END) AS saved_count,
            SUM(CASE WHEN e.event_type = 'playlist_created' THEN 1 ELSE 0 END) AS playlist_created_count,
            SUM(CASE WHEN e.event_type = 'track_added_to_playlist' THEN 1 ELSE 0 END) AS track_added_count,
            SUM(CASE WHEN e.event_type = 'playlist_play_started' THEN 1 ELSE 0 END) AS playlist_started_count,
            SUM(CASE WHEN e.event_type IN (
                'track_liked',
                'track_saved',
                'playlist_created',
                'track_added_to_playlist',
                'playlist_play_started'
            ) THEN 1 ELSE 0 END) AS engagement_event_count,
            ROUND(
                SUM(CASE WHEN e.event_type IN (
                    'track_liked',
                    'track_saved',
                    'playlist_created',
                    'track_added_to_playlist',
                    'playlist_play_started'
                ) THEN 1 ELSE 0 END) / NULLIF(COUNT(DISTINCT u.user_id), 0),
                4
            ) AS engagement_per_user,
            ROUND(
                SUM(CASE WHEN e.event_type IN (
                    'track_liked',
                    'track_saved',
                    'playlist_created',
                    'track_added_to_playlist',
                    'playlist_play_started'
                ) THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN e.event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS engagement_rate
        FROM users u
        LEFT JOIN events e ON u.user_id = e.user_id
        GROUP BY u.gender
        ORDER BY u.gender;
        """,
    ),
    "hourly_usage_error_rate": (
        "hourly_usage_error_rate.csv",
        """
        SELECT
            HOUR(event_time) AS hour_of_day,
            COUNT(*) AS total_event_count,
            SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END) AS play_count,
            SUM(CASE WHEN event_type = 'playback_error' THEN 1 ELSE 0 END) AS error_count,
            ROUND(
                SUM(CASE WHEN event_type = 'playback_error' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS error_rate
        FROM events
        GROUP BY HOUR(event_time)
        ORDER BY hour_of_day;
        """,
    ),
    "network_error_rate": (
        "network_error_rate.csv",
        """
        SELECT
            network_type,
            SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END) AS play_count,
            SUM(CASE WHEN event_type = 'playback_error' THEN 1 ELSE 0 END) AS error_count,
            ROUND(
                SUM(CASE WHEN event_type = 'playback_error' THEN 1 ELSE 0 END)
                / NULLIF(SUM(CASE WHEN event_type = 'track_play_started' THEN 1 ELSE 0 END), 0),
                4
            ) AS error_rate
        FROM events
        GROUP BY network_type
        ORDER BY network_type;
        """,
    ),
}


def run_queries(connection: Connection, output_dir: str = RESULTS_DIR) -> dict[str, pd.DataFrame]:
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    results: dict[str, pd.DataFrame] = {}
    for query_name, (filename, sql) in QUERIES.items():
        dataframe = fetch_dataframe(connection, sql)
        dataframe.to_csv(Path(output_dir) / filename, index=False)
        results[query_name] = dataframe
        print(f"Saved query result: {Path(output_dir) / filename}")
    return results
