from __future__ import annotations

import threading
from typing import Any

from .models import JobStatus


class JobStore:
    """Almacén en memoria de jobs (suficiente para uso local de un usuario)."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def create(self, job_id: str, url: str) -> dict[str, Any]:
        job = {
            "id": job_id,
            "url": url,
            "status": JobStatus.queued,
            "progress": 0.0,
            "title": None,
            "filename": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = job
        return dict(job)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def update(self, job_id: str, **fields: Any) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            job.update(fields)
            return dict(job)


store = JobStore()
