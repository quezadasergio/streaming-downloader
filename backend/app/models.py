from enum import Enum
from pydantic import BaseModel, Field, HttpUrl


class JobStatus(str, Enum):
    queued = "queued"
    downloading = "downloading"
    completed = "completed"
    failed = "failed"


class DownloadRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL del contenido a descargar")


class JobResponse(BaseModel):
    id: str
    url: str
    status: JobStatus
    progress: float = 0.0
    title: str | None = None
    filename: str | None = None
    error: str | None = None
