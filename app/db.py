from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pandas as pd
import pymysql
from pymysql.connections import Connection

from app.config import Settings


INIT_SQL_PATH = Path(__file__).resolve().parents[1] / "sql" / "init.sql"


INSERT_USERS_SQL = """
INSERT INTO users (
    user_id,
    email,
    age_group,
    gender,
    country,
    subscription_type,
    signup_date
) VALUES (
    %(user_id)s,
    %(email)s,
    %(age_group)s,
    %(gender)s,
    %(country)s,
    %(subscription_type)s,
    %(signup_date)s
)
"""


INSERT_TRACKS_SQL = """
INSERT INTO tracks (
    track_id,
    track_title,
    artist_id,
    artist_name,
    genre,
    duration_sec
) VALUES (
    %(track_id)s,
    %(track_title)s,
    %(artist_id)s,
    %(artist_name)s,
    %(genre)s,
    %(duration_sec)s
)
"""


INSERT_PLAYLISTS_SQL = """
INSERT INTO playlists (
    playlist_id,
    owner_user_id,
    playlist_name,
    primary_genre,
    created_at
) VALUES (
    %(playlist_id)s,
    %(owner_user_id)s,
    %(playlist_name)s,
    %(primary_genre)s,
    %(created_at)s
)
"""


INSERT_EVENTS_SQL = """
INSERT INTO events (
    event_id,
    event_time,
    event_type,
    user_id,
    session_id,
    device_type,
    network_type,
    play_id,
    track_id,
    playlist_id,
    source_type,
    error_code
) VALUES (
    %(event_id)s,
    %(event_time)s,
    %(event_type)s,
    %(user_id)s,
    %(session_id)s,
    %(device_type)s,
    %(network_type)s,
    %(play_id)s,
    %(track_id)s,
    %(playlist_id)s,
    %(source_type)s,
    %(error_code)s
)
"""


def connect(settings: Settings) -> Connection:
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
        autocommit=False,
    )


def wait_for_db(settings: Settings, retries: int = 30, delay_seconds: int = 2) -> Connection:
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            connection = connect(settings)
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            print(f"DB connection is ready on attempt {attempt}.")
            return connection
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"Waiting for DB... attempt {attempt}/{retries}: {exc}")
            time.sleep(delay_seconds)
    raise RuntimeError(f"DB was not ready after {retries} attempts") from last_error


def _table_create_statements() -> list[str]:
    statements = []
    for statement in INIT_SQL_PATH.read_text(encoding="utf-8").split(";"):
        sql = statement.strip()
        upper_sql = sql.upper()
        if not sql or upper_sql.startswith("CREATE DATABASE") or upper_sql.startswith("USE "):
            continue
        statements.append(sql)
    return statements


def ensure_tables(connection: Connection) -> None:
    with connection.cursor() as cursor:
        for sql in _table_create_statements():
            cursor.execute(sql)
    connection.commit()


def reset_tables(connection: Connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS=0")
        for table_name in ("events", "playlists", "tracks", "users"):
            cursor.execute(f"TRUNCATE TABLE {table_name}")
        cursor.execute("SET FOREIGN_KEY_CHECKS=1")
    connection.commit()


def insert_users(connection: Connection, users: list[dict[str, Any]]) -> None:
    with connection.cursor() as cursor:
        cursor.executemany(INSERT_USERS_SQL, users)
    connection.commit()


def insert_tracks(connection: Connection, tracks: list[dict[str, Any]]) -> None:
    with connection.cursor() as cursor:
        cursor.executemany(INSERT_TRACKS_SQL, tracks)
    connection.commit()


def insert_playlists(connection: Connection, playlists: list[dict[str, Any]]) -> None:
    if not playlists:
        return
    with connection.cursor() as cursor:
        cursor.executemany(INSERT_PLAYLISTS_SQL, playlists)
    connection.commit()


def insert_events(connection: Connection, events: list[dict[str, Any]]) -> None:
    with connection.cursor() as cursor:
        cursor.executemany(INSERT_EVENTS_SQL, events)
    connection.commit()


def fetch_dataframe(connection: Connection, sql: str) -> pd.DataFrame:
    with connection.cursor() as cursor:
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
    return pd.DataFrame(rows, columns=columns)


def count_rows(connection: Connection, table_name: str) -> int:
    with connection.cursor() as cursor:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        row = cursor.fetchone()
    return int(row[0])
