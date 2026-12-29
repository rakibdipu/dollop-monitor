"""Command-line interface for DollopMonitor."""

from __future__ import annotations

import argparse
import json
import time
from typing import Optional

from .monitor import SystemMonitor, default_rules


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dollop-monitor",
        description="Collect system resource metrics and evaluate alert rules.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output snapshots and alerts as JSON.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=1,
        help="Number of samples to collect (default: 1).",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Seconds between samples when --samples > 1 (default: 2.0).",
    )
    parser.add_argument("--cpu-warn", type=float, default=85.0)
    parser.add_argument("--mem-warn", type=float, default=85.0)
    parser.add_argument("--disk-warn", type=float, default=90.0)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    rules = default_rules(
        cpu_warn=args.cpu_warn,
        mem_warn=args.mem_warn,
        disk_warn=args.disk_warn,
    )
    monitor = SystemMonitor(rules=rules)

    for idx in range(max(1, args.samples)):
        snapshot, alerts = monitor.check_once()
        if args.json:
            payload = {
                "snapshot": snapshot.to_dict(),
                "alerts": [a.format_line() for a in alerts],
            }
            print(json.dumps(payload))
        else:
            print(
                f"CPU load: {snapshot.cpu_load_ratio:5.1f}% "
                f"(loadavg {snapshot.load_1m}/{snapshot.load_5m}/{snapshot.load_15m}) | "
                f"MEM: {snapshot.memory_percent:5.1f}% "
                f"({snapshot.memory_used_mb:.0f}/{snapshot.memory_total_mb:.0f} MB) | "
                f"DISK: {snapshot.disk_percent:5.1f}% "
                f"({snapshot.disk_used_gb:.1f}/{snapshot.disk_total_gb:.1f} GB)"
            )
            for alert in alerts:
                print(f"  -> {alert.format_line()}")
        if idx + 1 < args.samples:
            time.sleep(max(0.0, args.interval))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
