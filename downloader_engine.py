"""Download engine routing Spotify URLs to spotDL and other URLs to yt-dlp."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse

import yt_dlp

SPOTIFY_URL_RE = re.compile(
    r"^https?://(open\.spotify\.com|spotify\.link|spoti\.fi)/",
    re.IGNORECASE,
)

TIMESTAMP_RE = re.compile(r"^\d+(?::[0-5]?\d){0,2}(?:\.\d+)?$")

AUDIO_FORMATS = ("mp3", "m4a", "opus", "flac")
VIDEO_FORMATS = ("mp4",)
ALL_FORMATS = AUDIO_FORMATS + VIDEO_FORMATS


def is_valid_timestamp(text: str) -> bool:
    """Return True if text is empty or a valid SS / MM:SS / HH:MM:SS timestamp."""
    text = text.strip()
    return not text or bool(TIMESTAMP_RE.match(text))


def parse_timestamp_seconds(text: str) -> Optional[float]:
    """Convert SS, MM:SS, or HH:MM:SS timestamp to seconds, or None if empty/invalid."""
    text = text.strip()
    if not text:
        return None
    if not TIMESTAMP_RE.match(text):
        return None
    parts = text.split(":")
    total = 0.0
    for part in parts:
        total = total * 60.0 + float(part)
    return total


def validate_trim_range(start_t: str, end_t: str) -> bool:
    """Return True if both timestamps are valid and start < end when both are set."""
    if not is_valid_timestamp(start_t) or not is_valid_timestamp(end_t):
        return False
    s = parse_timestamp_seconds(start_t)
    e = parse_timestamp_seconds(end_t)
    if s is not None and e is not None and s >= e:
        return False
    return True


def is_valid_url(text: str) -> bool:
    """Return True if text looks like an http(s) URL."""
    text = text.strip()
    if not text or " " in text:
        return False
    try:
        parsed = urlparse(text)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except ValueError:
        return False


def is_spotify_url(url: str) -> bool:
    """Return True if url points to Spotify."""
    return bool(SPOTIFY_URL_RE.match(url.strip()))


def find_ffmpeg() -> Optional[str]:
    """Locate ffmpeg binary on PATH or beside the executable."""
    exe_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
    for candidate in (
        exe_dir / "ffmpeg.exe",
        exe_dir / "ffmpeg",
        exe_dir / "bin" / "ffmpeg.exe",
        exe_dir / "bin" / "ffmpeg",
    ):
        if candidate.is_file():
            return str(candidate)
    return shutil.which("ffmpeg")


@dataclass
class DownloadTask:
    """Represents a single queued download."""

    url: str
    output_dir: str
    fmt: str = "mp3"
    start_time: str = ""
    end_time: str = ""

    @property
    def engine_name(self) -> str:
        return "Spotify (spotDL)" if is_spotify_url(self.url) else "yt-dlp"


class _YtDlpLogger:
    """Forwards yt-dlp log messages to the UI callback."""

    def __init__(self, on_log: Callable[[str], None]) -> None:
        self._on_log = on_log

    def debug(self, msg: str) -> None:
        if msg.startswith("[download]") or msg.startswith("[ExtractAudio]"):
            self._on_log(msg)

    def info(self, msg: str) -> None:
        self._on_log(msg)

    def warning(self, msg: str) -> None:
        self._on_log(f"[Ostrzeżenie] {msg}")

    def error(self, msg: str) -> None:
        self._on_log(f"[Błąd] {msg}")


class DownloadCancelled(Exception):
    """Raised when the user cancels the active download."""


class DownloaderEngine:
    """Executes spotDL and yt-dlp downloads with progress and cancellation support."""

    def __init__(
        self,
        on_log: Callable[[str], None],
        on_progress: Callable[[float, str], None],
    ) -> None:
        self._on_log = on_log
        self._on_progress = on_progress
        self._cancel_event = threading.Event()
        self._active_proc: Optional[subprocess.Popen[str]] = None
        self._proc_lock = threading.Lock()

    def reset_cancel(self) -> None:
        self._cancel_event.clear()

    def cancel(self) -> None:
        self._cancel_event.set()
        with self._proc_lock:
            if self._active_proc and self._active_proc.poll() is None:
                try:
                    self._active_proc.terminate()
                except OSError:
                    pass

    def run_task(self, task: DownloadTask) -> bool:
        """Run a single DownloadTask. Returns True on success, False on failure/cancel."""
        self.reset_cancel()
        os.makedirs(task.output_dir, exist_ok=True)
        ffmpeg_path = find_ffmpeg()
        if not ffmpeg_path:
            self._on_log(
                "[Uwaga] Nie znaleziono ffmpeg w systemie. Konwersja/tagowanie audio może się nie powieść."
            )

        start_t = task.start_time.strip()
        end_t = task.end_time.strip()
        before_snapshot = self._snapshot_dir(task.output_dir) if (start_t or end_t) else {}

        if is_spotify_url(task.url):
            ok = self._run_spotdl(task, ffmpeg_path)
        else:
            ok = self._run_ytdlp(task, ffmpeg_path)

        if ok and (start_t or end_t):
            self._trim_new_files(task.output_dir, before_snapshot, start_t, end_t, ffmpeg_path)
        return ok

    @staticmethod
    def _snapshot_dir(output_dir: str) -> dict[Path, int]:
        snap: dict[Path, int] = {}
        try:
            for p in Path(output_dir).iterdir():
                if p.is_file():
                    snap[p] = p.stat().st_mtime_ns
        except OSError:
            pass
        return snap

    def _trim_new_files(
        self,
        output_dir: str,
        before: dict[Path, int],
        start_t: str,
        end_t: str,
        ffmpeg_path: Optional[str],
    ) -> None:
        if not ffmpeg_path:
            self._on_log("[Przycinanie] Brak ffmpeg — pomijam przycinanie.")
            return
        after = self._snapshot_dir(output_dir)
        targets = [p for p, mtime in after.items() if p not in before or before[p] != mtime]
        if not targets:
            self._on_log("[Przycinanie] Brak nowych plików do przycięcia (plik mógł już istnieć w folderze).")
            return

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        for src in targets:
            tmp = src.with_name(f".trim_{src.name}")
            cmd = [ffmpeg_path, "-y"]
            if start_t:
                cmd.extend(["-ss", start_t])
            if end_t:
                cmd.extend(["-to", end_t])
            cmd.extend(["-i", str(src), "-c", "copy", str(tmp)])
            try:
                self._on_progress(0.95, f"ffmpeg: Przycinanie {src.name}...")
                res = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=creationflags,
                )
                if res.returncode != 0 or not tmp.is_file():
                    # Fallback with re-encode if stream copy fails
                    cmd_re = [ffmpeg_path, "-y"]
                    if start_t:
                        cmd_re.extend(["-ss", start_t])
                    if end_t:
                        cmd_re.extend(["-to", end_t])
                    cmd_re.extend(["-i", str(src), str(tmp)])
                    res = subprocess.run(
                        cmd_re,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        creationflags=creationflags,
                    )
                if res.returncode == 0 and tmp.is_file():
                    os.replace(tmp, src)
                    self._on_log(
                        f"[Przycinanie] Przycięto {src.name} ({start_t or '0'} -> {end_t or 'koniec'})."
                    )
                else:
                    if tmp.exists():
                        tmp.unlink(missing_ok=True)
                    self._on_log(f"[Przycinanie] Błąd przycinania {src.name}: {res.stderr.strip()}")
            except Exception as exc:
                if tmp.exists():
                    tmp.unlink(missing_ok=True)
                self._on_log(f"[Przycinanie] Błąd: {exc}")

    def _run_ytdlp(self, task: DownloadTask, ffmpeg_path: Optional[str]) -> bool:
        self._on_log(f"[yt-dlp] Start: {task.url} ({task.fmt})")
        self._on_progress(0.0, "yt-dlp: Łączenie...")

        def progress_hook(d: dict) -> None:
            if self._cancel_event.is_set():
                raise DownloadCancelled("Anulowano przez użytkownika")
            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                pct = (downloaded / total) if total > 0 else 0.0
                speed = d.get("_speed_str", "").strip()
                eta = d.get("_eta_str", "").strip()
                label = f"yt-dlp: {pct * 100:.1f}%"
                if speed:
                    label += f" ({speed})"
                if eta:
                    label += f" ETA {eta}"
                self._on_progress(min(max(pct, 0.0), 1.0), label)
            elif status == "finished":
                self._on_progress(1.0, "yt-dlp: Przetwarzanie / konwersja...")

        ydl_opts: dict = {
            "outtmpl": os.path.join(task.output_dir, "%(title)s.%(ext)s"),
            "noplaylist": False,
            "ignoreerrors": True,
            "overwrites": bool(task.start_time.strip() or task.end_time.strip()),
            "logger": _YtDlpLogger(self._on_log),
            "progress_hooks": [progress_hook],
        }
        if ffmpeg_path:
            ydl_opts["ffmpeg_location"] = os.path.dirname(ffmpeg_path)

        if task.fmt in AUDIO_FORMATS:
            ydl_opts["format"] = "bestaudio/best"
            ydl_opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": task.fmt,
                    "preferredquality": "0",
                },
                {"key": "FFmpegMetadata"},
            ]
        else:
            ydl_opts["format"] = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
            ydl_opts["merge_output_format"] = "mp4"

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ret = ydl.download([task.url])
            if self._cancel_event.is_set():
                self._on_log("[yt-dlp] Pobieranie anulowane.")
                return False
            if ret == 0:
                self._on_progress(1.0, "yt-dlp: Zakończono")
                self._on_log("[yt-dlp] Zakończono pomyślnie.")
                return True
            self._on_log(f"[yt-dlp] Zakończono z kodem błędu: {ret}")
            return False
        except DownloadCancelled:
            self._on_log("[yt-dlp] Pobieranie anulowane.")
            return False
        except Exception as exc:
            self._on_log(f"[yt-dlp] Błąd: {exc}")
            return False

    def _run_spotdl(
        self,
        task: DownloadTask,
        ffmpeg_path: Optional[str],
        audio_provider: Optional[str] = None,
    ) -> bool:
        fmt = task.fmt if task.fmt in AUDIO_FORMATS else "mp3"
        if task.fmt not in AUDIO_FORMATS and audio_provider is None:
            self._on_log(f"[spotDL] Spotify obsługuje tylko audio — używam formatu {fmt}.")

        provider_note = f" [{audio_provider}]" if audio_provider else ""
        self._on_log(f"[spotDL] Start: {task.url} ({fmt}){provider_note}")
        self._on_progress(0.05, "spotDL: Pobieranie metadanych ze Spotify...")

        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--spotdl-worker"]
        else:
            cmd = [sys.executable, "-m", "spotdl"]

        cmd.extend(
            [
                "download",
                task.url,
                "--output",
                os.path.join(task.output_dir, "{artists} - {title}.{output-ext}"),
                "--format",
                fmt,
            ]
        )
        if audio_provider:
            cmd.extend(["--audio", audio_provider])
        if task.start_time.strip() or task.end_time.strip():
            cmd.extend(["--overwrite", "force"])
        if ffmpeg_path:
            cmd.extend(["--ffmpeg", ffmpeg_path])

        startupinfo = None
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        saw_ssl_err = False
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                startupinfo=startupinfo,
                creationflags=creationflags,
            )
            with self._proc_lock:
                self._active_proc = proc

            assert proc.stdout is not None
            for raw_line in proc.stdout:
                if self._cancel_event.is_set():
                    break
                line = raw_line.strip()
                if not line:
                    continue
                if "SSLEOFError" in line or "music.youtube.com" in line and "SSLError" in line:
                    saw_ssl_err = True
                self._on_log(f"[spotDL] {line}")
                if "Downloaded" in line:
                    self._on_progress(0.85, "spotDL: Pobieranie utworów...")
                elif "Found" in line:
                    self._on_progress(0.25, "spotDL: Znaleziono utwory, pobieranie...")

            rc = proc.wait()
            with self._proc_lock:
                self._active_proc = None

            if self._cancel_event.is_set():
                self._on_log("[spotDL] Pobieranie anulowane.")
                return False
            if rc == 0:
                self._on_progress(1.0, "spotDL: Zakończono")
                self._on_log("[spotDL] Zakończono pomyślnie.")
                return True
            if saw_ssl_err and audio_provider is None:
                self._on_log("[spotDL] Błąd SSL z YouTube Music — ponawiam przez standardowy provider YouTube...")
                return self._run_spotdl(task, ffmpeg_path, audio_provider="youtube")
            self._on_log(f"[spotDL] Zakończono z kodem błędu: {rc}")
            return False
        except Exception as exc:
            with self._proc_lock:
                self._active_proc = None
            self._on_log(f"[spotDL] Błąd uruchomienia: {exc}")
            return False
