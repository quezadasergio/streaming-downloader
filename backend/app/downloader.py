from __future__ import annotations

import logging
import os
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import yt_dlp

from .job_store import store
from .models import JobStatus

logger = logging.getLogger(__name__)

DOWNLOADS_DIR = Path(os.environ.get("DOWNLOADS_DIR", "/downloads"))

# Parámetros de tracking que suelen romper o ensuciar la URL
_STRIP_QUERY_KEYS = {"si", "drli", "feature", "pp"}


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    query = parse_qs(parsed.query, keep_blank_values=False)
    cleaned = {k: v for k, v in query.items() if k.lower() not in _STRIP_QUERY_KEYS}
    # Conservar solo el primer valor de cada clave
    flat = {k: v[0] for k, v in cleaned.items()}
    return urlunparse(parsed._replace(query=urlencode(flat)))


def _is_youtube_music(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return "music.youtube.com" in host


def _progress_hook(job_id: str):
    def hook(d: dict) -> None:
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            progress = (downloaded / total * 100) if total else 0.0
            store.update(
                job_id,
                status=JobStatus.downloading,
                progress=round(min(progress, 99.0), 1),
            )
        elif d.get("status") == "finished":
            store.update(job_id, status=JobStatus.downloading, progress=99.0)

    return hook


def _resolve_filename(job_id: str, info: dict, prepared: str) -> str | None:
    requested = info.get("requested_downloads") or []
    if requested and requested[0].get("filepath"):
        return Path(requested[0]["filepath"]).name
    if info.get("filepath"):
        return Path(info["filepath"]).name

    candidate = Path(prepared)
    if candidate.exists():
        return candidate.name

    for suffix in (".mp4", ".mkv", ".webm", ".mp3", ".m4a", ".opus"):
        alt = candidate.with_suffix(suffix)
        if alt.exists():
            return alt.name

    matches = sorted(DOWNLOADS_DIR.glob(f"{job_id}_*"))
    if matches:
        return matches[0].name
    return None


def run_download(job_id: str, url: str) -> None:
    DOWNLOADS_DIR.mkdir(parents=True, exist_ok=True)
    url = normalize_url(url)
    outtmpl = str(DOWNLOADS_DIR / f"{job_id}_%(title).80B.%(ext)s")

    ydl_opts: dict = {
        "outtmpl": outtmpl,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [_progress_hook(job_id)],
        # Runtime JS (Deno) mejora la extracción de YouTube moderna
        "js_runtimes": {"deno": {}},
    }

    if _is_youtube_music(url):
        # Audio → MP3 para YouTube Music
        ydl_opts.update(
            {
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
        )
    else:
        ydl_opts.update(
            {
                "format": "bv*+ba/b",
                "merge_output_format": "mp4",
            }
        )

    store.update(job_id, status=JobStatus.downloading, progress=0.0, url=url)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info is None:
                raise RuntimeError("No se pudo obtener información del stream")

            title = info.get("title") or "download"
            prepared = ydl.prepare_filename(info)
            # Tras FFmpegExtractAudio el archivo pasa a .mp3
            if _is_youtube_music(url):
                prepared = str(Path(prepared).with_suffix(".mp3"))
            filename = _resolve_filename(job_id, info, prepared)
            if not filename:
                raise RuntimeError("Descarga terminó pero no se encontró el archivo")

            store.update(
                job_id,
                status=JobStatus.completed,
                progress=100.0,
                title=title,
                filename=filename,
            )
    except Exception as exc:  # noqa: BLE001 — reportar cualquier fallo al cliente
        logger.exception("Job %s falló", job_id)
        store.update(
            job_id,
            status=JobStatus.failed,
            error=str(exc),
            progress=0.0,
        )
