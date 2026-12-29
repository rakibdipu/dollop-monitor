<p align="center">
  <img src="assets/banner.jpg" alt="DollopMonitor Banner" width="100%">
</p>

# DollopMonitor

A lightweight, zero-dependency Python system monitoring and alerting engine.

> Upgraded from the original `raisavar/vigilant-dollop` scaffold into a real, tested Python package.

## Features

- **Standard-library metrics collector** (`dollop_monitor.collector`):
  - CPU count, 1/5/15m load averages, and CPU load ratio
  - Memory usage via `/proc/meminfo` (Linux) with safe fallback
  - Disk usage via `shutil.disk_usage` and host uptime
- **Threshold Alerting Engine** (`dollop_monitor.alerts`):
  - `gt`, `gte`, `lt`, `lte` comparison operators
  - Severity levels (`INFO`, `WARNING`, `CRITICAL`)
  - Per-rule cooldown deduplication & custom handler hooks
- **Rolling History & Summary** (`SystemMonitor`): ring-buffer history with average metric summaries.
- **Built-in CLI** (`dollop-monitor`) supporting plain-text and JSON streaming output.

## Quick Usage

### Python API

```python
from dollop_monitor import SystemMonitor, default_rules

monitor = SystemMonitor(rules=default_rules(cpu_warn=80, mem_warn=85, disk_warn=90))
snapshot, alerts = monitor.check_once()
print(snapshot.to_dict())
for alert in alerts:
    print(alert.format_line())
```

### CLI

```bash
PYTHONPATH=src python3 -m dollop_monitor.cli --samples 1
PYTHONPATH=src python3 -m dollop_monitor.cli --json --samples 1
```

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
