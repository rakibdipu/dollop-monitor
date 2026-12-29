import io
import json
import unittest
from contextlib import redirect_stdout

from dollop_monitor import (
    AlertEngine,
    AlertRule,
    Severity,
    SystemMonitor,
    SystemSnapshot,
    collect_snapshot,
)
from dollop_monitor.cli import main as cli_main


def _make_snapshot(
    ts: float = 100.0,
    cpu: float = 20.0,
    mem: float = 40.0,
    disk: float = 50.0,
) -> SystemSnapshot:
    return SystemSnapshot(
        timestamp=ts,
        cpu_count=4,
        load_1m=0.8,
        load_5m=0.7,
        load_15m=0.6,
        cpu_load_ratio=cpu,
        memory_total_mb=16384.0,
        memory_used_mb=16384.0 * mem / 100.0,
        memory_percent=mem,
        disk_total_gb=500.0,
        disk_used_gb=500.0 * disk / 100.0,
        disk_percent=disk,
        uptime_seconds=3600.0,
    )


class TestCollector(unittest.TestCase):
    def test_collect_snapshot_real(self) -> None:
        snap = collect_snapshot("/")
        self.assertGreaterEqual(snap.cpu_count, 1)
        self.assertGreater(snap.disk_total_gb, 0.0)
        self.assertIn("memory_percent", snap.to_dict())


class TestAlerts(unittest.TestCase):
    def test_threshold_and_cooldown(self) -> None:
        received = []
        rule = AlertRule(
            name="mem_high",
            metric="memory_percent",
            threshold=80.0,
            severity=Severity.CRITICAL,
            cooldown_seconds=30.0,
        )
        engine = AlertEngine(rules=[rule], handlers=[received.append])

        self.assertEqual(engine.evaluate(_make_snapshot(ts=10.0, mem=70.0)), [])
        fired1 = engine.evaluate(_make_snapshot(ts=20.0, mem=85.0))
        self.assertEqual(len(fired1), 1)
        # Within cooldown window -> suppressed.
        self.assertEqual(engine.evaluate(_make_snapshot(ts=40.0, mem=90.0)), [])
        # After cooldown window -> fires again.
        fired2 = engine.evaluate(_make_snapshot(ts=55.0, mem=92.0))
        self.assertEqual(len(fired2), 1)
        self.assertEqual(len(received), 2)

    def test_invalid_comparison(self) -> None:
        with self.assertRaises(ValueError):
            AlertRule(name="bad", metric="memory_percent", threshold=50.0, comparison="eq")


class TestMonitor(unittest.TestCase):
    def test_history_and_summary(self) -> None:
        snaps = iter([
            _make_snapshot(ts=1.0, cpu=10.0, mem=40.0, disk=50.0),
            _make_snapshot(ts=2.0, cpu=30.0, mem=60.0, disk=50.0),
        ])
        monitor = SystemMonitor(collector=lambda: next(snaps))
        monitor.check_once()
        monitor.check_once()
        summary = monitor.summary()
        self.assertEqual(summary["samples"], 2.0)
        self.assertEqual(summary["avg_cpu_load_ratio"], 20.0)
        self.assertEqual(summary["avg_memory_percent"], 50.0)


class TestCLI(unittest.TestCase):
    def test_cli_json_output(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["--json", "--samples", "1"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue().strip())
        self.assertIn("snapshot", payload)
        self.assertIn("alerts", payload)


if __name__ == "__main__":
    unittest.main()
