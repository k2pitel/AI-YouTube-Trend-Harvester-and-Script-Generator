"""Fetch trending topics from Google Trends with an HTTP fallback."""

import logging
from typing import Optional

import requests

from ai_youtube_trends import config
from ai_youtube_trends.utils import get_logger

logger = get_logger(__name__)

# Supported region codes mapped to Google Trends geo values
REGION_MAP = {
    "global": "",
    "united_states": "US",
    "europe": "GB",  # representative European locale
}


def fetch_trending_topics(region: Optional[str] = None) -> list:
    """Return a list of trending topic strings for the given region.

    Attempts to use pytrends first; falls back to a direct HTTP request if
    pytrends is unavailable or raises an exception.

    Args:
        region: One of "global", "united_states", or "europe".  Defaults to
            ``config.REGION``.

    Returns:
        A list of trending topic strings.
    """
    region = region or config.REGION
    geo = REGION_MAP.get(region, "US")

    try:
        return _fetch_via_pytrends(geo)
    except Exception as exc:  # noqa: BLE001
        logger.warning("pytrends failed (%s); trying HTTP fallback.", exc)
        try:
            return _fetch_via_http(geo)
        except Exception as fallback_exc:  # noqa: BLE001
            logger.error("HTTP fallback also failed: %s", fallback_exc)
            return []


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _fetch_via_pytrends(geo: str) -> list:
    """Use the pytrends library to retrieve daily trending searches."""
    from pytrends.request import TrendReq  # noqa: PLC0415

    pytrends = TrendReq(hl="en-US", tz=360, timeout=(10, 25))
    df = pytrends.trending_searches(pn=_geo_to_pn(geo))
    topics = df[0].tolist()
    logger.info("Fetched %d trending topics via pytrends (geo=%s).", len(topics), geo)
    return topics[: config.MAX_TRENDS_PER_FETCH]


def _fetch_via_http(geo: str) -> list:
    """Fallback: parse Google Trends RSS feed for the given region."""
    pn = _geo_to_pn(geo) or "united_states"
    url = f"https://trends.google.com/trends/trendingsearches/daily/rss?geo={geo or 'US'}"
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=config.REQUEST_TIMEOUT)
    response.raise_for_status()

    import re  # noqa: PLC0415

    titles = re.findall(r"<title><!\[CDATA\[(.+?)]]></title>", response.text)
    # The first <title> is the feed title itself; skip it
    topics = [t.strip() for t in titles[1:] if t.strip()]
    logger.info(
        "Fetched %d trending topics via HTTP fallback (geo=%s).", len(topics), geo
    )
    return topics[: config.MAX_TRENDS_PER_FETCH]


def _geo_to_pn(geo: str) -> str:
    """Map a geo code to the pytrends 'pn' (property name) parameter."""
    mapping = {
        "": "united_states",
        "US": "united_states",
        "GB": "united_kingdom",
    }
    return mapping.get(geo, "united_states")
