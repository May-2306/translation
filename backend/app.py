"""ThaiDub.AI — Chinese-to-Thai video dubbing platform.

FastAPI application entry point.
"""

import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from services.task_manager import task_manager
from services.usage_tracker import usage_tracker

# ── Logging ────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


# ── Lifespan ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown."""
    logger.info("ThaiDub.AI starting — environment=%s", settings.environment)

    # Ensure directories exist
    os.makedirs(settings.upload_dir, exist_ok=True)
    os.makedirs(settings.output_dir, exist_ok=True)
    os.makedirs(settings.data_dir, exist_ok=True)

    # Start background cleanup
    task_manager.start_cleanup()

    logger.info("ThaiDub.AI ready — %d voice personas loaded", 10)

    yield

    # Shutdown
    await task_manager.stop_cleanup()
    logger.info("ThaiDub.AI shutting down")


# ── App Initialization ─────────────────────────────────────────────

app = FastAPI(
    title="ThaiDub.AI",
    description="中译泰视频配音平台 — 一键翻译+配音，让内容触达泰国市场",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins during development; restrict in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "development" else [],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Middleware: file size limit ────────────────────────────────────

MAX_CONTENT_LENGTH = settings.max_file_size_mb * 1024 * 1024


@app.middleware("http")
async def limit_content_length(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > MAX_CONTENT_LENGTH:
        return JSONResponse(
            status_code=413,
            content={"detail": f"文件过大。最大允许 {settings.max_file_size_mb}MB。"},
        )
    return await call_next(request)


# ── Import routes ──────────────────────────────────────────────────

from routes.voices import router as voices_router
from routes.translate import router as translate_router
from routes.tts import router as tts_router
from routes.dub import router as dub_router
from routes.usage import router as usage_router

app.include_router(voices_router)
app.include_router(translate_router)
app.include_router(tts_router)
app.include_router(dub_router)
app.include_router(usage_router)


# ── Static files (frontend) ───────────────────────────────────────

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    logger.warning("Frontend directory not found at %s — serving API only", FRONTEND_DIR)


# ── Health check ───────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": "1.0.0",
        "active_tasks": task_manager.active_count,
    }


# ── Error handlers ─────────────────────────────────────────────────

@app.exception_handler(413)
async def payload_too_large(request: Request, exc):
    return JSONResponse(
        status_code=413,
        content={"detail": f"文件过大。最大允许 {settings.max_file_size_mb}MB。"},
    )


@app.exception_handler(404)
async def not_found(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "请求的资源不存在"},
    )


@app.exception_handler(500)
async def server_error(request: Request, exc):
    logger.exception("Internal server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )
