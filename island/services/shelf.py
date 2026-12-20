"""Persistent File Shelf service with clipboard/screenshot monitoring and cancellable shutdown."""

from __future__ import annotations

import ctypes as ct
import hashlib
import json
import os
import re
import shutil
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from threading import Event, RLock
from typing import Any
from uuid import uuid4

from PySide6.QtCore import (
    QFileSystemWatcher,
    QMimeData,
    QObject,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import QDesktopServices, QDrag, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

from ..core.models import ShelfItem, atomic_write
from ..core.strings import LABELS as S
from ..core.study import looks_sensitive_clipboard_text

OWN_MIME_FORMAT = "application/x-island-owned"
MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_TEXT_CHARS = 20_000
MAX_SHELF_ITEMS = 10

_SECRET_PATTERN = re.compile(
    r"(?i)private key|(?:password|passwd|api[_ -]?key|token|secret|authorization)\s*[:=]|\bbearer\s+"
)
_TOKEN_PATTERN = re.compile(r"(?=.*[a-zA-Z])(?=.*\d)\S{20,}")
_UID_PATTERN = re.compile(r"[a-f0-9]{32}")
_BLOCKED_OPEN_SUFFIXES = frozenset(
    {".exe", ".bat", ".cmd", ".ps1", ".lnk", ".vbs", ".js", ".scr", ".com", ".msi"}
)


def is_private_mime(data: QMimeData) -> bool:
    for fmt in data.formats():
        if "ExcludeClipboardContentFromMonitorProcessing" in fmt:
            return True
        if "CanIncludeInClipboardHistory" in fmt and not int.from_bytes(
            data.data(fmt).data()[:4], "little"
        ):
            return True
    return data.hasFormat(OWN_MIME_FORMAT)


def is_private_native_clipboard() -> bool:
    if not hasattr(ct, "windll"):
        return False
    user = ct.windll.user32
    if user.IsClipboardFormatAvailable(
        user.RegisterClipboardFormatW("ExcludeClipboardContentFromMonitorProcessing")
    ):
        return True
    kind = user.RegisterClipboardFormatW("CanIncludeInClipboardHistory")
    if not user.IsClipboardFormatAvailable(kind):
        return False
    if not user.OpenClipboard(None):
        return True
    try:
        user.GetClipboardData.restype = ct.c_void_p
        handle = ct.c_void_p(user.GetClipboardData(kind))
        kernel = ct.windll.kernel32
        kernel.GlobalLock.restype = ct.c_void_p
        if not handle.value or kernel.GlobalSize(handle) < 4:
            return True
        address = kernel.GlobalLock(handle)
        if not address:
            return True
        try:
            return ct.c_uint32.from_address(address).value == 0
        finally:
            kernel.GlobalUnlock(handle)
    finally:
        user.CloseClipboard()


def sanitize_clipboard_text(value: str) -> str:
    stripped = value.strip()
    if looks_sensitive_clipboard_text(stripped) or _SECRET_PATTERN.search(stripped):
        return ""
    if _TOKEN_PATTERN.fullmatch(stripped):
        return ""
    return value[:MAX_TEXT_CHARS]


def discover_screenshot_folders() -> set[Path]:
    paths: set[Path] = {Path.home() / "Pictures" / "Screenshots"}
    for env_key in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if env_key in os.environ:
            paths.add(Path(os.environ[env_key]) / "Pictures" / "Screenshots")
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as folder_key:
            for value_name in ("My Pictures", "{B7BEDE81-DF94-4682-A7D8-57A52620B86F}"):
                try:
                    resolved = Path(
                        os.path.expandvars(winreg.QueryValueEx(folder_key, value_name)[0])
                    )
                    paths.add(
                        resolved / "Screenshots"
                        if value_name == "My Pictures"
                        else resolved
                    )
                except OSError:
                    continue
    except (ImportError, OSError):
        pass
    return {p for p in paths if p.is_dir()}


def _clipboard_sequence() -> int:
    if hasattr(ct, "windll"):
        return int(ct.windll.user32.GetClipboardSequenceNumber())
    return 0


class ShelfService(QObject):
    """Serialized File Shelf manager with durable JSON + backup storage."""

    changed = Signal()
    failed = Signal()

    def __init__(self, root: Path, watch: bool = False) -> None:
        super().__init__()
        self.base = root / "shelf-cache"
        self.base.mkdir(parents=True, exist_ok=True)
        self.index = root / "shelf.json"
        self.backup = root / "shelf.json.bak"
        self.items: tuple[ShelfItem, ...] = ()
        self.mark = 0
        self.lock = RLock()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.stop_event = Event()
        self.closed = False

        for path in (self.index, self.backup):
            try:
                data = json.loads(path.read_bytes())
                if data.get("version") != 1:
                    continue
                parsed = [ShelfItem(**entry) for entry in data["items"]]
                if not all(
                    _UID_PATTERN.fullmatch(item.uid)
                    and Path(item.name).name == item.name
                    and ":" not in item.name
                    and item.name not in ("", ".", "..")
                    and isinstance(item.text, str)
                    and isinstance(item.created, (int, float))
                    for item in parsed
                ):
                    continue
                self.mark = int(data["mtime"])
                self.items = tuple(
                    item for item in parsed if item.text or self.file_path(item).is_file()
                )[:MAX_SHELF_ITEMS]
                break
            except (ValueError, KeyError, OSError, TypeError):
                continue

        self.cleanup_orphans()
        self.watcher = QFileSystemWatcher(self)
        self.delay = QTimer(self, interval=350, singleShot=True)
        self.delay.timeout.connect(self.scan_folders)
        self.watcher.directoryChanged.connect(lambda _: self.delay.start())

        self.poll = QTimer(self, interval=800)
        self.sequence = _clipboard_sequence()
        self.poll.timeout.connect(self.poll_clipboard)

        self.refresh = QTimer(self, interval=60_000)
        self.refresh.timeout.connect(self.scan_folders)

        if watch:
            self.poll.start()
            self.refresh.start()
            self.scan_folders()

    def file_path(self, item: ShelfItem) -> Path:
        return self.base / item.uid / item.name

    def preview_path(self, item: ShelfItem) -> Path:
        return self.base / item.uid / "preview.png"

    def cleanup_orphans(self) -> None:
        with self.lock:
            keep = {item.uid for item in self.items if not item.text}
            for child in self.base.iterdir():
                if child.is_dir() and child.name not in keep:
                    shutil.rmtree(child, ignore_errors=True)

    def commit(self, items: tuple[ShelfItem, ...]) -> None:
        with self.lock:
            incoming = items[:MAX_SHELF_ITEMS]
            payload = json.dumps(
                {
                    "version": 1,
                    "mtime": self.mark,
                    "items": [asdict(item) for item in incoming],
                }
            ).encode("utf-8")
            atomic_write(self.index, payload)
            self.items = incoming
            try:
                atomic_write(self.backup, payload)
            finally:
                self.cleanup_orphans()
                self.changed.emit()

    def submit(self, job: Callable[..., Any], *args: Any) -> None:
        def runner() -> None:
            try:
                job(*args)
            except Exception:
                self.failed.emit()

        if not self.closed:
            self.pool.submit(runner)

    def remove(self, uid: str) -> None:
        with self.lock:
            self.commit(tuple(item for item in self.items if item.uid != uid))

    def ingest(self, src: Path | QImage | str) -> None:
        with self.lock:
            if self.stop_event.is_set():
                return
            now = time.time()
            uid = uuid4().hex
            img = QImage()
            text = ""
            temp_dir = self.base / uid
            temp_dir.mkdir(parents=True, exist_ok=True)
            temp_file = temp_dir / "staging.tmp"
            try:
                if isinstance(src, str):
                    text = sanitize_clipboard_text(src)
                    if not text:
                        return
                    name = S["Text"]
                    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                else:
                    if isinstance(src, Path):
                        name = src.name
                        if not src.is_file() or not 0 < src.stat().st_size <= MAX_FILE_BYTES:
                            raise ValueError("Invalid file size")
                        if time.time() - src.stat().st_mtime < 1.0:
                            size = src.stat().st_size
                            for _ in range(10):
                                if self.stop_event.wait(0.5):
                                    return
                                new_size = src.stat().st_size
                                if size == new_size:
                                    break
                                size = new_size
                            else:
                                raise TimeoutError("File write did not stabilize")
                        if src.stat().st_size > MAX_FILE_BYTES:
                            raise ValueError("File exceeds size limit")
                        shutil.copyfile(src, temp_file)
                        img = QImage(str(temp_file))
                    else:
                        name = S["Clipboardpng"]
                        img = src
                        if not img.save(str(temp_file), b"PNG"):
                            raise ValueError("Failed to encode clipboard image")

                    if temp_file.stat().st_size > MAX_FILE_BYTES:
                        raise ValueError("Encoded file exceeds size limit")
                    with temp_file.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()

                pixels = ""
                if not img.isNull():
                    rgba = img.convertToFormat(QImage.Format.Format_RGBA8888)
                    pixels = hashlib.sha256(bytes(rgba.constBits())).hexdigest()

                duplicate = next(
                    (
                        item
                        for idx, item in enumerate(self.items)
                        if (idx == 0 or now - item.created < 5.0)
                        and (item.digest == digest or (pixels and pixels == item.pixels))
                    ),
                    None,
                )
                if duplicate is not None and not (isinstance(src, Path) and duplicate.image):
                    return

                item = ShelfItem(
                    uid=uid,
                    name=name,
                    digest=digest,
                    text=text,
                    created=now,
                    pixels=pixels,
                    image=isinstance(src, QImage),
                )
                if not text:
                    dest = self.file_path(item)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    temp_file.replace(dest)
                    if not img.isNull():
                        img.scaled(
                            256,
                            256,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        ).save(str(self.preview_path(item)))
                self.commit((item, *(entry for entry in self.items if entry != duplicate)))
            finally:
                self.cleanup_orphans()

    def catch_up(self, paths: set[Path]) -> None:
        with self.lock:
            start = time.time_ns()
            after = self.mark or start - 86_400 * 10**9
            pending: list[tuple[int, Path]] = []
            for folder in paths:
                for path in folder.glob("*"):
                    try:
                        if (
                            not path.name.startswith((".", "~"))
                            and path.suffix.lower()
                            in (".png", ".jpg", ".jpeg", ".webp", ".bmp")
                            and path.stat().st_mtime_ns > after
                        ):
                            pending.append((path.stat().st_mtime_ns, path))
                    except OSError:
                        continue
            pending.sort()
            batch = pending if self.mark else pending[-MAX_SHELF_ITEMS:]
            for _, path in batch:
                if self.stop_event.is_set():
                    return
                try:
                    self.ingest(path)
                except (OSError, ValueError, TimeoutError):
                    self.failed.emit()
            if pending or not self.mark:
                self.mark = pending[-1][0] if pending else start
                self.commit(self.items)

    def scan_folders(self) -> None:
        if self.closed:
            return
        dirs = discover_screenshot_folders()
        current = set(self.watcher.directories())
        for path in dirs:
            if str(path) not in current:
                self.watcher.addPath(str(path))
        self.submit(self.catch_up, dirs)

    def accept(self, data: QMimeData, clipboard: bool = False) -> bool:
        if is_private_mime(data):
            return False
        files = [Path(url.toLocalFile()) for url in data.urls() if url.isLocalFile()]
        if files:
            for path in files:
                self.submit(self.ingest, path)
            return True
        if data.hasImage():
            raw = data.imageData()
            img = raw.toImage() if isinstance(raw, QPixmap) else raw
            if isinstance(img, QImage):
                self.submit(self.ingest, img.copy())
                return True
        if clipboard and data.hasText():
            self.submit(self.ingest, data.text())
            return True
        return False

    def poll_clipboard(self) -> None:
        seq = _clipboard_sequence()
        if self.sequence == seq:
            return
        self.sequence = seq
        if is_private_native_clipboard():
            return
        clipboard = QApplication.clipboard()
        if clipboard is None:
            return
        data = clipboard.mimeData()
        if data is not None and seq == _clipboard_sequence():
            self.accept(data, clipboard=True)

    def transfer(self, uid: str, owner: QWidget, mode: str) -> None:
        with self.lock:
            item = next((entry for entry in self.items if entry.uid == uid), None)
        if item is None:
            return
        mime = QMimeData()
        mime.setData(OWN_MIME_FORMAT, b"1")
        if item.text:
            mime.setText(item.text)
        else:
            file_path = self.file_path(item)
            url = QUrl.fromLocalFile(str(file_path))
            if mode == "open":
                if file_path.suffix.lower() in _BLOCKED_OPEN_SUFFIXES:
                    self.failed.emit()
                    return
                QDesktopServices.openUrl(url)
                return
            mime.setUrls([url])

        if mode == "drag":
            drag = QDrag(owner)
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.CopyAction)
        else:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setMimeData(mime)

    def flush(self) -> None:
        with self.lock:
            self.commit(self.items)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.stop_event.set()
        for timer in (self.poll, self.refresh, self.delay):
            timer.stop()
        if self.watcher.directories():
            self.watcher.removePaths(self.watcher.directories())
        self.pool.shutdown(wait=True)
        self.flush()
