"""GET /api/voices — list all voice personas."""

from fastapi import APIRouter

from models import VoiceListResponse
from voice_personas import VOICE_PERSONAS

router = APIRouter(tags=["voices"])


@router.get("/api/voices", response_model=VoiceListResponse)
async def list_voices():
    """Return all available voice personas with their settings and tier."""
    return VoiceListResponse(voices=VOICE_PERSONAS)
