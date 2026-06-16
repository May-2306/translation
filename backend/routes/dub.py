"""POST /api/dub, GET /api/status, GET /api/download.

The dubbing pipeline runs as an async background task so Railway's 5-minute
HTTP timeout does not affect long-running video processing.
"""

import os
import uuid
import json
import logging
import asyncio
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse

from config import settings
from models import DubResponse, StatusResponse
from services.translator import translate_text
from services.tts_engine import generate_tts_bytes
from services.video_processor import (
    extract_audio,
    concat_audio,
    merge_audio_to_video,
    get_video_duration,
)
from services.task_manager import task_manager
from services.usage_tracker import usage_tracker
from voice_personas import VOICE_MAP

logger = logging.getLogger(__name__)

router = APIRouter(tags=["dubbing"])

# Allowed video extensions
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv", ".flv"}

# Max file size
MAX_FILE_SIZE = settings.max_file_size_mb * 1024 * 1024


# ── POST /api/dub ──────────────────────────────────────────────────

@router.post("/api/dub", response_model=DubResponse)
async def start_dubbing(
    video: UploadFile = File(...),
    script: str = Form(...),
    voice_id: str = Form(...),
    user_id: str = Form("anonymous"),
):
    """Start a dubbing task and return immediately with a task_id.

    The actual processing (translate → TTS → merge) runs in the background.
    Poll GET /api/status/{task_id} for progress.
    """
    # ── Validate inputs ───────────────────────────────────────────
    if not script.strip():
        raise HTTPException(status_code=400, detail="脚本不能为空")

    if voice_id not in VOICE_MAP:
        raise HTTPException(status_code=400, detail=f"未知的声音角色: {voice_id}")

    # Validate file extension
    ext = os.path.splitext(video.filename or "video.mp4")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}。支持: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # ── Check usage limits ────────────────────────────────────────
    allowed, reason = usage_tracker.can_process(user_id)
    if not allowed:
        raise HTTPException(status_code=402, detail=reason)

    # ── Create task ───────────────────────────────────────────────
    task_id = str(uuid.uuid4())
    task = task_manager.create_task(
        task_id=task_id,
        file_name=video.filename or f"video{ext}",
        user_id=user_id,
    )

    # ── Start background pipeline ─────────────────────────────────
    asyncio.create_task(_dubbing_pipeline(
        task_id=task_id,
        video_file=video,
        script=script,
        voice_id=voice_id,
        user_id=user_id,
    ))

    return DubResponse(
        task_id=task_id,
        status="queued",
        estimated_duration_seconds=_estimate_duration(script),
    )


# ── GET /api/status/{task_id} ──────────────────────────────────────

@router.get("/api/status/{task_id}", response_model=StatusResponse)
async def get_status(task_id: str):
    """Poll the progress of a dubbing task."""
    task = task_manager.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")

    return StatusResponse(
        task_id=task.task_id,
        status=task.status,
        progress=task.progress,
        current_step=task.current_step,
        download_url=task.download_url,
        error=task.error,
        file_name=task.file_name,
    )


# ── GET /api/download/{file_id} ────────────────────────────────────

@router.get("/api/download/{task_id}")
async def download_video(task_id: str):
    """Download the processed video."""
    task = task_manager.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在或已过期")
    if task.status != "completed" or not task.download_url:
        raise HTTPException(status_code=400, detail="任务尚未完成")
    if not os.path.isfile(task.download_url):
        raise HTTPException(status_code=404, detail="文件不存在或已被清理")

    return FileResponse(
        path=task.download_url,
        filename=task.file_name or f"dubbed_{task_id}.mp4",
        media_type="video/mp4",
    )


# ── Background Pipeline ────────────────────────────────────────────

def _estimate_duration(script: str) -> int:
    """Rough estimate: ~3 characters per second of Thai speech."""
    char_count = len(script)
    estimated_seconds = max(30, char_count // 3)
    return min(estimated_seconds, 600)  # Cap at 10 minutes estimate


async def _dubbing_pipeline(
    task_id: str,
    video_file: UploadFile,
    script: str,
    voice_id: str,
    user_id: str,
) -> None:
    """Full dubbing pipeline: translate → TTS → merge → cleanup.

    Runs as an asyncio.create_task so it's NOT subject to Railway's
    5-minute HTTP request timeout.
    """
    task_dir = os.path.join(settings.upload_dir, task_id)
    output_dir = os.path.join(settings.output_dir, task_id)
    os.makedirs(task_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    try:
        # ── Step 1: Save uploaded video ──────────────────────────
        task_manager.update_progress(task_id, 5, "正在保存视频...")
        video_path = os.path.join(task_dir, f"input{os.path.splitext(video_file.filename or 'video.mp4')[1]}")
        content = await video_file.read()

        if len(content) > MAX_FILE_SIZE:
            raise ValueError(f"文件过大 (最大 {settings.max_file_size_mb}MB)")

        with open(video_path, "wb") as f:
            f.write(content)

        # ── Step 2: Get video duration for usage tracking ────────
        try:
            duration = await get_video_duration(video_path)
        except Exception:
            duration = 0

        # ── Step 3: Translate ────────────────────────────────────
        task_manager.update_progress(task_id, 15, "正在翻译中文脚本 → 泰语...")
        thai_text, segments, translation_usage = await translate_text(script)
        if not thai_text.strip():
            raise ValueError("翻译结果为空")

        # ── Step 4: Generate TTS for each segment ────────────────
        segments_dir = os.path.join(task_dir, "segments")
        os.makedirs(segments_dir, exist_ok=True)

        total_segments = len(segments) if segments else 1
        audio_paths = []

        for i, seg in enumerate(segments if segments else [{"index": 0, "translated": thai_text}]):
            progress = 20 + int((i / total_segments) * 50)
            task_manager.update_progress(
                task_id, progress,
                f"正在生成配音 {i + 1}/{total_segments}...",
            )

            seg_text = seg["translated"]
            try:
                audio_bytes = await generate_tts_bytes(seg_text, voice_id)
                seg_path = os.path.join(segments_dir, f"{i}.mp3")
                with open(seg_path, "wb") as f:
                    f.write(audio_bytes)
                audio_paths.append(seg_path)
            except Exception as exc:
                logger.warning(f"TTS failed for segment {i}: {exc}")
                # Continue with remaining segments
                continue

        if not audio_paths:
            raise RuntimeError("所有TTS分段均失败，无法生成配音")

        # ── Step 5: Concatenate audio ────────────────────────────
        task_manager.update_progress(task_id, 75, "正在拼接音频...")
        full_audio_path = os.path.join(output_dir, "full_audio.mp3")
        await concat_audio(segments_dir, full_audio_path)

        # ── Step 6: Merge into video ────────────────────────────
        task_manager.update_progress(task_id, 85, "正在合并音频到视频...")
        output_video = os.path.join(output_dir, "dubbed.mp4")

        # Check if user is free tier → add watermark
        usage = usage_tracker.check_usage(user_id)
        add_watermark = usage["tier"] == "free" and settings.watermark_enabled

        await merge_audio_to_video(
            video_path=video_path,
            audio_path=full_audio_path,
            output_path=output_video,
            watermark=add_watermark,
        )

        # ── Step 7: Mark complete ───────────────────────────────
        task_manager.complete_task(task_id, output_video)
        logger.info("Dubbing task %s completed", task_id)

        # ── Record usage ─────────────────────────────────────────
        usage_tracker.record_usage(user_id, int(duration))
        if usage.get("pay_per_use_credits", 0) > 0:
            usage_tracker.deduct_credit(user_id)

    except Exception as exc:
        logger.error("Dubbing task %s failed: %s", task_id, exc, exc_info=True)
        task_manager.fail_task(task_id, str(exc))
    finally:
        # Clean up intermediate files (keep output for download)
        intermediate_dir = os.path.join(task_dir)
        if os.path.isdir(intermediate_dir):
            import shutil
            shutil.rmtree(intermediate_dir, ignore_errors=True)
