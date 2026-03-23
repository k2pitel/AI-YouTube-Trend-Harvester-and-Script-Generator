"""Central pipeline controller for the AI YouTube Trend Harvester."""

import logging

from ai_youtube_trends import config
from ai_youtube_trends.metadata_generator import generate_metadata
from ai_youtube_trends.script_generator import generate_script
from ai_youtube_trends.storage import load_trends, save_metadata, save_script, save_trends
from ai_youtube_trends.trend_filter import filter_topics
from ai_youtube_trends.trends_fetcher import fetch_trending_topics
from ai_youtube_trends.utils import get_logger, merge_unique

logger = get_logger(__name__)


def run_pipeline(region: str | None = None, videos_per_run: int | None = None) -> None:
    """Execute the full trend-harvesting and script-generation pipeline.

    Steps:
        1. Fetch trending topics from Google Trends.
        2. Merge with the persisted global trend list.
        3. Filter and rank topics.
        4. Generate scripts and metadata for the top N topics.
        5. Save all results to disk.

    Args:
        region: Override the region from ``config.REGION``.
        videos_per_run: Override the number of videos from ``config.VIDEOS_PER_RUN``.
    """
    region = region or config.REGION
    videos_per_run = videos_per_run if videos_per_run is not None else config.VIDEOS_PER_RUN

    logger.info("=== Pipeline started (region=%s, videos=%d) ===", region, videos_per_run)

    # Step 1 – Fetch fresh trends
    logger.info("Step 1: Fetching trending topics…")
    new_trends = fetch_trending_topics(region=region)
    logger.info("Fetched %d new trending topics.", len(new_trends))

    # Step 2 – Merge with global list
    logger.info("Step 2: Merging with global trend list…")
    global_list = load_trends()
    merged = merge_unique(global_list, new_trends)
    save_trends(merged)
    logger.info("Global list now contains %d topics.", len(merged))

    # Step 3 – Filter and rank
    logger.info("Step 3: Filtering topics…")
    filtered = filter_topics(merged)
    logger.info("%d topics passed the filter.", len(filtered))

    if not filtered:
        logger.warning("No topics passed the filter; pipeline finished with no output.")
        return

    # Step 4 & 5 – Generate and save content
    logger.info("Step 4/5: Generating scripts and metadata for top %d topics…", videos_per_run)
    for item in filtered[:videos_per_run]:
        topic = item["topic"]
        logger.info("Processing topic: %r (score=%.2f)", topic, item["score"])

        script = generate_script(topic)
        metadata = generate_metadata(topic)

        save_script(topic, script)
        save_metadata(topic, metadata)

    logger.info("=== Pipeline finished. %d videos produced. ===", min(videos_per_run, len(filtered)))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_pipeline()
