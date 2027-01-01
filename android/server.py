"""GH0ST-DLP Android/Termux Web UI & API server."""

from __future__ import annotations

import os
import queue
import sys
import threading
from collections import deque
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from downloader_engine import (
    ALL_FORMATS,
    DownloadTask,
    DownloaderEngine,
    default_output_dir,
    is_spotify_url,
    is_valid_timestamp,
    is_valid_url,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="GHOST-TOOLS")

state_lock = threading.Lock()
task_queue: queue.Queue[DownloadTask] = queue.Queue()
logs: deque[str] = deque(maxlen=250)
status_state = {
    "busy": False,
    "progress": 0.0,
    "status_text": "Gotowy — wklej link, aby rozpocząć.",
    "active_engine": None,
    "output_dir": default_output_dir(),
}


def append_log(msg: str) -> None:
    with state_lock:
        logs.append(msg)


def update_progress(val: float, text: str) -> None:
    with state_lock:
        status_state["progress"] = max(0.0, min(1.0, val))
        status_state["status_text"] = text


engine = DownloaderEngine(on_log=append_log, on_progress=update_progress)


def _worker_loop() -> None:
    while True:
        task = task_queue.get()
        with state_lock:
            status_state["busy"] = True
            status_state["active_engine"] = task.engine_name
            status_state["progress"] = 0.0
        try:
            engine.run_task(task)
        finally:
            task_queue.task_done()
            if task_queue.empty():
                with state_lock:
                    status_state["busy"] = False
                    status_state["active_engine"] = None
                    status_state["status_text"] = "Gotowy — wklej kolejny link."


threading.Thread(target=_worker_loop, daemon=True).start()


class DownloadRequest(BaseModel):
    url: str
    fmt: str = "mp3"
    output_dir: str | None = None
    start_time: str = ""
    end_time: str = ""


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/manifest.json")
def manifest() -> JSONResponse:
    return JSONResponse(
        {
            "name": "GHOST-TOOLS",
            "short_name": "GHOST-TOOLS",
            "start_url": "/",
            "display": "standalone",
            "background_color": "#121212",
            "theme_color": "#1DB954",
        }
    )


@app.post("/api/download")
def enqueue_download(req: DownloadRequest) -> dict:
    url = req.url.strip()
    if not is_valid_url(url):
        raise HTTPException(status_code=400, detail="Nieprawidłowy adres URL")
    start_t = req.start_time.strip()
    end_t = req.end_time.strip()
    if not is_valid_timestamp(start_t) or not is_valid_timestamp(end_t):
        raise HTTPException(status_code=400, detail="Nieprawidłowy format czasu (użyj np. 00:30)")
    fmt = req.fmt if req.fmt in ALL_FORMATS else "mp3"
    out_dir = (req.output_dir or status_state["output_dir"]).strip() or default_output_dir()
    with state_lock:
        status_state["output_dir"] = out_dir
    task = DownloadTask(url=url, output_dir=out_dir, fmt=fmt, start_time=start_t, end_time=end_t)
    task_queue.put(task)
    eng = "Spotify (spotDL)" if is_spotify_url(url) else "yt-dlp"
    append_log(f"[Kolejka] Dodano ({eng}): {url} [w kolejce: {task_queue.qsize()}]")
    return {"ok": True, "engine": eng, "queue_size": task_queue.qsize()}


@app.post("/api/cancel")
def cancel_download() -> dict:
    append_log("[Info] Anulowanie bieżącego pobierania...")
    engine.cancel()
    return {"ok": True}


@app.post("/api/clear-logs")
def clear_logs() -> dict:
    with state_lock:
        logs.clear()
    return {"ok": True}


@app.get("/api/status")
def get_status() -> dict:
    with state_lock:
        out_dir = str(status_state["output_dir"])
        files: list[str] = []
        if os.path.isdir(out_dir):
            entries = sorted(
                Path(out_dir).iterdir(),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            files = [p.name for p in entries[:15] if p.is_file()]
        return {
            "busy": status_state["busy"],
            "progress": status_state["progress"],
            "status_text": status_state["status_text"],
            "active_engine": status_state["active_engine"],
            "queue_size": task_queue.qsize(),
            "output_dir": out_dir,
            "logs": list(logs),
            "recent_files": files,
        }


def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--cli":
        url = sys.argv[2]
        fmt = sys.argv[3] if len(sys.argv) >= 4 else "mp3"
        task = DownloadTask(url=url, output_dir=default_output_dir(), fmt=fmt)
        cli_engine = DownloaderEngine(on_log=print, on_progress=lambda _p, _t: None)
        sys.exit(0 if cli_engine.run_task(task) else 1)

    port = int(os.environ.get("GH0ST_DLP_PORT", "8765"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
