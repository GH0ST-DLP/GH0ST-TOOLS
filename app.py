"""Cross-platform Spotify + yt-dlp auto-downloader GUI."""

from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Optional

import customtkinter as ctk

from downloader_engine import (
    ALL_FORMATS,
    DownloadTask,
    DownloaderEngine,
    is_spotify_url,
    is_valid_url,
    validate_trim_range,
)

CONFIG_PATH = Path.home() / ".media_downloader_config.json"

SPOTIFY_GREEN = "#1DB954"
SPOTIFY_GREEN_HOVER = "#1ED760"
BG_DARK = "#121212"
CARD_BG = "#181818"
INPUT_BG = "#242424"
TEXT_MUTED = "#B3B3B3"

TRANSLATIONS: dict[str, dict[str, str]] = {
    "pl": {
        "subtitle": "Wklej link ze Spotify, YouTube, SoundCloud lub innego serwisu — pobieranie ruszy automatycznie.",
        "placeholder": "Wklej link tutaj (Ctrl+V lub prawy przycisk myszy)...",
        "paste": "Wklej",
        "download": "Pobierz",
        "folder": "Folder:",
        "change": "Zmień",
        "open": "Otwórz",
        "format": "Format:",
        "watch_clipboard": "Monitoruj schowek (auto-pobieranie po skopiowaniu linku)",
        "ready": "Gotowy — wklej link, aby rozpocząć.",
        "ready_next": "Gotowy — wklej kolejny link.",
        "cancel": "Anuluj",
        "cut": "Wytnij",
        "copy": "Kopiuj",
        "select_all": "Zaznacz wszystko",
        "clear_logs": "Wyczyść logi",
        "invalid_url": "[Błąd] Nieprawidłowy adres URL: {url}",
        "queued": "[Kolejka] Dodano ({engine}): {url} [w kolejce: {qsize}]",
        "cancelling": "[Info] Anulowanie bieżącego pobierania...",
        "clipboard_detected": "[Schowek] Wykryto nowy link.",
        "trim_toggle": "Przytnij fragment",
        "trim_from_lbl": "Od:",
        "trim_to_lbl": "Do:",
        "trim_from": "00:30",
        "trim_to": "01:45",
        "trim_clear": "Wyczyść",
        "trim_hint": "(np. MM:SS lub sekundy)",
        "invalid_trim": "[Błąd] Nieprawidłowy zakres czasu (użyj np. Od: 00:30, Do: 01:45; Od < Do).",
    },
    "en": {
        "subtitle": "Paste a Spotify, YouTube, SoundCloud or other link — download starts automatically.",
        "placeholder": "Paste link here (Ctrl+V or right-click)...",
        "paste": "Paste",
        "download": "Download",
        "folder": "Folder:",
        "change": "Change",
        "open": "Open",
        "format": "Format:",
        "watch_clipboard": "Monitor clipboard (auto-download copied links)",
        "ready": "Ready — paste a link to begin.",
        "ready_next": "Ready — paste another link.",
        "cancel": "Cancel",
        "cut": "Cut",
        "copy": "Copy",
        "select_all": "Select all",
        "clear_logs": "Clear logs",
        "invalid_url": "[Error] Invalid URL: {url}",
        "queued": "[Queue] Added ({engine}): {url} [in queue: {qsize}]",
        "cancelling": "[Info] Cancelling current download...",
        "clipboard_detected": "[Clipboard] New link detected.",
        "trim_toggle": "Trim segment",
        "trim_from_lbl": "From:",
        "trim_to_lbl": "To:",
        "trim_from": "00:30",
        "trim_to": "01:45",
        "trim_clear": "Clear",
        "trim_hint": "(e.g. MM:SS or seconds)",
        "invalid_trim": "[Error] Invalid trim range (e.g. From: 00:30, To: 01:45; From < To).",
    },
}


def _maybe_run_spotdl_worker() -> None:
    """When frozen with PyInstaller, handle internal `--spotdl-worker` subprocess calls."""
    if len(sys.argv) > 1 and sys.argv[1] == "--spotdl-worker":
        sys.argv = ["spotdl", *sys.argv[2:]]
        from spotdl.console import console_entry_point

        console_entry_point()
        sys.exit(0)


def load_config() -> dict:
    default_dir = str(Path.home() / "Downloads" / "MediaDownloader")
    if CONFIG_PATH.is_file():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("output_dir", default_dir)
                data.setdefault("format", "mp3")
                data.setdefault("watch_clipboard", False)
                data.setdefault("language", "pl")
                return data
        except Exception:
            pass
    return {"output_dir": default_dir, "format": "mp3", "watch_clipboard": False, "language": "pl"}


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


class MediaDownloaderApp(ctk.CTk):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        self.title("GHOST-TOOLS")
        self.geometry("760x580")
        self.minsize(640, 500)
        self.configure(fg_color=BG_DARK)

        self.cfg = load_config()
        self.lang = self.cfg.get("language", "pl")
        if self.lang not in TRANSLATIONS:
            self.lang = "pl"
        self.task_queue: queue.Queue[DownloadTask] = queue.Queue()
        self.is_downloading = False
        self._last_auto_url = ""
        self._last_clipboard = ""
        self._paste_after_id: Optional[str] = None

        self.engine = DownloaderEngine(
            on_log=lambda msg: self.after(0, self.append_log, msg),
            on_progress=lambda val, text: self.after(0, self.update_progress, val, text),
        )

        self._build_ui()
        self._start_worker_thread()
        self._poll_clipboard()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, padx=20, pady=(18, 8), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="GHOST-TOOLS",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, sticky="w")

        self.lang_switch = ctk.CTkSegmentedButton(
            header,
            values=["PL", "EN"],
            width=84,
            height=28,
            selected_color=SPOTIFY_GREEN,
            selected_hover_color=SPOTIFY_GREEN_HOVER,
            text_color="#FFFFFF",
            command=self._on_language_change,
        )
        self.lang_switch.set(self.lang.upper())
        self.lang_switch.grid(row=0, column=1, sticky="e")

        self.subtitle_label = ctk.CTkLabel(
            header,
            text=self._t("subtitle"),
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        )
        self.subtitle_label.grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 0))

        # URL input card
        url_card = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=12)
        url_card.grid(row=1, column=0, padx=20, pady=8, sticky="ew")
        url_card.grid_columnconfigure(0, weight=1)

        self.url_var = ctk.StringVar()
        self.url_var.trace_add("write", self._on_url_var_write)
        self.url_entry = ctk.CTkEntry(
            url_card,
            textvariable=self.url_var,
            placeholder_text=self._t("placeholder"),
            height=42,
            font=ctk.CTkFont(size=14),
            fg_color=INPUT_BG,
            border_color="#333333",
        )
        self.url_entry.grid(row=0, column=0, padx=(14, 8), pady=14, sticky="ew")
        self._bind_entry_clipboard(self.url_entry)
        self.url_entry.bind("<Return>", lambda _e: self._enqueue_from_input(force=True))

        self.paste_btn = ctk.CTkButton(
            url_card,
            text=self._t("paste"),
            width=80,
            height=42,
            fg_color="#2A2A2A",
            hover_color="#3A3A3A",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._paste_button_action,
        )
        self.paste_btn.grid(row=0, column=1, padx=(0, 8), pady=14)

        self.download_btn = ctk.CTkButton(
            url_card,
            text=self._t("download"),
            width=100,
            height=42,
            fg_color=SPOTIFY_GREEN,
            hover_color=SPOTIFY_GREEN_HOVER,
            text_color="#000000",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=lambda: self._enqueue_from_input(force=True),
        )
        self.download_btn.grid(row=0, column=2, padx=(0, 14), pady=14)

        # Settings bar
        settings_card = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=12)
        settings_card.grid(row=2, column=0, padx=20, pady=6, sticky="ew")
        settings_card.grid_columnconfigure(1, weight=1)

        self.folder_label = ctk.CTkLabel(settings_card, text=self._t("folder"), text_color=TEXT_MUTED)
        self.folder_label.grid(row=0, column=0, padx=(14, 6), pady=12, sticky="w")
        self.dir_var = ctk.StringVar(value=self.cfg["output_dir"])
        self.dir_entry = ctk.CTkEntry(
            settings_card,
            textvariable=self.dir_var,
            fg_color=INPUT_BG,
            border_color="#333333",
            state="readonly",
        )
        self.dir_entry.grid(row=0, column=1, padx=6, pady=12, sticky="ew")

        self.change_dir_btn = ctk.CTkButton(
            settings_card,
            text=self._t("change"),
            width=75,
            fg_color="#2A2A2A",
            hover_color="#3A3A3A",
            command=self._choose_dir,
        )
        self.change_dir_btn.grid(row=0, column=2, padx=4, pady=12)

        self.open_dir_btn = ctk.CTkButton(
            settings_card,
            text=self._t("open"),
            width=75,
            fg_color="#2A2A2A",
            hover_color="#3A3A3A",
            command=self._open_dir,
        )
        self.open_dir_btn.grid(row=0, column=3, padx=(4, 14), pady=12)

        # Format + clipboard monitor row
        opts_row = ctk.CTkFrame(settings_card, fg_color="transparent")
        opts_row.grid(row=1, column=0, columnspan=4, padx=14, pady=(0, 12), sticky="ew")
        opts_row.grid_columnconfigure(3, weight=1)

        self.format_label = ctk.CTkLabel(opts_row, text=self._t("format"), text_color=TEXT_MUTED)
        self.format_label.grid(row=0, column=0, padx=(0, 8), sticky="w")
        self.format_var = ctk.StringVar(value=self.cfg.get("format", "mp3"))
        self.format_menu = ctk.CTkOptionMenu(
            opts_row,
            variable=self.format_var,
            values=list(ALL_FORMATS),
            width=110,
            fg_color=INPUT_BG,
            button_color="#2A2A2A",
            button_hover_color="#3A3A3A",
            command=self._on_format_change,
        )
        self.format_menu.grid(row=0, column=1, padx=(0, 20), sticky="w")

        self.watch_var = ctk.BooleanVar(value=bool(self.cfg.get("watch_clipboard", False)))
        self.watch_switch = ctk.CTkSwitch(
            opts_row,
            text=self._t("watch_clipboard"),
            variable=self.watch_var,
            progress_color=SPOTIFY_GREEN,
            command=self._on_watch_toggle,
        )
        self.watch_switch.grid(row=0, column=2, sticky="w")

        # Trim row (clear toggle + From / To + Clear button)
        trim_row = ctk.CTkFrame(settings_card, fg_color="transparent")
        trim_row.grid(row=2, column=0, columnspan=4, padx=14, pady=(0, 12), sticky="ew")

        self.trim_enabled_var = ctk.BooleanVar(value=False)
        self.trim_checkbox = ctk.CTkCheckBox(
            trim_row,
            text=self._t("trim_toggle"),
            variable=self.trim_enabled_var,
            fg_color=SPOTIFY_GREEN,
            hover_color=SPOTIFY_GREEN_HOVER,
            command=self._on_trim_toggle,
        )
        self.trim_checkbox.grid(row=0, column=0, padx=(0, 12), sticky="w")

        self.trim_from_label = ctk.CTkLabel(trim_row, text=self._t("trim_from_lbl"), text_color=TEXT_MUTED)
        self.trim_from_label.grid(row=0, column=1, padx=(0, 4), sticky="w")

        self.start_var = ctk.StringVar()
        self.start_entry = ctk.CTkEntry(
            trim_row,
            textvariable=self.start_var,
            placeholder_text=self._t("trim_from"),
            width=85,
            fg_color=INPUT_BG,
            border_color="#333333",
            state="disabled",
        )
        self.start_entry.grid(row=0, column=2, padx=(0, 10), sticky="w")

        self.trim_to_label = ctk.CTkLabel(trim_row, text=self._t("trim_to_lbl"), text_color=TEXT_MUTED)
        self.trim_to_label.grid(row=0, column=3, padx=(0, 4), sticky="w")

        self.end_var = ctk.StringVar()
        self.end_entry = ctk.CTkEntry(
            trim_row,
            textvariable=self.end_var,
            placeholder_text=self._t("trim_to"),
            width=85,
            fg_color=INPUT_BG,
            border_color="#333333",
            state="disabled",
        )
        self.end_entry.grid(row=0, column=4, padx=(0, 10), sticky="w")

        self.trim_clear_btn = ctk.CTkButton(
            trim_row,
            text=self._t("trim_clear"),
            width=75,
            fg_color="#2A2A2A",
            hover_color="#3A3A3A",
            state="disabled",
            command=self._clear_trim,
        )
        self.trim_clear_btn.grid(row=0, column=5, padx=(0, 10), sticky="w")

        self.trim_hint_label = ctk.CTkLabel(
            trim_row,
            text=self._t("trim_hint"),
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        )
        self.trim_hint_label.grid(row=0, column=6, sticky="w")

        # Progress & log card
        log_card = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=12)
        log_card.grid(row=3, column=0, padx=20, pady=(6, 18), sticky="nsew")
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(2, weight=1)

        status_row = ctk.CTkFrame(log_card, fg_color="transparent")
        status_row.grid(row=0, column=0, padx=14, pady=(12, 6), sticky="ew")
        status_row.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            status_row,
            text=self._t("ready"),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#FFFFFF",
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        self.cancel_btn = ctk.CTkButton(
            status_row,
            text=self._t("cancel"),
            width=80,
            height=28,
            fg_color="#8B2626",
            hover_color="#A83232",
            state="disabled",
            command=self._cancel_current,
        )
        self.cancel_btn.grid(row=0, column=1, padx=(8, 0), sticky="e")

        self.progress_bar = ctk.CTkProgressBar(
            log_card,
            progress_color=SPOTIFY_GREEN,
            fg_color="#2A2A2A",
            height=10,
        )
        self.progress_bar.grid(row=1, column=0, padx=14, pady=(0, 10), sticky="ew")
        self.progress_bar.set(0)

        self.log_box = ctk.CTkTextbox(
            log_card,
            fg_color="#101010",
            text_color="#DCDCDC",
            font=ctk.CTkFont(family="Consolas" if os.name == "nt" else "monospace", size=12),
            activate_scrollbars=True,
        )
        self.log_box.grid(row=2, column=0, padx=14, pady=(0, 14), sticky="nsew")
        self.log_box.configure(state="disabled")
        self._bind_log_clipboard()

    def _read_clipboard(self) -> str:
        """Read text from system clipboard with Linux CLI fallbacks."""
        try:
            return self.clipboard_get()
        except Exception:
            pass
        for cmd in (
            ["wl-paste", "--no-newline"],
            ["xclip", "-o", "-selection", "clipboard"],
            ["xsel", "-ob"],
        ):
            if shutil.which(cmd[0]):
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True, timeout=1.5)
                    if res.returncode == 0 and res.stdout:
                        return res.stdout
                except Exception:
                    pass
        return ""

    def _write_clipboard(self, text: str) -> None:
        """Write text to system clipboard."""
        try:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
        except Exception:
            pass

    def _bind_entry_clipboard(self, ctk_entry: ctk.CTkEntry) -> None:
        entry = ctk_entry._entry
        for seq in ("<Control-v>", "<Control-V>", "<Control-Shift-v>", "<Control-Shift-V>", "<Shift-Insert>", "<<Paste>>"):
            entry.bind(seq, self._paste_to_entry)
        for seq in ("<Control-c>", "<Control-C>", "<Control-Insert>"):
            entry.bind(seq, self._copy_from_entry)
        for seq in ("<Control-x>", "<Control-X>"):
            entry.bind(seq, self._cut_from_entry)
        for seq in ("<Control-a>", "<Control-A>"):
            entry.bind(seq, self._select_all_entry)

        self.entry_menu = tk.Menu(entry, tearoff=0, bg="#242424", fg="#FFFFFF", activebackground=SPOTIFY_GREEN, activeforeground="#000000")
        self.entry_menu.add_command(label=self._t("cut"), command=lambda: self._cut_from_entry())
        self.entry_menu.add_command(label=self._t("copy"), command=lambda: self._copy_from_entry())
        self.entry_menu.add_command(label=self._t("paste"), command=lambda: self._paste_to_entry())
        self.entry_menu.add_separator()
        self.entry_menu.add_command(label=self._t("select_all"), command=lambda: self._select_all_entry())
        entry.bind("<Button-3>", lambda e: self.entry_menu.tk_popup(e.x_root, e.y_root))

    def _bind_log_clipboard(self) -> None:
        tb = self.log_box._textbox
        for seq in ("<Control-c>", "<Control-C>", "<Control-Insert>"):
            tb.bind(seq, self._copy_from_log)
        for seq in ("<Control-a>", "<Control-A>"):
            tb.bind(seq, self._select_all_log)

        self.log_menu = tk.Menu(tb, tearoff=0, bg="#242424", fg="#FFFFFF", activebackground=SPOTIFY_GREEN, activeforeground="#000000")
        self.log_menu.add_command(label=self._t("copy"), command=lambda: self._copy_from_log())
        self.log_menu.add_command(label=self._t("select_all"), command=lambda: self._select_all_log())
        self.log_menu.add_separator()
        self.log_menu.add_command(label=self._t("clear_logs"), command=self._clear_logs)
        tb.bind("<Button-3>", lambda e: self.log_menu.tk_popup(e.x_root, e.y_root))

    def _t(self, key: str, **kwargs: object) -> str:
        text = TRANSLATIONS.get(self.lang, TRANSLATIONS["pl"]).get(key, key)
        return text.format(**kwargs) if kwargs else text

    def _on_language_change(self, value: str) -> None:
        self.lang = value.lower()
        self.cfg["language"] = self.lang
        save_config(self.cfg)
        self._apply_language()

    def _apply_language(self) -> None:
        self.subtitle_label.configure(text=self._t("subtitle"))
        self.url_entry.configure(placeholder_text=self._t("placeholder"))
        self.paste_btn.configure(text=self._t("paste"))
        self.download_btn.configure(text=self._t("download"))
        self.folder_label.configure(text=self._t("folder"))
        self.change_dir_btn.configure(text=self._t("change"))
        self.open_dir_btn.configure(text=self._t("open"))
        self.format_label.configure(text=self._t("format"))
        self.watch_switch.configure(text=self._t("watch_clipboard"))
        self.trim_checkbox.configure(text=self._t("trim_toggle"))
        self.trim_from_label.configure(text=self._t("trim_from_lbl"))
        self.trim_to_label.configure(text=self._t("trim_to_lbl"))
        self.start_entry.configure(placeholder_text=self._t("trim_from"))
        self.end_entry.configure(placeholder_text=self._t("trim_to"))
        self.trim_clear_btn.configure(text=self._t("trim_clear"))
        self.trim_hint_label.configure(text=self._t("trim_hint"))
        self.cancel_btn.configure(text=self._t("cancel"))
        if not self.is_downloading:
            self.status_label.configure(text=self._t("ready"))
        self.entry_menu.entryconfigure(0, label=self._t("cut"))
        self.entry_menu.entryconfigure(1, label=self._t("copy"))
        self.entry_menu.entryconfigure(2, label=self._t("paste"))
        self.entry_menu.entryconfigure(4, label=self._t("select_all"))
        self.log_menu.entryconfigure(0, label=self._t("copy"))
        self.log_menu.entryconfigure(1, label=self._t("select_all"))
        self.log_menu.entryconfigure(3, label=self._t("clear_logs"))

    def _paste_to_entry(self, _event=None) -> str:
        text = self._read_clipboard().strip()
        if not text:
            return "break"
        entry = self.url_entry._entry
        entry.focus_set()
        try:
            if entry.selection_present():
                entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
        except Exception:
            pass
        # If placeholder is currently displayed, CTkEntry clears it on focus/insert
        if self.url_var.get() == "" and entry.get() == self.url_entry._placeholder_text:
            entry.delete(0, tk.END)
        entry.insert(tk.INSERT, text)
        self.url_var.set(entry.get())
        self._schedule_auto_enqueue()
        return "break"

    def _paste_button_action(self) -> None:
        self._paste_to_entry()
        self._enqueue_from_input(force=False)

    def _copy_from_entry(self, _event=None) -> str:
        entry = self.url_entry._entry
        try:
            if entry.selection_present():
                self._write_clipboard(entry.selection_get())
            else:
                val = self.url_var.get()
                if val:
                    self._write_clipboard(val)
        except Exception:
            pass
        return "break"

    def _cut_from_entry(self, _event=None) -> str:
        entry = self.url_entry._entry
        try:
            if entry.selection_present():
                self._write_clipboard(entry.selection_get())
                entry.delete(tk.SEL_FIRST, tk.SEL_LAST)
                self.url_var.set(entry.get())
        except Exception:
            pass
        return "break"

    def _select_all_entry(self, _event=None) -> str:
        entry = self.url_entry._entry
        entry.focus_set()
        entry.select_range(0, tk.END)
        entry.icursor(tk.END)
        return "break"

    def _copy_from_log(self, _event=None) -> str:
        tb = self.log_box._textbox
        try:
            if tb.tag_ranges(tk.SEL):
                self._write_clipboard(tb.get(tk.SEL_FIRST, tk.SEL_LAST))
        except Exception:
            pass
        return "break"

    def _select_all_log(self, _event=None) -> str:
        tb = self.log_box._textbox
        tb.tag_add(tk.SEL, "1.0", tk.END)
        return "break"

    def _clear_logs(self) -> None:
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state="disabled")

    def _on_url_var_write(self, *_args) -> None:
        val = self.url_var.get().strip()
        if is_valid_url(val):
            self._schedule_auto_enqueue()

    def _schedule_auto_enqueue(self) -> None:
        if self._paste_after_id:
            self.after_cancel(self._paste_after_id)
        self._paste_after_id = self.after(120, lambda: self._enqueue_from_input(force=False))

    def _enqueue_from_input(self, force: bool = False) -> None:
        url = self.url_var.get().strip()
        if not is_valid_url(url):
            if force and url:
                self.append_log(self._t("invalid_url", url=url))
            return
        if not force and url == self._last_auto_url:
            return
        self._last_auto_url = url
        self._enqueue_url(url)
        self.url_var.set("")

    def _on_trim_toggle(self) -> None:
        state = "normal" if self.trim_enabled_var.get() else "disabled"
        self.start_entry.configure(state=state)
        self.end_entry.configure(state=state)
        self.trim_clear_btn.configure(state=state)
        if state == "normal":
            self.start_entry.focus_set()

    def _clear_trim(self) -> None:
        self.start_var.set("")
        self.end_var.set("")

    def _enqueue_url(self, url: str) -> None:
        start_t = self.start_var.get().strip() if self.trim_enabled_var.get() else ""
        end_t = self.end_var.get().strip() if self.trim_enabled_var.get() else ""
        if (start_t or end_t) and not validate_trim_range(start_t, end_t):
            self.append_log(self._t("invalid_trim"))
            return
        task = DownloadTask(
            url=url,
            output_dir=self.dir_var.get(),
            fmt=self.format_var.get(),
            start_time=start_t,
            end_time=end_t,
        )
        self.task_queue.put(task)
        qsize = self.task_queue.qsize()
        engine = "Spotify (spotDL)" if is_spotify_url(url) else "yt-dlp"
        if start_t or end_t:
            engine = f"{engine}, {start_t or '0'} -> {end_t or 'end'}"
        self.append_log(self._t("queued", engine=engine, url=url, qsize=qsize))

    def _start_worker_thread(self) -> None:
        threading.Thread(target=self._worker_loop, daemon=True).start()

    def _worker_loop(self) -> None:
        while True:
            task = self.task_queue.get()
            self.after(0, self._set_busy_ui, True)
            try:
                self.engine.run_task(task)
            finally:
                self.task_queue.task_done()
                if self.task_queue.empty():
                    self.after(0, self._set_busy_ui, False)

    def _set_busy_ui(self, busy: bool) -> None:
        self.is_downloading = busy
        self.cancel_btn.configure(state="normal" if busy else "disabled")
        if not busy:
            self.status_label.configure(text=self._t("ready_next"))

    def _cancel_current(self) -> None:
        self.append_log(self._t("cancelling"))
        self.engine.cancel()

    def _poll_clipboard(self) -> None:
        if self.watch_var.get():
            try:
                clip = self._read_clipboard().strip()
                if clip != self._last_clipboard and is_valid_url(clip):
                    self._last_clipboard = clip
                    self.append_log(self._t("clipboard_detected"))
                    self._enqueue_url(clip)
            except Exception:
                pass
        self.after(1000, self._poll_clipboard)

    def _choose_dir(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.dir_var.get())
        if chosen:
            self.dir_var.set(chosen)
            self.cfg["output_dir"] = chosen
            save_config(self.cfg)

    def _open_dir(self) -> None:
        target = self.dir_var.get()
        os.makedirs(target, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(target)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])

    def _on_format_change(self, value: str) -> None:
        self.cfg["format"] = value
        save_config(self.cfg)

    def _on_watch_toggle(self) -> None:
        self.cfg["watch_clipboard"] = bool(self.watch_var.get())
        save_config(self.cfg)
        if self.watch_var.get():
            self._last_clipboard = self._read_clipboard().strip()

    def update_progress(self, value: float, text: str) -> None:
        self.progress_bar.set(max(0.0, min(1.0, value)))
        self.status_label.configure(text=text)

    def append_log(self, msg: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _on_close(self) -> None:
        self.engine.cancel()
        self.destroy()


def main() -> None:
    _maybe_run_spotdl_worker()
    app = MediaDownloaderApp()
    app.mainloop()


if __name__ == "__main__":
    main()
