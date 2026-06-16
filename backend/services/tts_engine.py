"""Text-to-Speech via Microsoft Edge TTS, with persona pitch/rate control.

Edge TTS is free and provides neural Thai voices. We chunk long text
to stay under the ~2000 character limit for non-Latin scripts.
"""

import asyncio
import io
from typing import Optional

import edge_tts

from voice_personas import VOICE_MAP

# Conservative limit for Thai (non-Latin) text
MAX_CHARS_PER_CHUNK = 2000


def _split_into_chunks(text: str, max_chars: int = MAX_CHARS_PER_CHUNK) -> list[str]:
    """Split text into sentence-aware chunks under max_chars."""
    if len(text) <= max_chars:
        return [text]

    # Split on Thai/Chinese sentence endings
    import re
    raw = re.split(r"(?<=[。！？.!?\n])\s*", text)
    chunks = []
    current = ""
    for part in raw:
        if not part.strip():
            continue
        if len(current) + len(part) <= max_chars:
            current += part
        else:
            if current:
                chunks.append(current.strip())
            # If a single part exceeds limit, hard-split it
            while len(part) > max_chars:
                chunks.append(part[:max_chars])
                part = part[max_chars:]
            current = part
    if current:
        chunks.append(current.strip())
    return chunks or [text]


async def generate_tts_bytes(
    text: str,
    voice_id: str,
) -> bytes:
    """Generate TTS audio (MP3) for the given text with the persona's voice settings.

    Args:
        text: Thai text to synthesize.
        voice_id: Persona ID (e.g. "salesman_male").

    Returns:
        MP3 audio bytes.

    Raises:
        ValueError: if voice_id is unknown.
        RuntimeError: if TTS fails after retries.
    """
    persona = VOICE_MAP.get(voice_id)
    if persona is None:
        raise ValueError(f"Unknown voice_id: {voice_id}")

    chunks = _split_into_chunks(text)
    audio_chunks: list[bytes] = []

    for chunk in chunks:
        data = await _single_tts(chunk, persona.voice_id, persona.pitch, persona.rate)
        audio_chunks.append(data)

    if len(audio_chunks) == 1:
        return audio_chunks[0]

    # Concatenate multiple MP3 chunks into one bytestream
    # (Simple concatenation works for MP3 with compatible encoding)
    return b"".join(audio_chunks)


async def _single_tts(
    text: str,
    voice: str,
    pitch: str,
    rate: str,
) -> bytes:
    """Single Edge TTS call, no chunking."""
    max_retries = 2
    for attempt in range(max_retries):
        try:
            communicate = edge_tts.Communicate(
                text=text,
                voice=voice,
                pitch=pitch,
                rate=rate,
            )
            audio_data = bytearray()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data.extend(chunk["data"])
            return bytes(audio_data)

        except Exception as exc:
            if attempt < max_retries - 1:
                await asyncio.sleep(1)
                continue
            raise RuntimeError(
                f"TTS failed for voice '{voice}' after {max_retries} retries: {exc}"
            ) from exc


async def generate_preview(voice_id: str, sample_text: Optional[str] = None) -> bytes:
    """Generate a short preview audio for a voice persona."""
    if sample_text is None:
        sample_text = "สวัสดีครับ ยินดีต้อนรับสู่บริการของเรา"
    return await generate_tts_bytes(sample_text, voice_id)
