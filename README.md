<p align="center">
  <img src="assets/banner.jpg" alt="DollopMonitor Banner" width="100%">
</p>

<h1 align="center">DollopMonitor</h1>

<p align="center">
  <strong>Lightweight, zero-dependency Python system monitoring &amp; threshold alerting engine.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/Dependencies-Zero-0EA5E9" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/Tests-5%2F5%20passing-10B981" alt="Tests Passing">
  <img src="https://img.shields.io/badge/License-MIT-F59E0B" alt="MIT License">
</p>

---

## Overview

**DollopMonitor** collects live host telemetry (CPU load, memory, disk usage, and uptime) using only the Python standard library and evaluates configurable alert rules with cooldown deduplication — ideal for edge devices, homelab servers, IoT nodes, and lightweight CI/CD health checks.

## Architecture

```mermaid
flowchart LR
    C["collect_snapshot()\nCPU / Mem / Disk / Uptime"] --> H["History Ring Buffer\n(deque maxlen)"]
    C --> E["AlertEngine\nThreshold Rules + Cooldown"]
    E --> O["Alert Handlers\n(logs / callbacks / JSON)"]
```

## Features

- **Real-Time Metrics Collector**: reads CPU load averages (`os.getloadavg`), memory stats (`/proc/meminfo` on Linux with safe fallback), disk usage (`shutil.disk_usage`), and uptime (`/proc/uptime`).
- **Flexible Alert Rules**: supports `gt`, `gte`, `lt`, and `lte` operators across `INFO`, `WARNING`, and `CRITICAL` severities.
- **Cooldown Deduplication**: prevents alert storms by suppressing repeated notifications within `cooldown_seconds`.
- **Custom Handler Hooks**: plug in any callable (Slack/Telegram webhook, file logger, MQTT publisher).
- **Rolling History & Summary**: retains the latest $N$ snapshots in a bounded `deque` and computes averages.
- **CLI Output Modes**: human-readable terminal status or newline-delimited JSON (`--json`).

## Project Structure

```text
dollop-monitor/
├── assets/
│   └── banner.jpg              # Hero banner
├── src/
│   └── dollop_monitor/
│       ├── __init__.py         # Public API exports
│       ├── collector.py        # SystemSnapshot & stdlib host collectors
│       ├── alerts.py           # AlertRule, Alert, Severity, AlertEngine
│       ├── monitor.py          # SystemMonitor orchestrator & default_rules
│       └── cli.py              # CLI runner (--json, --samples, --interval)
├── tests/
│   └── test_dollop_monitor.py  # 5 unit tests
├── pyproject.toml
└── README.md
```

## Installation

```bash
git clone https://github.com/rakibdipu/dollop-monitor.git
cd dollop-monitor
pip install -e .
```

## Quick Start

### Python API

```python
from dollop_monitor import SystemMonitor, default_rules

def notify(alert):
    print("NOTIFY ->", alert.format_line())

monitor = SystemMonitor(
    rules=default_rules(cpu_warn=80.0, mem_warn=85.0, disk_warn=90.0),
    handlers=[notify],
)
snapshot, alerts = monitor.check_once()
print(snapshot.to_dict())
print("Summary:", monitor.summary())
```

### Command Line

```bash
# Single human-readable check
dollop-monitor --samples 1

# Stream 5 JSON snapshots every 2 seconds
dollop-monitor --json --samples 5 --interval 2 --mem-warn 80
```

*(Without installing, run with `PYTHONPATH=src python3 -m dollop_monitor.cli ...`)*

## API Reference

| Symbol | Purpose |
|---|---|
| `collect_snapshot(disk_path="/")` | Captures a point-in-time `SystemSnapshot`. |
| `AlertRule` | Defines `name`, `metric`, `threshold`, `comparison`, `severity`, `cooldown_seconds`. |
| `AlertEngine` | Evaluates rules against snapshots and dispatches emitted `Alert` events. |
| `SystemMonitor` | Orchestrates collection, rolling history (`summary()`), and alerting. |
| `default_rules(...)` | Ready-to-use CPU, memory, and disk threshold rules. |

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT License
