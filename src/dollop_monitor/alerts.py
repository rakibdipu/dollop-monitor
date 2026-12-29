"""Threshold-based alerting rules with cooldown deduplication."""

from __future__ import annotations

import operator
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from .collector import SystemSnapshot

_OPS: dict[str, Callable[[float, float], bool]] = {
    "gt": operator.gt,
    "gte": operator.ge,
    "lt": operator.lt,
    "lte": operator.le,
}


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass(frozen=True)
class AlertRule:
    """Rule describing when a metric value should trigger an alert."""

    name: str
    metric: str
    threshold: float
    comparison: str = "gte"
    severity: Severity = Severity.WARNING
    cooldown_seconds: float = 60.0
    message: str = ""

    def __post_init__(self) -> None:
        if self.comparison not in _OPS:
            valid = ", ".join(sorted(_OPS))
            raise ValueError(
                f"Invalid comparison {self.comparison!r}. Choose one of: {valid}"
            )

    def is_triggered(self, value: float) -> bool:
        """Return True when `value` violates this rule's threshold."""
        return _OPS[self.comparison](value, self.threshold)


@dataclass(frozen=True)
class Alert:
    """Emitted alert event."""

    rule_name: str
    metric: str
    value: float
    threshold: float
    severity: Severity
    timestamp: float
    message: str

    def format_line(self) -> str:
        """Render alert as a concise human-readable log line."""
        return (
            f"[{self.severity.value.upper()}] {self.rule_name}: "
            f"{self.metric}={self.value:.2f} (threshold {self.threshold:.2f}) "
            f"{self.message}".rstrip()
        )


AlertHandler = Callable[[Alert], None]


class AlertEngine:
    """Evaluates `AlertRule` definitions against snapshots with cooldowns."""

    def __init__(
        self,
        rules: Optional[list[AlertRule]] = None,
        handlers: Optional[list[AlertHandler]] = None,
    ) -> None:
        self.rules: list[AlertRule] = list(rules or [])
        self.handlers: list[AlertHandler] = list(handlers or [])
        self._last_fired: dict[str, float] = {}

    def add_rule(self, rule: AlertRule) -> None:
        self.rules.append(rule)

    def add_handler(self, handler: AlertHandler) -> None:
        self.handlers.append(handler)

    def evaluate(self, snapshot: SystemSnapshot) -> list[Alert]:
        """Evaluate all rules against `snapshot` and dispatch newly fired alerts."""
        fired: list[Alert] = []
        now = snapshot.timestamp
        for rule in self.rules:
            value = snapshot.metric(rule.metric)
            if not rule.is_triggered(value):
                continue
            last_ts = self._last_fired.get(rule.name)
            if last_ts is not None and (now - last_ts) < rule.cooldown_seconds:
                continue

            self._last_fired[rule.name] = now
            alert = Alert(
                rule_name=rule.name,
                metric=rule.metric,
                value=value,
                threshold=rule.threshold,
                severity=rule.severity,
                timestamp=now,
                message=rule.message,
            )
            fired.append(alert)
            for handler in self.handlers:
                handler(alert)
        return fired
