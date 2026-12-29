"""DollopMonitor: Lightweight zero-dependency system monitoring and alerting engine."""

from .alerts import Alert, AlertEngine, AlertRule, Severity
from .collector import SystemSnapshot, collect_snapshot
from .monitor import SystemMonitor, default_rules

__all__ = [
    "Alert",
    "AlertEngine",
    "AlertRule",
    "Severity",
    "SystemMonitor",
    "SystemSnapshot",
    "collect_snapshot",
    "default_rules",
]
__version__ = "0.1.0"
