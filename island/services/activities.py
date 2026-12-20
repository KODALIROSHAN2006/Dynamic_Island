"""Live Windows operation monitor for file transfers, archive extractions, and active downloads."""

from __future__ import annotations

import ctypes as ct
import os
import re
import time
from ctypes import wintypes as wt
from pathlib import Path

from ..core.models import LiveTask

_PROGRESS_RE = re.compile(r"(?<![\d.,])(100|[0-9]{1,2})(?:[.,]\d+)?\s*%")
_WINDOW_CLASSES = frozenset({"OperationStatusWindow", "#32770", "WinRAR"})
_DOWNLOAD_EXTENSIONS = frozenset({".crdownload", ".part", ".download"})
_APP_TITLES: dict[str, str] = {
    "explorer": "Files",
    "7zg": "7-Zip",
    "7zfm": "7-Zip",
    "winrar": "WinRAR",
    "idman": "Download",
    "fdm": "Download",
}


def parse_operation_caption(process_name: str, caption: str) -> LiveTask | None:
    """Parse window title from Explorer, 7-Zip, WinRAR, IDM, or FDM into a LiveTask."""
    key = process_name.removesuffix(".exe").casefold()
    title = _APP_TITLES.get(key)
    if title is None:
        return None
    match = _PROGRESS_RE.search(caption)
    if not match:
        return None
    percent = max(0, min(100, int(match.group(1))))
    return LiveTask(
        name=title,
        subtitle=caption.strip(),
        value=f"{percent}%",
        percent=percent,
        is_download=key in ("idman", "fdm"),
    )


def format_byte_size(byte_count: int) -> str:
    mb = byte_count / 1_048_576.0
    if mb < 1.0:
        return f"{max(1, byte_count // 1024)} KB"
    if mb < 1024.0:
        return f"{mb:.1f} MB"
    return f"{mb / 1024.0:.1f} GB"


_ENUM_WINDOWS_PROC = (
    ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    if hasattr(ct, "WINFUNCTYPE")
    else None
)


class ActivityMonitor:
    """Tracks browser partial downloads and visible Windows file-operation dialogs."""

    def __init__(self, downloads_dir: Path | None = None) -> None:
        self._downloads_dir = downloads_dir
        self._downloads_resolved = downloads_dir is not None
        self._resolved_downloads_dir: Path | None = downloads_dir
        self._seen: dict[str, tuple[int, float]] = {}

    def _resolve_downloads_dir(self) -> Path | None:
        if self._downloads_resolved:
            return self._resolved_downloads_dir
        self._downloads_resolved = True
        if self._downloads_dir is not None:
            self._resolved_downloads_dir = self._downloads_dir
            return self._resolved_downloads_dir
        if hasattr(ct, "windll"):
            try:
                import winreg

                with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
                ) as key:
                    val, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
                    if isinstance(val, str) and val:
                        folder = Path(os.path.expandvars(val))
                        if folder.is_dir():
                            self._resolved_downloads_dir = folder
                            return folder
            except OSError:
                pass
        fallback = Path.home() / "Downloads"
        self._resolved_downloads_dir = fallback if fallback.is_dir() else None
        return self._resolved_downloads_dir

    def scan_downloads(self, now: float | None = None) -> list[LiveTask]:
        folder = self._resolve_downloads_dir()
        if folder is None or not folder.is_dir():
            return []
        stamp = time.monotonic() if now is None else now
        tasks: list[LiveTask] = []
        active_names: set[str] = set()

        try:
            entries = list(folder.iterdir())
        except OSError:
            return []

        for entry in entries:
            if entry.suffix.casefold() not in _DOWNLOAD_EXTENSIONS or not entry.is_file():
                continue
            try:
                stat = entry.stat()
            except OSError:
                continue
            size = int(stat.st_size)
            active_names.add(entry.name)
            prev = self._seen.get(entry.name)
            if prev is None or prev[0] != size:
                self._seen[entry.name] = (size, stamp)
                seen_at = stamp
            else:
                seen_at = prev[1]
            age = stamp - seen_at
            if age > 30.0:
                continue
            waiting = age > 5.0
            tasks.append(
                LiveTask(
                    name=entry.stem,
                    subtitle="Waiting for data" if waiting else "Downloading",
                    value=format_byte_size(size),
                    percent=None,
                    is_download=True,
                    waiting=waiting,
                )
            )

        for old_name in [k for k in self._seen if k not in active_names]:
            del self._seen[old_name]
        return tasks

    def scan_windows(self) -> list[LiveTask]:
        if not hasattr(ct, "windll") or _ENUM_WINDOWS_PROC is None:
            return []
        import psutil

        user = ct.windll.user32
        tasks: list[LiveTask] = []
        class_buf = ct.create_unicode_buffer(128)
        title_buf = ct.create_unicode_buffer(512)

        def visit(hwnd: int, _: int) -> bool:
            if not user.IsWindowVisible(wt.HWND(hwnd)):
                return True
            if not user.GetClassNameW(wt.HWND(hwnd), class_buf, len(class_buf)):
                return True
            if class_buf.value not in _WINDOW_CLASSES:
                return True
            length = user.GetWindowTextW(wt.HWND(hwnd), title_buf, len(title_buf))
            if not length or "%" not in title_buf.value:
                return True
            pid = wt.DWORD()
            user.GetWindowThreadProcessId(wt.HWND(hwnd), ct.byref(pid))
            try:
                proc_name = psutil.Process(pid.value).name()
            except psutil.Error:
                return True
            task = parse_operation_caption(proc_name, title_buf.value)
            if task is not None:
                tasks.append(task)
            return True

        user.EnumWindows(_ENUM_WINDOWS_PROC(visit), 0)
        return tasks

    def read(self, now: float | None = None) -> list[LiveTask]:
        return self.scan_windows() + self.scan_downloads(now=now)
