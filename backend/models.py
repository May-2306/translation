"""Pydantic models for request/response schemas."""

from typing import Optional
from pydantic import BaseModel, Field


# ─── Voice ──────────────────────────────────────────────────────────

class VoicePersona(BaseModel):
    id: str
    name: str
    name_en: str
    voice_id: str  # Edge TTS voice ID
    pitch: str  # e.g. "+0Hz"
    rate: str  # e.g. "+0%"
    description: str
    category: str  # professional | emotional | casual | character
    icon: str
    tier: str  # free | pro | business

class VoiceListResponse(BaseModel):
    voices: list[VoicePersona]


# ─── Translation ────────────────────────────────────────────────────

class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    source_lang: str = "zh"
    target_lang: str = "th"

class TranslationSegment(BaseModel):
    index: int
    original: str
    translated: str

class TranslateResponse(BaseModel):
    translated_text: str
    segments: list[TranslationSegment]
    usage: dict[str, int]


# ─── TTS Preview ────────────────────────────────────────────────────

class TTSPreviewRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=200)
    voice_id: str = Field(..., min_length=1)


# ─── Dubbing ─────────────────────────────────────────────────────────

class DubResponse(BaseModel):
    task_id: str
    status: str = "queued"
    estimated_duration_seconds: int = 60

class StatusResponse(BaseModel):
    task_id: str
    status: str  # queued | processing | completed | failed
    progress: int = 0
    current_step: str = ""
    download_url: Optional[str] = None
    error: Optional[str] = None
    file_name: str = ""


# ─── Usage / Monetization ──────────────────────────────────────────

class UsageCheckRequest(BaseModel):
    user_id: str = "anonymous"

class UsageCheckResponse(BaseModel):
    tier: str = "free"
    uses_today: int = 0
    uses_limit: int = 2
    remaining_daily_uses: int = 2
    is_subscribed: bool = False
    pay_per_use_credits: int = 0
