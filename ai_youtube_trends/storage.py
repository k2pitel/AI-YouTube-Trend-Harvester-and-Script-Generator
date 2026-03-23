"""Persist and retrieve trends, scripts, and metadata as JSON files."""

import json
import os
from pathlib import Path

from ai_youtube_trends import config
from ai_youtube_trends.utils import get_logger, sanitize_filename

logger = get_logger(__name__)

_TRENDS_FILE = Path(config.OUTPUT_FOLDER) / "trending_topics.json"
_SCRIPTS_DIR = Path(config.OUTPUT_FOLDER) / "video_scripts"
_METADATA_DIR = Path(config.OUTPUT_FOLDER) / "metadata"


def _ensure_dirs() -> None:
    """Create output directories if they do not already exist."""
    _SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    _METADATA_DIR.mkdir(parents=True, exist_ok=True)
    _TRENDS_FILE.parent.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Trend list
# ---------------------------------------------------------------------------


def save_trends(trends_list: list) -> None:
    """Persist the global trend list to disk, removing duplicates.

    Args:
        trends_list: List of topic strings to save.
    """
    _ensure_dirs()
    existing = load_trends()
    seen = {t.lower() for t in existing}
    merged = list(existing)
    for topic in trends_list:
        if topic.lower() not in seen:
            merged.append(topic)
            seen.add(topic.lower())
    with open(_TRENDS_FILE, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2, ensure_ascii=False)
    logger.info("Saved %d unique trends to %s.", len(merged), _TRENDS_FILE)


def load_trends() -> list:
    """Load the global trend list from disk.

    Returns:
        A list of topic strings, or an empty list if the file does not exist.
    """
    if not _TRENDS_FILE.exists():
        return []
    with open(_TRENDS_FILE, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        logger.warning("trending_topics.json has unexpected format; resetting.")
        return []
    return data


# ---------------------------------------------------------------------------
# Scripts
# ---------------------------------------------------------------------------


def save_script(topic: str, script_text: str) -> Path:
    """Write a generated script to a text file.

    Args:
        topic: The topic the script covers.
        script_text: The full script content.

    Returns:
        The :class:`pathlib.Path` of the saved file.
    """
    _ensure_dirs()
    filename = _SCRIPTS_DIR / f"{sanitize_filename(topic)}.txt"
    with open(filename, "w", encoding="utf-8") as fh:
        fh.write(script_text)
    logger.info("Script saved: %s", filename)
    return filename


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------


def save_metadata(topic: str, metadata: dict) -> Path:
    """Write generated metadata to a JSON file.

    Args:
        topic: The topic the metadata covers.
        metadata: Dictionary with keys title, description, tags, thumbnail_idea.

    Returns:
        The :class:`pathlib.Path` of the saved file.
    """
    _ensure_dirs()
    filename = _METADATA_DIR / f"{sanitize_filename(topic)}.json"
    with open(filename, "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, indent=2, ensure_ascii=False)
    logger.info("Metadata saved: %s", filename)
    return filename
