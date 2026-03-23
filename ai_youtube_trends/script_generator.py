"""Generate YouTube-ready scripts using an AI language model."""

from ai_youtube_trends import config
from ai_youtube_trends.utils import get_logger

logger = get_logger(__name__)

_PROMPT_TEMPLATE = """Write a YouTube script about {topic}.

Structure:
1. Hook
2. Introduction
3. Background explanation
4. Three key points
5. Conclusion
6. Call to action

Target length: {length} words.

Style: Engaging, simple, YouTube narration friendly."""


def generate_script(topic: str) -> str:
    """Generate a YouTube script for the given topic.

    Calls the configured AI model via the OpenAI-compatible API.  If the API
    call fails, a placeholder script is returned so the pipeline can continue.

    Args:
        topic: The topic to write a script about.

    Returns:
        The full script as a plain-text string.
    """
    prompt = _PROMPT_TEMPLATE.format(topic=topic, length=config.SCRIPT_LENGTH)

    try:
        return _call_openai(prompt)
    except Exception as exc:  # noqa: BLE001
        logger.error("Script generation failed for %r: %s", topic, exc)
        return _placeholder_script(topic)


def _call_openai(prompt: str) -> str:
    """Send the prompt to the OpenAI API and return the response text."""
    import openai  # noqa: PLC0415

    client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=config.AI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2000,
        temperature=0.7,
    )
    text = response.choices[0].message.content or ""
    logger.info("Generated script (%d chars) for topic: %r", len(text), prompt[:50])
    return text.strip()


def _placeholder_script(topic: str) -> str:
    """Return a clearly-labelled placeholder when the AI API is unavailable."""
    return (
        f"[PLACEHOLDER SCRIPT – AI API unavailable]\n\n"
        f"Topic: {topic}\n\n"
        "Hook: [Add a compelling opening question or statement here.]\n\n"
        "Introduction: [Introduce the topic and why it matters to viewers.]\n\n"
        "Background: [Provide context and history for the topic.]\n\n"
        "Key Point 1: [First major insight or argument.]\n\n"
        "Key Point 2: [Second major insight or argument.]\n\n"
        "Key Point 3: [Third major insight or argument.]\n\n"
        "Conclusion: [Summarise the key takeaways.]\n\n"
        "Call to Action: [Ask viewers to like, comment, and subscribe.]\n"
    )
