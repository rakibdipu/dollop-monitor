"""System metrics collector using only the Python standard library."""

from __future__ import annotations

import os
import shutil
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class SystemSnapshot:
    """Point-in-time host resource metrics."""

    timestamp: float
    cpu_count: int
    load_1m: float
    load_5m: float
    load_15m: float
    cpu_load_ratio: float
    memory_total_mb: float
    memory_used_mb: float
    memory_percent: float
    disk_total_gb: float
    disk_used_gb: float
    disk_percent: float
    uptime_seconds: Optional[float] = None

    def to_dict(self) -> dict[str, Optional[float]]:
        """Serialize snapshot to a plain dictionary."""
        return asdict(self)

    def metric(self, name: str) -> float:
        """Retrieve a numeric metric by name for rule evaluation."""
        val = getattr(self, name, None)
        if val is None or not isinstance(val, (int, float)):
            raise KeyError(f"Unknown or non-numeric metric: {name!r}")
        return float(val)


def _read_linux_meminfo(path: Path = Path("/proc/meminfo")) -> tuple[float, float, float]:
    """Return `(total_mb, used_mb, used_percent)` from `/proc/meminfo`."""
    if not path.is_file():
        return 0.0, 0.0, 0.0

    values: dict[str, int] = {}
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            key = parts[0][:-1]
            try:
                values[key] = int(parts[1])  # kB
            except ValueError:
                continue

    total_kb = values.get("MemTotal", 0)
    avail_kb = values.get("MemAvailable", values.get("MemFree", 0))
    if total_kb <= 0:
        return 0.0, 0.0, 0.0
    used_kb = max(0, total_kb - avail_kb)
    total_mb = round(total_kb / 1024.0, 2)
    used_mb = round(used_kb / 1024.0, 2)
    pct = round((used_kb / total_kb) * 100.0, 2)
    return total_mb, used_mb, pct


def _read_linux_uptime(path: Path = Path("/proc/uptime")) -> Optional[float]:
    """Return host uptime in seconds on Linux, or None if unavailable."""
    if not path.is_file():
        return None
    try:
        raw = path.read_text(encoding="utf-8").split()[0]
        return round(float(raw), 2)
    except (OSError, ValueError, IndexError):
        return None


def collect_snapshot(disk_path: str = "/") -> SystemSnapshot:
    """Collect a real-time `SystemSnapshot` for the current host."""
    cpu_count = os.cpu_count() or 1
    try:
        load_1m, load_5m, load_15m = os.getloadavg()
    except (AttributeError, OSError):
        load_1m = load_5m = load_15m = 0.0

    cpu_load_ratio = round((load_1m / cpu_count) * 100.0, 2)
    mem_total, mem_used, mem_pct = _read_linux_meminfo()

    usage = shutil.disk_usage(disk_path)
    disk_total_gb = round(usage.total / (1024**3), 2)
    disk_used_gb = round(usage.used / (1024**3), 2)
    disk_pct = round((usage.used / usage.total) * 100.0, 2) if usage.total else 0.0

    return SystemSnapshot(
        timestamp=time.time(),
        cpu_count=cpu_count,
        load_1m=round(load_1m, 3),
        load_5m=round(load_5m, 3),
        load_15m=round(load_15m, 3),
        cpu_load_ratio=cpu_load_ratio,
        memory_total_mb=mem_total,
        memory_used_mb=mem_used,
        memory_percent=mem_pct,
        disk_total_gb=disk_total_gb,
        disk_used_gb=disk_used_gb,
        disk_percent=disk_pct,
        uptime_seconds=_read_linux_uptime(),
    )
