import { useEffect, useRef, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "";

async function startDownload(url) {
  const res = await fetch(`${API_BASE}/api/download`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `Error ${res.status}`);
  }
  return res.json();
}

async function fetchJob(id) {
  const res = await fetch(`${API_BASE}/api/jobs/${id}`);
  if (!res.ok) {
    throw new Error(`No se pudo consultar el job (${res.status})`);
  }
  return res.json();
}

export default function App() {
  const [url, setUrl] = useState("");
  const [job, setJob] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const pollRef = useRef(null);

  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, []);

  function stopPolling() {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }

  function startPolling(jobId) {
    stopPolling();
    pollRef.current = setInterval(async () => {
      try {
        const next = await fetchJob(jobId);
        setJob(next);
        if (next.status === "completed" || next.status === "failed") {
          stopPolling();
        }
      } catch (err) {
        setError(err.message);
        stopPolling();
      }
    }, 1000);
  }

  async function onSubmit(e) {
    e.preventDefault();
    setError(null);
    setJob(null);
    stopPolling();
    setSubmitting(true);
    try {
      const created = await startDownload(url.trim());
      setJob(created);
      startPolling(created.id);
    } catch (err) {
      setError(err.message || "Error al iniciar la descarga");
    } finally {
      setSubmitting(false);
    }
  }

  const busy =
    submitting ||
    (job && (job.status === "queued" || job.status === "downloading"));

  return (
    <div className="app">
      <h1>Streaming Downloader</h1>
      <p className="subtitle">
        Pega una URL soportada por yt-dlp (sin DRM) y descarga el archivo.
      </p>

      <form onSubmit={onSubmit}>
        <input
          type="url"
          required
          placeholder="https://www.youtube.com/watch?v=..."
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          disabled={busy}
        />
        <button type="submit" disabled={busy || !url.trim()}>
          {busy ? "..." : "Descargar"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {job && (
        <div className="status">
          <div className="status-row">
            <span className="label">Estado</span>
            <span className={job.status === "failed" ? "error" : job.status === "completed" ? "ok" : ""}>
              {job.status}
            </span>
          </div>
          {job.title && (
            <div className="status-row">
              <span className="label">Título</span>
              <span>{job.title}</span>
            </div>
          )}
          <div className="progress" aria-label="progreso">
            <span style={{ width: `${job.progress || 0}%` }} />
          </div>
          <div className="status-row">
            <span className="label">Progreso</span>
            <span>{(job.progress || 0).toFixed(1)}%</span>
          </div>
          {job.error && <p className="error">{job.error}</p>}
          {job.status === "completed" && (
            <a
              className="download-link"
              href={`${API_BASE}/api/files/${job.id}`}
              download={job.filename || true}
            >
              Descargar {job.filename || "archivo"}
            </a>
          )}
        </div>
      )}

      <p className="note">
        Solo sitios sin DRM. Netflix, Disney+, Prime, HBO, Apple TV, Spotify
        protegido, etc. no están soportados.
      </p>
    </div>
  );
}
