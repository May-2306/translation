"""Video/audio processing via FFmpeg subprocess.

All functions use asyncio.subprocess to avoid blocking the event loop.
"""

import asyncio
import os
import logging

logger = logging.getLogger(__name__)


async def _run_ffmpeg(args: list[str], description: str = "") -> None:
    """Run an FFmpeg command asynchronously."""
    cmd = ["ffmpeg", "-y"] + args
    logger.info(f"FFmpeg: {' '.join(cmd)}")
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()

    if proc.returncode != 0:
        error_msg = stderr.decode("utf-8", errors="replace")[:500]
        raise RuntimeError(
            f"FFmpeg {description} failed (code {proc.returncode}): {error_msg}"
        )


async def extract_audio(video_path: str, output_path: str) -> str:
    """Extract audio track from video as WAV.

    Returns:
        Path to extracted audio file.
    """
    await _run_ffmpeg(
        [
            "-i", video_path,
            "-vn",                     # No video
            "-acodec", "pcm_s16le",    # WAV format
            "-ar", "44100",            # Sample rate
            "-ac", "2",                # Stereo
            output_path,
        ],
        description="audio extraction",
    )
    return output_path


async def concat_audio(segment_dir: str, output_path: str) -> str:
    """Concatenate multiple audio segments using FFmpeg concat demuxer.

    Expects segment_dir to contain numbered .mp3 files named 0.mp3, 1.mp3, ...
    """
    # Create file list for concat demuxer
    files = sorted(
        [f for f in os.listdir(segment_dir) if f.endswith(".mp3")],
        key=lambda x: int(os.path.splitext(x)[0]),
    )
    if not files:
        raise RuntimeError(f"No audio segments found in {segment_dir}")

    filelist_path = os.path.join(segment_dir, "filelist.txt")
    with open(filelist_path, "w", encoding="utf-8") as f:
        for name in files:
            abs_path = os.path.join(segment_dir, name).replace("\\", "/")
            f.write(f"file '{abs_path}'\n")

    await _run_ffmpeg(
        [
            "-f", "concat",
            "-safe", "0",
            "-i", filelist_path,
            "-c", "copy",
            output_path,
        ],
        description="audio concatenation",
    )
    return output_path


async def merge_audio_to_video(
    video_path: str,
    audio_path: str,
    output_path: str,
    watermark: bool = False,
) -> str:
    """Replace video's audio track with new audio.

    Args:
        video_path: Input video file.
        audio_path: New audio file (WAV or MP3).
        output_path: Output video file path.
        watermark: If True, add a "FREE" watermark overlay.

    Returns:
        Path to output video.
    """
    if watermark:
        # Add text watermark using drawtext filter
        filter_complex = (
            "drawtext=text='ThaiDub.AI - Free Tier':"
            "fontsize=24:fontcolor=white@0.5:"
            "x=w-tw-20:y=h-th-20:"
            "box=1:boxcolor=black@0.3:boxborderw=5"
        )
        await _run_ffmpeg(
            [
                "-i", video_path,
                "-i", audio_path,
                "-filter_complex", filter_complex,
                "-c:v", "libx264",
                "-c:a", "aac",
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-shortest",
                "-preset", "ultrafast",
                output_path,
            ],
            description="video merge with watermark",
        )
    else:
        await _run_ffmpeg(
            [
                "-i", video_path,
                "-i", audio_path,
                "-c:v", "copy",         # Copy video stream (no re-encode)
                "-c:a", "aac",          # Encode audio to AAC
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-shortest",            # Match shortest stream duration
                output_path,
            ],
            description="video merge",
        )
    return output_path


async def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {stderr.decode()}")
    return float(stdout.decode().strip())
