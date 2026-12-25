import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from retrycontourkit import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"
GOOD = json.loads((ROOT / "clean.json").read_text(encoding="utf-8"))
BAD = json.loads((ROOT / "flagged.json").read_text(encoding="utf-8"))


class AcceptanceTest(unittest.TestCase):
    def test_positive(self):
        self.assertTrue(analyze(GOOD, ROOT)["ok"])

    def test_negative(self):
        self.assertFalse(analyze(BAD, ROOT)["ok"])

    def test_deterministic(self):
        self.assertEqual(analyze(GOOD, ROOT), analyze(GOOD, ROOT))

    def test_cli_positive_negative(self):
        for name, code in [("clean", 0), ("flagged", 1)]:
            with self.subTest(name=name):
                p = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "retrycontourkit",
                        str(ROOT / (name + ".json")),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout), analyze(GOOD if code == 0 else BAD, ROOT))

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"x":1,"x":2}', encoding="utf-8")
            r = subprocess.run(
                [sys.executable, "-m", "retrycontourkit", str(p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertIn("duplicate JSON key", r.stderr)

    def test_bound(self):
        self.assertAlmostEqual(analyze(GOOD, ROOT)["summary"]["worst_case_seconds"], 9.6)

    def test_both_flags(self):
        self.assertEqual(
            analyze(BAD, ROOT)["details"]["flags"], ["deadline_exceeded", "non_idempotent_retry"]
        )

    def test_one_attempt(self):
        x = dict(GOOD, attempts=1, idempotent=False, deadline_seconds=2)
        self.assertTrue(analyze(x, ROOT)["ok"])

    def test_capped_backoff(self):
        r = analyze(
            dict(
                GOOD,
                attempts=5,
                initial_delay=2,
                max_delay=3,
                jitter_fraction=0,
                deadline_seconds=30,
            ),
            ROOT,
        )
        self.assertEqual(
            [x["wait_upper_seconds"] for x in r["details"]["timeline"]], [0, 2, 3, 3, 3]
        )
