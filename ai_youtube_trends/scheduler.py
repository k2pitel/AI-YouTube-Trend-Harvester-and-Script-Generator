"""Periodic scheduler that runs the pipeline automatically."""

import logging
import time

import schedule

from ai_youtube_trends import config
from ai_youtube_trends.main import run_pipeline
from ai_youtube_trends.utils import get_logger

logger = get_logger(__name__)


def start(interval_hours: int = 6) -> None:
    """Schedule the pipeline to run every *interval_hours* hours and block.

    Args:
        interval_hours: How often the pipeline should run (default: 6 hours).
    """
    logger.info("Scheduler starting – pipeline will run every %d hour(s).", interval_hours)

    # Run immediately on start so we don't wait for the first interval
    run_pipeline()

    schedule.every(interval_hours).hours.do(run_pipeline)

    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    start()
