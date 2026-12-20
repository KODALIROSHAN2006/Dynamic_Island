from __future__ import annotations

import ctypes as ct
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
import winreg
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from threading import RLock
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

from .core.study import looks_sensitive_clipboard_text
from .model import Settings, atomic
from .strings import LABELS as S

OWN = "application/x-island-owned"
LIMIT = 50 * 1024 * 1024


def private(data: QMimeData) -> bool:
    for name in data.formats():
        if "ExcludeClipboardContentFromMonitorProcessing" in name:
            return True
        if "CanIncludeInClipboardHistory" in name and not int.from_bytes(
            data.data(name).data()[:4], "little"
        ):
            return True
    return data.hasFormat(OWN)


def private_native() -> bool:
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


def safe(value: str) -> str:
    text = value.strip()
    if looks_sensitive_clipboard_text(text) or re.search(
        r"(?i)private key|AIza[\w-]{24,}|github_pat_[\w-]{20,}|gh[pousr]_[\w-]{20,}|(?:password|passwd|api[_ -]?key|token|secret|authorization)\s*[:=]|\bbearer\s+",
        text,
    ):
        return ""
    if re.fullmatch(r"(?=.*[a-zA-Z])(?=.*\d)\S{20,}", text):
        return ""
    return value[:20000]


def folders() -> set[Path]:
    paths = {Path.home() / "Pictures" / "Screenshots"}
    for key in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        if key in os.environ:
            paths.add(Path(os.environ[key]) / "Pictures" / "Screenshots")
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
    ) as folder_key:
        for name in ("My Pictures", "{B7BEDE81-DF94-4682-A7D8-57A52620B86F}"):
            try:
                path = Path(
                    os.path.expandvars(winreg.QueryValueEx(folder_key, name)[0])
                )
                paths.add(path / "Screenshots" if name == "My Pictures" else path)
            except OSError:
                pass
    return {p for p in paths if p.is_dir()}


@dataclass(frozen=True)
class Item:
    uid: str
    name: str
    digest: str
    text: str = ""
    created: float = 0
    pixels: str = ""
    image: bool = False
    pinned: bool = False


def import_previous(root: Path, target: Path) -> bool:
    """Stage a verified copy. Never mutate a previous build's files or merge into a live profile."""
    if target == root or target.exists():
        return True
    for name in ("shelf.json", "shelf.json.bak"):
        try:
            data = json.loads((root / name).read_bytes())
            if data["version"] != 1 or not ("mtime_ns" in data or "mtime" in data):
                continue
            items = []
            with tempfile.TemporaryDirectory(dir=root) as scratch:
                stage = Path(scratch) / "profile"
                Settings.load(root / "preferences.json").save(
                    stage / "preferences.json"
                )
                for row in data["items"][:10]:
                    uid, filename = row.get("uid") or row["id"], row["name"]
                    if (
                        not re.fullmatch("[0-9a-f]{32}", uid)
                        or not filename
                        or Path(filename).name != filename
                        or ":" in filename
                        or filename in (".", "..")
                    ):
                        raise ValueError
                    text = row.get("text", "")
                    digest = row["digest"]
                    if text:
                        if (
                            not isinstance(text, str)
                            or hashlib.sha256(text.encode()).hexdigest() != digest
                        ):
                            raise ValueError
                    else:
                        folder = root / "shelf-cache" / uid
                        source = folder / filename
                        if not source.is_file():
                            source = (
                                folder / ("data" if "uid" in row else "file") / filename
                            )
                        if (
                            not source.resolve().is_relative_to(root.resolve())
                            or source.stat().st_size > LIMIT
                        ):
                            raise ValueError
                        dest = stage / "shelf-cache" / uid / "data" / filename
                        dest.parent.mkdir(parents=True)
                        shutil.copyfile(source, dest)
                        with dest.open("rb") as f:
                            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                                raise ValueError
                        image = (
                            QImage(str(dest))
                            if dest.suffix.lower()
                            in (".png", ".jpg", ".jpeg", ".webp", ".bmp")
                            else QImage()
                        )
                        if not image.isNull():
                            image.scaledToWidth(256).save(
                                str(dest.parent.parent / "thumb.png")
                            )
                    items.append(
                        Item(
                            uid,
                            filename,
                            digest,
                            text,
                            float(row["created"]),
                            row.get("pixels", ""),
                            bool(row.get("image", row.get("clipboard"))),
                        )
                    )
                payload = json.dumps(
                    dict(
                        version=1,
                        mtime=int(data.get("mtime", data.get("mtime_ns", 0))),
                        items=[asdict(i) for i in items],
                    )
                ).encode()
                atomic(stage / "shelf.json", payload)
                atomic(stage / "shelf.json.bak", payload)
                stage.rename(target)
                return True
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            continue
    return not (root / "shelf.json").exists()


class Shelf(QObject):
    changed = Signal()
    failed = Signal()

    def __init__(
        self, root: Path, watch: bool = False, *, capacity: int = 10, pinned_only: bool = False
    ) -> None:
        super().__init__()
        self.capacity = capacity
        self.pinned_only = pinned_only
        self.base = root / "shelf-cache"
        self.base.mkdir(parents=True, exist_ok=True)
        self.index = root / "shelf.json"
        self.backup = root / "shelf.json.bak"
        self.items: tuple[Item, ...] = ()
        self.mark = 0
        self.lock = RLock()
        self.pool = ThreadPoolExecutor(1)
        self.closed = False
        for path in (self.index, self.backup):
            try:
                data = json.loads(path.read_bytes())
                if data["version"] != 1:
                    continue
                items = [Item(**v) for v in data["items"]]
                if not all(
                    re.fullmatch("[a-f0-9]{32}", i.uid)
                    and Path(i.name).name == i.name
                    and ":" not in i.name
                    and i.name not in ("", ".", "..")
                    and isinstance(i.text, str)
                    and isinstance(i.created, (int, float))
                    for i in items
                ):
                    continue
                self.mark = int(data["mtime"])
                self.items = tuple(
                    i for i in items
                    if (not self.pinned_only or i.pinned) and (i.text or self.file(i).is_file())
                )[:self.capacity]
                break
            except (ValueError, KeyError, OSError, TypeError):
                continue
        if self.items or self.pinned_only:
            self.cleanup()
        self.watcher = QFileSystemWatcher(self)
        self.delay = QTimer(self, interval=350, singleShot=True)
        self.delay.timeout.connect(self.scan)
        self.watcher.directoryChanged.connect(lambda _: self.delay.start())
        self.poll = QTimer(self, interval=800)
        self.sequence = ct.windll.user32.GetClipboardSequenceNumber()
        self.poll.timeout.connect(self.clipboard)
        self.refresh = QTimer(self, interval=60000)
        self.refresh.timeout.connect(self.scan)
        if watch:
            self.poll.start()
            self.refresh.start()
            self.scan()

    def file(self, item: Item) -> Path:
        return self.base / item.uid / "data" / item.name

    def preview(self, item: Item) -> Path:
        return self.base / item.uid / "thumb.png"

    def cleanup(self) -> None:
        keep = {i.uid for i in self.items}
        for folder in self.base.iterdir():
            if folder.name not in keep and re.fullmatch("[0-9a-f]{32}", folder.name):
                shutil.rmtree(folder, ignore_errors=True)

    def commit(self, items: tuple[Item, ...]) -> None:
        with self.lock:
            incoming = tuple(sorted(items, key=lambda item: not item.pinned))[:self.capacity]
            persisted = [i for i in incoming if not self.pinned_only or i.pinned]
            data = json.dumps(
                {
                    "version": 1,
                    "mtime": self.mark,
                    "items": [asdict(i) for i in persisted],
                }
            ).encode()
            atomic(self.index, data)
            self.items = incoming
            try:
                atomic(self.backup, data)
            finally:
                self.cleanup()
                self.changed.emit()

    def submit(self, job: Callable[..., Any], *args: Any) -> None:
        def run() -> None:
            try:
                job(*args)
            except Exception:
                self.failed.emit()

        if not self.closed:
            self.pool.submit(run)

    def remove(self, uid: str) -> None:
        with self.lock:
            self.commit(tuple(i for i in self.items if i.uid != uid))

    def toggle_pin(self, uid: str) -> None:
        with self.lock:
            self.commit(tuple(replace(i, pinned=not i.pinned) if i.uid == uid else i for i in self.items))

    def ingest(self, src: Path | QImage | str) -> None:
        with self.lock:
            now = time.time()
            uid = uuid4().hex
            img = QImage()
            text = ""
            temp = self.base / uid / "part.png"
            temp.parent.mkdir()
            try:
                if isinstance(src, str):
                    text = safe(src)
                    if not text:
                        return
                    name = S["Text"]
                    digest = hashlib.sha256(text.encode()).hexdigest()
                else:
                    if isinstance(src, Path):
                        name = src.name
                        if not src.is_file() or not 0 < src.stat().st_size <= LIMIT:
                            raise ValueError
                        if time.time() - src.stat().st_mtime < 1:
                            size = src.stat().st_size
                            for _ in range(10):
                                time.sleep(0.5)
                                new = src.stat().st_size
                                if size == new:
                                    break
                                size = new
                            else:
                                raise TimeoutError
                        if src.stat().st_size > LIMIT:
                            raise ValueError
                        shutil.copyfile(src, temp)
                        img = QImage(str(temp))
                    else:
                        name = S["Clipboardpng"]
                        img = src
                        if not img.save(str(temp)):
                            raise ValueError
                    if temp.stat().st_size > LIMIT:
                        raise ValueError
                    with temp.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                pixels = ""
                if not img.isNull():
                    rgb = img.convertToFormat(QImage.Format.Format_RGBA8888)
                    pixels = hashlib.sha256(bytes(rgb.constBits())).hexdigest()
                duplicate = next(
                    (
                        v
                        for n, v in enumerate(self.items)
                        if (n == 0 or now - v.created < 5)
                        and (v.digest == digest or pixels and pixels == v.pixels)
                    ),
                    None,
                )
                if duplicate and not (isinstance(src, Path) and duplicate.image):
                    return
                item = Item(
                    uid, name, digest, text, now, pixels, isinstance(src, QImage), bool(duplicate and duplicate.pinned)
                )
                if not text:
                    dest = self.file(item)
                    dest.parent.mkdir()
                    temp.replace(dest)
                    if not img.isNull():
                        img.scaled(
                            256,
                            256,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        ).save(str(self.preview(item)))
                self.commit((item, *(v for v in self.items if v != duplicate)))
            finally:
                self.cleanup()

    def catch(self, paths: set[Path]) -> None:
        with self.lock:
            start = time.time_ns()
            after = self.mark or start - 86400 * 10**9
            pending = []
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
            for stamp, path in pending if self.mark else pending[-10:]:
                try:
                    self.ingest(path)
                except (OSError, ValueError, TimeoutError):
                    self.failed.emit()
            if pending or not self.mark:
                self.mark = pending[-1][0] if pending else start
                self.commit(self.items)

    def scan(self) -> None:
        if self.closed:
            return
        dirs = folders()
        current = set(self.watcher.directories())
        for path in dirs:
            if str(path) not in current:
                self.watcher.addPath(str(path))
        self.submit(self.catch, dirs)

    def accept(self, data: QMimeData, clipboard: bool = False) -> bool:
        if private(data):
            return False
        files = [Path(u.toLocalFile()) for u in data.urls() if u.isLocalFile()]
        if files:
            for path in files:
                self.submit(self.ingest, path)
            return True
        if data.hasImage():
            img = data.imageData()
            if isinstance(img, QPixmap):
                img = img.toImage()
            if isinstance(img, QImage):
                self.submit(self.ingest, img.copy())
                return True
        if clipboard and data.hasText():
            self.submit(self.ingest, data.text())
            return True
        return False

    def clipboard(self) -> None:
        seq = ct.windll.user32.GetClipboardSequenceNumber()
        if self.sequence == seq:
            return
        self.sequence = seq
        if private_native():
            return
        data = QApplication.clipboard().mimeData()
        if data and seq == ct.windll.user32.GetClipboardSequenceNumber():
            self.accept(data, True)

    def transfer(self, uid: str, owner: QWidget, mode: str) -> None:
        item = next((v for v in self.items if v.uid == uid), None)
        if not item:
            return
        mime = QMimeData()
        mime.setData(OWN, b"1")
        if item.text:
            mime.setText(item.text)
            link = QUrl(item.text)
            if link.scheme() in ("https", "http") and link.host() and not any(ch.isspace() for ch in item.text):
                mime.setUrls([link])
        else:
            url = QUrl.fromLocalFile(str(self.file(item)))
            if mode == "open":
                if self.file(item).suffix.lower().rstrip(" .") in {
                    ".hta",
                    ".url",
                    ".scf",
                    ".wsh",
                    ".wsf",
                    ".jse",
                    ".vbe",
                    ".reg",
                    ".cpl",
                    ".msc",
                    ".pif",
                    ".msp",
                    ".msix",
                    ".application",
                    ".jar",
                    ".exe",
                    ".bat",
                    ".cmd",
                    ".ps1",
                    ".lnk",
                    ".vbs",
                    ".js",
                    ".scr",
                    ".com",
                    ".msi",
                }:
                    self.failed.emit()
                    return
                QDesktopServices.openUrl(url)
                return
            image = QImage(str(self.file(item))) if item.pixels else QImage()
            if not image.isNull():
                mime.setImageData(image)
            if mode == "drag" or image.isNull():
                mime.setUrls([url])
        if mode == "drag":
            drag = QDrag(owner)
            drag.setMimeData(mime)
            drag.exec(Qt.DropAction.CopyAction)
        else:
            QApplication.clipboard().setMimeData(mime)

    def flush(self) -> None:
        with self.lock:
            self.commit(self.items)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        for timer in [self.poll, self.refresh, self.delay]:
            timer.stop()
        if self.watcher.directories():
            self.watcher.removePaths(self.watcher.directories())
        self.pool.shutdown(wait=True)
        if self.pinned_only:
            self.commit(tuple(i for i in self.items if i.pinned))
        else:
            self.flush()
