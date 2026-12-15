# streaming-downloader

App web local para descargar streams **soportados por [yt-dlp](https://github.com/yt-dlp/yt-dlp)** a MP4/MKV/MP3 (según el origen). UI mínima en React + API en FastAPI, pensada para correr con Docker en tu máquina.

## Límites (importante)

- **No elude DRM.** Servicios como Netflix, Disney+, Prime Video, HBO Max, Apple TV+, Spotify con DRM, etc. **no están soportados**.
- Solo URLs que yt-dlp pueda extraer de forma pública (p. ej. YouTube y otros extractores sin protección DRM).
- Uso personal / local. Respeta los términos del sitio y la ley de tu país.

## Requisitos

- Docker y Docker Compose

## Uso rápido

```bash
docker compose up --build
```

- UI: http://localhost:5173  
- API: http://localhost:8000  
- Archivos: carpeta `./downloads` (montada en el backend)

1. Abre la UI.
2. Pega una URL (p. ej. un video de YouTube).
3. Espera a que el job termine y pulsa el enlace de descarga.

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/api/health` | Healthcheck |
| `POST` | `/api/download` | Body: `{"url":"https://..."}` → crea job |
| `GET` | `/api/jobs/{id}` | Estado / progreso del job |
| `GET` | `/api/files/{id}` | Descarga el archivo cuando `status=completed` |

## Desarrollo local (sin Docker UI)

Backend:

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Necesitas ffmpeg en el PATH
DOWNLOADS_DIR=../downloads uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
VITE_API_PROXY=http://127.0.0.1:8000 npm run dev
```

## Estructura

```
backend/          FastAPI + yt-dlp
frontend/         React (Vite)
downloads/        Salida de archivos
docker-compose.yml
```
