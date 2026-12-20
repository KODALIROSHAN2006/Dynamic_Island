"""Read Windows video decode activity without capturing frames, URLs or audio."""
from __future__ import annotations

import re
import threading

import psutil

_local = threading.local()
_PID = re.compile(r"^pid_(\d+)_", flags=re.IGNORECASE)


def source_is_decoding_video(pid: int) -> bool:
    try:
        root = psutil.Process(pid)
        pids = {pid, *(p.pid for p in root.children(recursive=True))}
        services = getattr(_local, "services", None)
        if services is None:
            from comtypes.client import CoGetObject

            services = CoGetObject(r"winmgmts:\\.\root\cimv2", dynamic=True)
            _local.services = services
        for row in services.ExecQuery(
            "SELECT Name, UtilizationPercentage FROM "
            "Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
            "WHERE Name LIKE '%engtype_VideoDecode' AND UtilizationPercentage > 0",
            "WQL",
            48,
        ):
            match = _PID.match(str(row.Properties_.Item("Name").Value))
            if match and int(match[1]) in pids and int(row.Properties_.Item("UtilizationPercentage").Value) > 0:
                return True
    except Exception:
        # Some drivers and virtual machines do not expose a decoder counter.
        _local.services = None
    return False
