"""Orchestrator for sampling metrics, retaining history, and firing alerts."""

from __future__ import annotations

from collections import deque
from typing import Callable, Optional

from .alerts import Alert, AlertEngine, AlertHandler, AlertRule, Severity
from .collector import SystemSnapshot, collect_snapshot


def default_rules(
    cpu_warn: float = 85.0,
    mem_warn: float = 85.0,
    disk_warn: float = 90.0,
) -> list[AlertRule]:
    """Return sensible default system health alert rules."""
    return [
        AlertRule(
            name="high_cpu_load",
            metric="cpu_load_ratio",
            threshold=cpu_warn,
            severity=Severity.WARNING,
            message="1-min load relative to CPU count is high.",
        ),
        AlertRule(
            name="high_memory_usage",
            metric="memory_percent",
            threshold=mem_warn,
            severity=Severity.WARNING,
            message="Host memory utilization is high.",
        ),
        AlertRule(
            name="high_disk_usage",
            metric="disk_percent",
            threshold=disk_warn,
            severity=Severity.CRITICAL,
            message="Root filesystem disk usage is critically high.",
        ),
    ]


class SystemMonitor:
    """Monitors host snapshots over time and triggers alert rules."""

    def __init__(
        self,
        rules: Optional[list[AlertRule]] = None,
        handlers: Optional[list[AlertHandler]] = None,
        history_size: int = 120,
        collector: Callable[[], SystemSnapshot] = collect_snapshot,
    ) -> None:
        self.engine = AlertEngine(
            rules=rules if rules is not None else default_rules(),
            handlers=handlers,
        )
        self.history: deque[SystemSnapshot] = deque(maxlen=history_size)
        self.collector = collector

    def check_once(self) -> tuple[SystemSnapshot, list[Alert]]:
        """Collect one snapshot, append to history, and evaluate alert rules."""
        snapshot = self.collector()
        self.history.append(snapshot)
        alerts = self.engine.evaluate(snapshot)
        return snapshot, alerts

    def summary(self) -> dict[str, float]:
        """Compute average metrics across the retained snapshot history."""
        if not self.history:
            return {}
        count = len(self.history)
        return {
            "samples": float(count),
            "avg_cpu_load_ratio": round(
                sum(s.cpu_load_ratio for s in self.history) / count, 2
            ),
            "avg_memory_percent": round(
                sum(s.memory_percent for s in self.history) / count, 2
            ),
            "avg_disk_percent": round(
                sum(s.disk_percent for s in self.history) / count, 2
            ),
        }
