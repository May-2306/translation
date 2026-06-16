"""In-memory async task manager for dubbing jobs.

Stores task status in a dict so GET /api/status/{id} can poll it.
Stale tasks are cleaned up by a background timer.
"""

import os
import time
import json
import logging
import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class TaskStatus:
    task_id: str
    status: str = "queued"  # queued | processing | completed | failed
    progress: int = 0
    current_step: str = ""
    download_url: Optional[str] = None
    error: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    file_name: str = ""
    user_id: str = "anonymous"


class TaskManager:
    """Lightweight in-process task queue, no external dependencies."""

    def __init__(self, cleanup_interval: int = 3600, max_age_hours: int = 24):
        self._tasks: dict[str, TaskStatus] = {}
        self._cleanup_interval = cleanup_interval
        self._max_age_hours = max_age_hours
        self._cleanup_task: Optional[asyncio.Task] = None

    # ── Lifecycle ─────────────────────────────────────────────────

    def start_cleanup(self) -> None:
        """Launch the background cleanup loop."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            logger.info("Task cleanup loop started (interval=%ss)", self._cleanup_interval)

    async def stop_cleanup(self) -> None:
        """Stop the cleanup loop."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

    async def _cleanup_loop(self) -> None:
        """Periodically remove stale tasks."""
        while True:
            await asyncio.sleep(self._cleanup_interval)
            now = time.time()
            stale_ids = [
                tid
                for tid, t in self._tasks.items()
                if (now - t.created_at) > self._max_age_hours * 3600
            ]
            for tid in stale_ids:
                del self._tasks[tid]
                # Also clean up files
                for directory in ("uploads", "output"):
                    task_dir = os.path.join(directory, tid)
                    if os.path.isdir(task_dir):
                        import shutil
                        shutil.rmtree(task_dir, ignore_errors=True)
            if stale_ids:
                logger.info("Cleaned up %d stale tasks", len(stale_ids))

    # ── Task CRUD ─────────────────────────────────────────────────

    def create_task(self, task_id: str, file_name: str = "", user_id: str = "anonymous") -> TaskStatus:
        task = TaskStatus(
            task_id=task_id,
            file_name=file_name,
            user_id=user_id,
        )
        self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[TaskStatus]:
        return self._tasks.get(task_id)

    def update_progress(
        self,
        task_id: str,
        progress: int,
        step: str = "",
    ) -> Optional[TaskStatus]:
        task = self._tasks.get(task_id)
        if task:
            task.progress = min(progress, 100)
            task.current_step = step
            task.updated_at = time.time()
        return task

    def complete_task(self, task_id: str, download_url: str) -> Optional[TaskStatus]:
        task = self._tasks.get(task_id)
        if task:
            task.status = "completed"
            task.progress = 100
            task.download_url = download_url
            task.updated_at = time.time()
        return task

    def fail_task(self, task_id: str, error: str) -> Optional[TaskStatus]:
        task = self._tasks.get(task_id)
        if task:
            task.status = "failed"
            task.error = error
            task.updated_at = time.time()
        return task

    @property
    def active_count(self) -> int:
        return sum(1 for t in self._tasks.values() if t.status in ("queued", "processing"))


# Global singleton
task_manager = TaskManager()
