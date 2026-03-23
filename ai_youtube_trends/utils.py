"""Utility helpers shared across the AI YouTube Trends pipeline."""

import logging
import re


def get_logger(name: str) -> logging.Logger:
    """Return a consistently configured logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger


def sanitize_filename(topic: str) -> str:
    """Convert a topic string into a safe filename (lowercase, underscores)."""
    filename = topic.lower().strip()
    filename = re.sub(r"[^\w\s-]", "", filename)
    filename = re.sub(r"[\s-]+", "_", filename)
    return filename[:100]  # cap length


def merge_unique(existing: list, new_items: list) -> list:
    """Merge two lists of topic strings, removing duplicates (case-insensitive)."""
    seen = {t.lower() for t in existing}
    merged = list(existing)
    for item in new_items:
        if item.lower() not in seen:
            merged.append(item)
            seen.add(item.lower())
    return merged
