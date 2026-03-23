"""Filter and rank trending topics for YouTube content suitability."""

import re
from typing import List

from ai_youtube_trends import config
from ai_youtube_trends.utils import get_logger

logger = get_logger(__name__)

# Words/patterns that suggest adult or inappropriate content
_ADULT_KEYWORDS = {
    "porn", "xxx", "sex", "nude", "naked", "adult", "nsfw",
    "escort", "prostitut", "hentai", "fetish",
}

# Words that indicate strong evergreen or YouTube-friendly topics
_EVERGREEN_KEYWORDS = {
    "how", "why", "what", "best", "top", "review", "tutorial",
    "explained", "guide", "tips", "secret", "truth", "exposed",
    "controversy", "drama", "crash", "price", "update", "new",
    "leaked", "viral", "trending", "breaking",
}

# Rough category hints
_CATEGORY_MAP = {
    "tech": {"ai", "openai", "gpt", "chatgpt", "apple", "google", "meta", "samsung",
              "microsoft", "tech", "software", "hardware", "phone", "computer"},
    "finance": {"bitcoin", "crypto", "stock", "market", "price", "economy", "dollar",
                "invest", "finance", "nasdaq", "trading"},
    "entertainment": {"mrbeast", "youtube", "netflix", "movie", "music", "taylor",
                      "drake", "beyonce", "celebrity", "actor", "actress", "show"},
    "gaming": {"gta", "game", "gaming", "fortnite", "minecraft", "roblox", "steam",
               "playstation", "xbox", "nintendo"},
    "sports": {"nba", "nfl", "fifa", "world cup", "football", "basketball", "tennis",
               "soccer", "olympics"},
    "news": {"election", "president", "war", "ukraine", "russia", "china", "trump",
             "biden", "congress", "government", "policy"},
}


def _is_adult(topic: str) -> bool:
    words = set(re.split(r"\W+", topic.lower()))
    return bool(words & _ADULT_KEYWORDS)


def _is_too_short(topic: str) -> bool:
    return len(topic.strip()) < config.MIN_TOPIC_LENGTH


def _is_pure_number(topic: str) -> bool:
    return bool(re.fullmatch(r"[\d\s,.$%]+", topic.strip()))


def _evergreen_score(topic: str) -> float:
    lower = topic.lower()
    score = 0.0
    for kw in _EVERGREEN_KEYWORDS:
        if kw in lower:
            score += 0.1
    return min(score, 0.5)


def _category_guess(topic: str) -> str:
    lower = set(re.split(r"\W+", topic.lower()))
    for category, keywords in _CATEGORY_MAP.items():
        if lower & keywords:
            return category
    return "general"


def _popularity_score(topic: str) -> float:
    """Heuristic popularity score based on word count and length."""
    words = topic.strip().split()
    length_score = min(len(topic) / 50, 0.4)
    words_score = min(len(words) / 5, 0.3)
    return round(length_score + words_score, 2)


def filter_topics(topics: list) -> List[dict]:
    """Filter and rank a list of topic strings for YouTube suitability.

    Args:
        topics: Raw list of topic strings.

    Returns:
        A list of dicts sorted descending by score::

            [{"topic": "MrBeast controversy", "score": 0.87, "category": "entertainment"}, ...]
    """
    results = []
    seen: set = set()

    for topic in topics:
        if not isinstance(topic, str):
            continue
        topic = topic.strip()
        key = topic.lower()

        if key in seen:
            continue
        seen.add(key)

        if _is_too_short(topic):
            logger.debug("Skipping (too short): %r", topic)
            continue
        if _is_pure_number(topic):
            logger.debug("Skipping (pure number): %r", topic)
            continue
        if _is_adult(topic):
            logger.debug("Skipping (adult content): %r", topic)
            continue

        score = round(
            _popularity_score(topic) + _evergreen_score(topic),
            2,
        )
        score = min(score, 1.0)

        results.append(
            {
                "topic": topic,
                "score": score,
                "category": _category_guess(topic),
            }
        )

    results.sort(key=lambda x: x["score"], reverse=True)
    logger.info("%d topics passed the filter.", len(results))
    return results
