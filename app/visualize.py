from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from app.config import FIGURES_DIR


def _save_figure(path: Path) -> None:
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"Saved figure: {path}")


def _bar(dataframe: pd.DataFrame, x: str, y: str, title: str, ylabel: str, path: Path) -> None:
    plt.figure(figsize=(10, 5))
    plt.bar(dataframe[x], dataframe[y], color="#2f6f9f")
    plt.title(title)
    plt.xlabel(x)
    plt.ylabel(ylabel)
    plt.xticks(rotation=35, ha="right")
    _save_figure(path)


def create_figures(results: dict[str, pd.DataFrame], output_dir: str = FIGURES_DIR) -> None:
    figure_dir = Path(output_dir)
    figure_dir.mkdir(parents=True, exist_ok=True)

    event_counts = results["event_type_counts"]
    _bar(
        event_counts,
        "event_type",
        "event_count",
        "Event Count by Event Type",
        "event_count",
        figure_dir / "event_type_counts.png",
    )

    source_rates = results["source_type_playback_rates"].fillna(0)
    plt.figure(figsize=(9, 5))
    x_positions = range(len(source_rates))
    width = 0.25
    plt.bar([x - width for x in x_positions], source_rates["play_count"], width=width, label="play_count")
    plt.bar(x_positions, source_rates["skip_count"], width=width, label="skip_count")
    plt.bar([x + width for x in x_positions], source_rates["completed_count"], width=width, label="completed_count")
    plt.title("Playback Counts by Source Type")
    plt.xlabel("source_type")
    plt.ylabel("count")
    plt.xticks(list(x_positions), source_rates["source_type"])
    plt.legend()
    _save_figure(figure_dir / "source_type_playback_counts.png")

    plt.figure(figsize=(9, 5))
    x_positions = range(len(source_rates))
    width = 0.35
    plt.bar([x - width / 2 for x in x_positions], source_rates["skip_rate"], width=width, label="skip_rate")
    plt.bar([x + width / 2 for x in x_positions], source_rates["completion_rate"], width=width, label="completion_rate")
    plt.title("Playback Rates by Source Type")
    plt.xlabel("source_type")
    plt.ylabel("rate")
    plt.ylim(0, 1)
    plt.xticks(list(x_positions), source_rates["source_type"])
    plt.legend()
    _save_figure(figure_dir / "source_type_playback_rates.png")

    age_source = results["age_group_source_type_playback_rates"].fillna(0)
    age_source["label"] = age_source["age_group"] + " / " + age_source["source_type"]
    age_source = age_source.sort_values(["age_group", "source_type"])
    x_positions = range(len(age_source))
    width = 0.35
    plt.figure(figsize=(13, 6))
    plt.bar([x - width / 2 for x in x_positions], age_source["skip_rate"], width=width, label="skip_rate")
    plt.bar([x + width / 2 for x in x_positions], age_source["completion_rate"], width=width, label="completion_rate")
    plt.title("Playback Rates by Age Group and Source Type")
    plt.xlabel("age_group / source_type")
    plt.ylabel("rate")
    plt.ylim(0, 1)
    plt.xticks(list(x_positions), age_source["label"], rotation=45, ha="right")
    plt.legend()
    _save_figure(figure_dir / "age_group_source_type_playback_rates.png")

    library_counts = results["library_playlist_event_counts"]
    _bar(
        library_counts,
        "event_type",
        "event_count",
        "Library and Playlist Event Counts",
        "event_count",
        figure_dir / "library_playlist_event_counts.png",
    )

    gender = results["gender_engagement_rates"].fillna(0).sort_values("gender")
    plt.figure(figsize=(9, 5))
    plt.bar(gender["gender"], gender["engagement_rate"], color="#4c956c")
    plt.title("Engagement Rate by Gender")
    plt.xlabel("gender")
    plt.ylabel("engagement_rate")
    plt.ylim(0, max(0.20, float(gender["engagement_rate"].max()) + 0.05))
    plt.xticks(rotation=20, ha="right")
    _save_figure(figure_dir / "gender_engagement_rates.png")

    hourly = results["hourly_usage_error_rate"].fillna(0)
    plt.figure(figsize=(10, 5))
    plt.plot(hourly["hour_of_day"], hourly["total_event_count"], marker="o")
    plt.title("Hourly Total Event Count")
    plt.xlabel("hour_of_day")
    plt.ylabel("total_event_count")
    plt.xticks(range(0, 24))
    _save_figure(figure_dir / "hourly_event_count.png")

    plt.figure(figsize=(10, 5))
    plt.plot(hourly["hour_of_day"], hourly["error_rate"], marker="o", color="#c44536")
    plt.title("Hourly Playback Error Rate")
    plt.xlabel("hour_of_day")
    plt.ylabel("error_rate")
    plt.ylim(0, max(0.15, float(hourly["error_rate"].max()) + 0.02))
    plt.xticks(range(0, 24))
    _save_figure(figure_dir / "hourly_error_rate.png")

    network = results["network_error_rate"].fillna(0)
    _bar(network, "network_type", "error_rate", "Error Rate by Network Type", "error_rate", figure_dir / "network_error_rate.png")
