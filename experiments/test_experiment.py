"""Offline safeguards for the study. Never open a real ledger or read a key."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import memory_cycle as cycle
from report import report


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name) / "offline-test"
        self.folder.mkdir()

    def meter(self, limit=1000):
        cycle.serve.put(self.folder / "cloud-usage.json", dict(limit=limit, schools={}))
        with patch.object(cycle.ExperimentMeter, "credential", return_value="unused"):
            return cycle.ExperimentMeter(self.folder, ["off", "on", "probe"])

    def test_concurrent_reservations_and_stop(self):
        meter = self.meter()

        def reserve(key):
            try:
                meter.adjust(key, held=cycle.CAP // 2 + 1, requests=1)
                return True
            except RuntimeError:
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(reserve, ["off", "on"])), 1)
        self.assertEqual(meter.info("off")["held"], cycle.CAP // 2 + 1)
        with patch.object(meter, "ask", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                meter.request("on", "", {}, {})
        self.assertTrue(meter.stopped.is_set())
        with self.assertRaises(RuntimeError):
            meter.adjust("probe", held=1, requests=1)

    def test_shared_limit_and_request_limit(self):
        meter = self.meter(limit=1)
        with self.assertRaises(RuntimeError):
            meter.adjust("on", held=10001, requests=1)
        meter.adjust("off", held=1, requests=cycle.MAX_REQUESTS)
        with self.assertRaises(RuntimeError):
            meter.adjust("probe", held=1, requests=1)
        self.assertEqual(meter.limit, 1)

    def test_rehearsal_replay_and_tampering(self):
        with patch.object(cycle.cloud.Meter, "credential", side_effect=AssertionError), \
                patch.object(cycle.g, "ask_gemma", side_effect=AssertionError), \
                redirect_stdout(io.StringIO()):
            cycle.experiment(self.folder)
            results = report(self.folder)
            self.assertEqual(results["on"]["actions"], results["off"]["actions"])
            self.assertGreater(results["on"]["counts"]["with_prior_day"], 0)
            self.assertEqual(results["off"]["archive"], 0)
            self.assertEqual(len(results["probes"]), 4)
            self.assertNotIn("usage", results)
            trace = self.folder / "on.jsonl"
            rows = trace.read_text(encoding="utf8").splitlines()
            first = json.loads(rows[0])
            first["recall"] = ["invented"]
            rows[0] = json.dumps(first)
            trace.write_text("\n".join(rows), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "recall mismatch"):
                report(self.folder)
