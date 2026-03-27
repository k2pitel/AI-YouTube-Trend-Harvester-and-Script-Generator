"""Generate YouTube metadata (title, description, tags, thumbnail idea)."""

from ai_youtube_trends import config
from ai_youtube_trends.utils import get_logger

logger = get_logger(__name__)

_PROMPT_TEMPLATE = """Generate YouTube metadata for a video about: {topic}

Return the response in this exact format:

Title: <compelling YouTube title under 70 characters>
Description: <2-3 sentence video description>
Tags: <comma-separated list of 10-15 relevant tags>
Thumbnail Idea: <vivid one-sentence description of an eye-catching thumbnail>"""


def generate_metadata(topic: str) -> dict:
    """Generate YouTube metadata for the given topic.

    Args:
        topic: The video topic.

    Returns:
        A dict with keys: title, description, tags, thumbnail_idea.
    """
    try:
        raw = _call_openai(topic)
        return _parse_metadata(raw, topic)
    except Exception as exc:  # noqa: BLE001
        logger.error("Metadata generation failed for %r: %s", topic, exc)
        return _placeholder_metadata(topic)


def _call_openai(topic: str) -> str:
    """Send the metadata prompt to the OpenAI API."""
    import openai  # noqa: PLC0415

    prompt = _PROMPT_TEMPLATE.format(topic=topic)
    client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=config.AI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500,
        temperature=0.7,
    )
    text = response.choices[0].message.content or ""
    logger.info("Generated metadata for topic: %r", topic)
    return text.strip()


def _parse_metadata(raw: str, topic: str) -> dict:
    """Parse the structured AI response into a metadata dictionary."""
    import re  # noqa: PLC0415

    def _extract(label: str) -> str:
        match = re.search(rf"^{label}:\s*(.+)", raw, re.MULTILINE | re.IGNORECASE)
        return match.group(1).strip() if match else ""

    title = _extract("Title")
    description = _extract("Description")
    tags_raw = _extract("Tags")
    thumbnail_idea = _extract("Thumbnail Idea")

    tags = [t.strip() for t in tags_raw.split(",") if t.strip()] if tags_raw else []

    if not title:
        title = f"Everything You Need to Know About {topic}"

    return {
        "topic": topic,
        "title": title,
        "description": description,
        "tags": tags,
        "thumbnail_idea": thumbnail_idea,
    }


def _placeholder_metadata(topic: str) -> dict:
    """Return placeholder metadata when the AI API is unavailable."""
    safe_topic = topic.title()
    return {
        "topic": topic,
        "title": f"Everything You Need to Know About {safe_topic}",
        "description": (
            f"In this video, we break down everything about {safe_topic} "
            "and why it matters right now. Stay till the end for the full story."
        ),
        "tags": [
            safe_topic.lower(),
            "trending",
            "youtube",
            "viral",
            "explained",
            "news",
        ],
        "thumbnail_idea": (
            f"Bold text '{safe_topic.upper()}' on a bright background with a "
            "surprised face emoji and a red arrow pointing up."
        ),
    }
