"""POST /api/translate — translate Chinese text to Thai."""

from fastapi import APIRouter, HTTPException

from models import TranslateRequest, TranslateResponse
from services.translator import translate_text

router = APIRouter(tags=["translation"])


@router.post("/api/translate", response_model=TranslateResponse)
async def translate(req: TranslateRequest):
    """Translate Chinese text to Thai using OpenAI GPT-4o-mini."""
    try:
        full_text, segments, usage = await translate_text(req.text)
        return TranslateResponse(
            translated_text=full_text,
            segments=segments,
            usage=usage,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))
