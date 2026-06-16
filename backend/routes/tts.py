"""POST /api/tts-preview — generate a short TTS preview for a voice."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from models import TTSPreviewRequest
from services.tts_engine import generate_preview
from voice_personas import VOICE_MAP

router = APIRouter(tags=["tts"])


@router.post("/api/tts-preview")
async def tts_preview(req: TTSPreviewRequest):
    """Generate a short audio preview (MP3) for the given voice persona."""
    if req.voice_id not in VOICE_MAP:
        raise HTTPException(status_code=404, detail=f"Unknown voice_id: {req.voice_id}")

    try:
        audio_bytes = await generate_preview(req.voice_id, req.text)
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"inline; filename=\"{req.voice_id}_preview.mp3\"",
                "Content-Length": str(len(audio_bytes)),
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS preview failed: {str(e)}")
