CREATE DATABASE IF NOT EXISTS music_events;

USE music_events;

CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(16) PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    age_group VARCHAR(20) NOT NULL CHECK (
        age_group IN ('18-24', '25-34', '35-44', '45+')
    ),
    gender VARCHAR(30) NOT NULL CHECK (
        gender IN ('male', 'female', 'non_binary', 'prefer_not_to_say')
    ),
    country VARCHAR(10) NOT NULL CHECK (
        country IN ('KR', 'US', 'JP', 'FR')
    ),
    subscription_type VARCHAR(20) NOT NULL CHECK (
        subscription_type IN ('free', 'premium')
    ),
    signup_date DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS tracks (
    track_id VARCHAR(16) PRIMARY KEY,
    track_title VARCHAR(100) NOT NULL,
    artist_id VARCHAR(16) NOT NULL,
    artist_name VARCHAR(100) NOT NULL,
    genre VARCHAR(30) NOT NULL CHECK (
        genre IN ('pop', 'hiphop', 'rock', 'jazz', 'classical', 'electronic', 'indie')
    ),
    duration_sec INT NOT NULL CHECK (
        duration_sec BETWEEN 90 AND 420
    )
);

CREATE TABLE IF NOT EXISTS playlists (
    playlist_id VARCHAR(20) PRIMARY KEY,
    owner_user_id VARCHAR(16) NOT NULL,
    playlist_name VARCHAR(100) NOT NULL,
    primary_genre VARCHAR(30) NOT NULL CHECK (
        primary_genre IN ('pop', 'hiphop', 'rock', 'jazz', 'classical', 'electronic', 'indie')
    ),
    created_at DATETIME NOT NULL,
    CONSTRAINT fk_playlists_owner_user
        FOREIGN KEY (owner_user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS events (
    event_id VARCHAR(20) PRIMARY KEY,
    event_time DATETIME NOT NULL,
    event_type VARCHAR(40) NOT NULL,
    user_id VARCHAR(16) NOT NULL,
    session_id VARCHAR(20) NOT NULL,
    device_type VARCHAR(20) NOT NULL,
    network_type VARCHAR(20) NOT NULL,
    play_id VARCHAR(20) NULL,
    track_id VARCHAR(16) NULL,
    playlist_id VARCHAR(20) NULL,
    source_type VARCHAR(20) NULL,
    error_code VARCHAR(40) NULL,
    CONSTRAINT fk_events_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_events_track
        FOREIGN KEY (track_id) REFERENCES tracks(track_id),
    CONSTRAINT fk_events_playlist
        FOREIGN KEY (playlist_id) REFERENCES playlists(playlist_id),
    CONSTRAINT chk_event_type CHECK (
        event_type IN (
            'app_opened',
            'track_play_started',
            'track_skipped',
            'track_completed',
            'track_liked',
            'track_saved',
            'playlist_created',
            'track_added_to_playlist',
            'playlist_play_started',
            'playback_error'
        )
    ),
    CONSTRAINT chk_device_type CHECK (
        device_type IN ('mobile', 'desktop', 'tablet')
    ),
    CONSTRAINT chk_network_type CHECK (
        network_type IN ('wifi', 'cellular', 'ethernet')
    ),
    CONSTRAINT chk_source_type CHECK (
        source_type IS NULL OR source_type IN ('search', 'recommendation', 'playlist', 'autoplay')
    ),
    CONSTRAINT chk_error_code CHECK (
        error_code IS NULL OR error_code IN (
            'NETWORK_UNSTABLE',
            'BUFFERING_TIMEOUT',
            'STREAM_UNAVAILABLE',
            'DRM_LICENSE_ERROR',
            'UNKNOWN_PLAYBACK_ERROR'
        )
    )
);
