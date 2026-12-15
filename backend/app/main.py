from __future__ import annotations

import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .downloader import DOWNLOADS_DIR, run_download
from .job_store import store
from .models import DownloadRequest, JobResponse, JobStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="streaming-downloader", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_executor = ThreadPoolExecutor(max_workers=2)


def _to_response(job: dict) -> JobResponse:
    status = job["status"]
    if not isinstance(status, JobStatus):
        status = JobStatus(status)
    return JobResponse(
        id=job["id"],
        url=job["url"],
        status=status,
        progress=job.get("progress") or 0.0,
        title=job.get("title"),
        filename=job.get("filename"),
        error=job.get("error"),
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/download", response_model=JobResponse)
def start_download(body: DownloadRequest) -> JobResponse:
    job_id = uuid.uuid4().hex
    url = str(body.url)
    job = store.create(job_id, url)
    _executor.submit(run_download, job_id, url)
    return _to_response(job)


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    job = store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job no encontrado")
    return _to_response(job)


@app.get("/api/files/{job_id}")
def get_file(job_id: str) -> FileResponse:
    job = store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job no encontrado")

    status = job["status"]
    if status != JobStatus.completed and status != "completed":
        raise HTTPException(status_code=400, detail="El archivo aún no está listo")

    filename = job.get("filename")
    if not filename:
        raise HTTPException(status_code=404, detail="Archivo no disponible")

    safe_name = Path(filename).name
    path = (DOWNLOADS_DIR / safe_name).resolve()
    try:
        path.relative_to(DOWNLOADS_DIR.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Ruta inválida") from exc

    if not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado en disco")

    return FileResponse(
        path=path,
        filename=safe_name,
        media_type="application/octet-stream",
    )
