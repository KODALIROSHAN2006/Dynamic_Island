"""Cross-platform CPU and RAM hardware telemetry sampling and rolling gauge history."""

from __future__ import annotations

import ctypes as ct
import os
from collections import deque
from pathlib import Path

from ..core import theme as t
from ..core.models import SystemStats


def gauge_color(percent: float, accent: str = t.BLUE) -> str:
    """Select hardware gauge stroke color by load threshold (hot >= 90%, amber >= 75%, accent otherwise)."""
    if percent >= 90.0:
        return t.DANGER
    if percent >= 75.0:
        return t.AMBER
    return accent


def read_memory_usage() -> tuple[float, float, float]:
    """Return (ram_percent, used_gb, total_gb) via Windows API or POSIX /proc/meminfo."""
    if hasattr(ct, "windll"):
        class MemoryStatusEx(ct.Structure):
            _fields_ = [
                ("dwLength", ct.c_uint32),
                ("dwMemoryLoad", ct.c_uint32),
                ("ullTotalPhys", ct.c_uint64),
                ("ullAvailPhys", ct.c_uint64),
                ("ullTotalPageFile", ct.c_uint64),
                ("ullAvailPageFile", ct.c_uint64),
                ("ullTotalVirtual", ct.c_uint64),
                ("ullAvailVirtual", ct.c_uint64),
                ("ullAvailExtendedVirtual", ct.c_uint64),
            ]

        stat = MemoryStatusEx()
        stat.dwLength = ct.sizeof(MemoryStatusEx)
        if ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(stat)):
            total_gb = stat.ullTotalPhys / float(1 << 30)
            used_gb = max(0.0, (stat.ullTotalPhys - stat.ullAvailPhys) / float(1 << 30))
            pct = float(stat.dwMemoryLoad)
            return pct, used_gb, total_gb

    meminfo = Path("/proc/meminfo")
    if meminfo.exists():
        values_kb: dict[str, int] = {}
        try:
            for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                parts = line.split(":")
                if len(parts) == 2:
                    num = parts[1].strip().split()[0]
                    if num.isdigit():
                        values_kb[parts[0]] = int(num)
            total_kb = values_kb.get("MemTotal", 0)
            avail_kb = values_kb.get("MemAvailable", values_kb.get("MemFree", 0))
            if total_kb > 0:
                used_kb = max(0, total_kb - avail_kb)
                pct = min(100.0, max(0.0, (used_kb / total_kb) * 100.0))
                return pct, used_kb / (1024.0 * 1024.0), total_kb / (1024.0 * 1024.0)
        except OSError:
            pass
    return 0.0, 0.0, 0.0


def _read_cpu_times() -> tuple[int, int] | None:
    """Return raw cumulative (idle, total) ticks via Windows GetSystemTimes or /proc/stat."""
    if hasattr(ct, "windll"):
        class FileTime(ct.Structure):
            _fields_ = [("dwLowDateTime", ct.c_uint32), ("dwHighDateTime", ct.c_uint32)]

        def to_int(ft: FileTime) -> int:
            return int((ft.dwHighDateTime << 32) | ft.dwLowDateTime)

        idle, kernel, user = FileTime(), FileTime(), FileTime()
        if ct.windll.kernel32.GetSystemTimes(
            ct.byref(idle), ct.byref(kernel), ct.byref(user)
        ):
            i_val = to_int(idle)
            k_val = to_int(kernel)
            u_val = to_int(user)
            return i_val, k_val + u_val

    proc_stat = Path("/proc/stat")
    if proc_stat.exists():
        try:
            first = proc_stat.read_text(encoding="utf-8", errors="ignore").splitlines()[0]
            if first.startswith("cpu "):
                nums = [int(tok) for tok in first.split()[1:] if tok.isdigit()]
                if len(nums) >= 4:
                    idle_ticks = nums[3] + (nums[4] if len(nums) > 4 else 0)
                    return idle_ticks, sum(nums)
        except (OSError, IndexError, ValueError):
            pass
    return None


class ResourceMonitor:
    """Stateful CPU/RAM sampler maintaining bounded rolling gauge history."""

    def __init__(self, max_points: int = 24) -> None:
        self.max_points = max(4, max_points)
        self._last_cpu_ticks: tuple[int, int] | None = None
        self._cpu_hist: deque[float] = deque(maxlen=self.max_points)
        self._ram_hist: deque[float] = deque(maxlen=self.max_points)

    def _sample_cpu_percent(self) -> float:
        ticks = _read_cpu_times()
        if ticks is None:
            return 0.0
        idle, total = ticks
        if self._last_cpu_ticks is None:
            self._last_cpu_ticks = ticks
            return 0.0
        prev_idle, prev_total = self._last_cpu_ticks
        self._last_cpu_ticks = ticks
        d_total = total - prev_total
        d_idle = idle - prev_idle
        if d_total <= 0:
            return self._cpu_hist[-1] if self._cpu_hist else 0.0
        busy = max(0.0, min(100.0, (1.0 - (d_idle / d_total)) * 100.0))
        return round(busy, 1)

    def push_sample(
        self,
        cpu_percent: float,
        ram_percent: float,
        ram_used_gb: float,
        ram_total_gb: float,
        cpu_cores: int | None = None,
    ) -> SystemStats:
        cpu_clamped = round(max(0.0, min(100.0, cpu_percent)), 1)
        ram_clamped = round(max(0.0, min(100.0, ram_percent)), 1)
        self._cpu_hist.append(cpu_clamped)
        self._ram_hist.append(ram_clamped)
        return SystemStats(
            cpu_percent=cpu_clamped,
            ram_percent=ram_clamped,
            ram_used_gb=round(max(0.0, ram_used_gb), 2),
            ram_total_gb=round(max(0.0, ram_total_gb), 2),
            cpu_cores=cpu_cores or (os.cpu_count() or 1),
            history_cpu=tuple(self._cpu_hist),
            history_ram=tuple(self._ram_hist),
        )

    def read(self) -> SystemStats:
        cpu = self._sample_cpu_percent()
        ram_pct, used_gb, total_gb = read_memory_usage()
        return self.push_sample(cpu, ram_pct, used_gb, total_gb, os.cpu_count() or 1)
