"""Small, data-only extensions and optional game telemetry."""
import csv
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import psutil

PANELS = ("Shelf", "TimerSet", "StudyHub", "Resources", "Weather", "Settings", "Quick")


def extensions(root: Path) -> tuple[dict[str,Any],dict[int,str]]:
    """Load one skin and an allowlisted set of local panel shortcuts."""
    try:
        path = root / "orbit.json"
        if path.stat().st_size > 16384:
            return {}, {}
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        skin = data.get("skin", {})
        colors = {k: v for k, v in skin.items()
                  if k in ("surface_pill", "surface_card", "text", "second", "accent")
                  and isinstance(v, str) and re.fullmatch("#[a-fA-F0-9]{6}", v)}
        shortcuts = {int(k): v for k, v in data.get("shortcuts", {}).items()
                     if k in "123456789" and len(k) == 1 and v in PANELS}
        return colors, shortcuts
    except (OSError, ValueError, AttributeError, RecursionError):
        return {}, {}


def spring(k: float) -> float:
    if k >= 1:
        return 1.0
    x = max(0.0, k) * 5
    return 1 - math.exp(-x) * (math.cos(x) + math.sin(x))


def frame_rate(path: Path) -> int | None:
    """Median frame interval from an optional single-game PresentMon CSV."""
    import statistics
    if abs(time.time() - path.stat().st_mtime) > 5:
        return None
    with path.open("rb") as f:
        header = next(csv.reader([f.readline(4096).decode("utf-8-sig")]))
        field = "MsBetweenPresents" if "MsBetweenPresents" in header else "FrameTime"
        idx = header.index(field)
        start = f.tell()
        f.seek(max(start, f.seek(0, 2) - 32768))
        if f.tell() > start:
            f.readline(32768)
        rows = csv.reader(f.read(32768).decode().splitlines())
        times = [float(r[idx]) for r in rows if len(r) == len(header) and r[idx]]
    valid = [n for n in times[-90:] if 0 < n < 10000]
    return round(1000 / statistics.median(valid)) if valid else None


def telemetry(root: Path) -> str:
    cpu = round(psutil.cpu_percent())
    gpu = fps = "—"
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
    if exe.is_file():
        try:
            out = subprocess.check_output(
                [str(exe), "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                timeout=1.5, creationflags=subprocess.CREATE_NO_WINDOW, stderr=subprocess.DEVNULL)
            gpu = f"{max(map(int, out.splitlines()))}%"
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    try:
        fps = str(frame_rate(root / "frames.csv") or "") or "—"
    except (OSError, ValueError, csv.Error, StopIteration, OverflowError):
        pass
    return f"CPU  {cpu}%     GPU  {gpu}     FPS  {fps}"
