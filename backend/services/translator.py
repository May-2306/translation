"""Chinese-to-Thai translation via OpenAI API."""

import re
import asyncio
from typing import Optional

from openai import AsyncOpenAI, APIError, APITimeoutError, RateLimitError

from config import settings


client: Optional[AsyncOpenAI] = None


def _get_client() -> AsyncOpenAI:
    """Lazy-init OpenAI client."""
    global client
    if client is None:
        if not settings.openai_api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Create a .env file from .env.example "
                "and add your key."
            )
        client = AsyncOpenAI(api_key=settings.openai_api_key)
    return client


def _split_sentences(text: str) -> list[str]:
    """Split Chinese text into sentences on punctuation boundaries."""
    # Split on Chinese/full stop, exclamation, question mark, semicolon, newline
    raw = re.split(r"(?<=[。！？；\n])\s*", text)
    return [s.strip() for s in raw if s.strip()]


TRANSLATION_SYSTEM_PROMPT = (
    "You are a professional Chinese-to-Thai translator. "
    "Translate the following Chinese text to Thai accurately. "
    "Maintain the original tone, style, and meaning. "
    "Return ONLY the Thai translation, no explanations, no notes."
)


async def translate_text(text: str) -> tuple[str, list[dict], dict]:
    """Translate Chinese text to Thai.

    Returns:
        (full_translated_text, segments_list, usage_dict)

    Raises:
        RuntimeError: on API failures after retries.
    """
    sentences = _split_sentences(text)
    if not sentences:
        return "", [], {"input_tokens": 0, "output_tokens": 0}

    client = _get_client()
    segments = []
    total_input = 0
    total_output = 0
    translated_parts = []

    for i, sentence in enumerate(sentences):
        translated = await _translate_sentence(client, sentence, i)
        segments.append({
            "index": i,
            "original": sentence,
            "translated": translated,
        })
        translated_parts.append(translated)

    return "\n".join(translated_parts), segments, {
        "input_tokens": total_input,
        "output_tokens": total_output,
    }


async def _translate_sentence(
    client: AsyncOpenAI, sentence: str, index: int
) -> str:
    """Translate a single sentence with retry logic."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            resp = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": TRANSLATION_SYSTEM_PROMPT},
                    {"role": "user", "content": sentence},
                ],
                temperature=0.3,
                max_tokens=2048,
            )
            translated = resp.choices[0].message.content.strip()
            return translated

        except (RateLimitError, APITimeoutError, APIError) as exc:
            if attempt < max_retries - 1:
                wait = 2 ** attempt  # 1, 2, 4 seconds
                await asyncio.sleep(wait)
                continue
            raise RuntimeError(
                f"Translation failed after {max_retries} retries: {exc}"
            ) from exc


async def translate_text_simple(text: str) -> str:
    """Translate and return only the full Thai text (no segments)."""
    full, _, _ = await translate_text(text)
    return full
