"""Configuration constants for AI YouTube Trend Harvester."""

import os

# Google Trends region (used by trends_fetcher)
REGION = "united_states"

# Number of videos to generate per pipeline run
VIDEOS_PER_RUN = 5

# Target script length in words
SCRIPT_LENGTH = 1000

# AI model identifier
AI_MODEL = "gpt-4o-mini"

# Root folder for all saved data
OUTPUT_FOLDER = "./data"

# Maximum number of trends to fetch per region call
MAX_TRENDS_PER_FETCH = 20

# Minimum character length for a topic to pass the filter
MIN_TOPIC_LENGTH = 5

# HTTP request timeout in seconds
REQUEST_TIMEOUT = 10

# OpenAI API key – set via the OPENAI_API_KEY environment variable
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
