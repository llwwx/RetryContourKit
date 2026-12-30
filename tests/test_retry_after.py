"""Regression cases for retry after."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import retrycontourkit as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="retry-after"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class RetryAfterTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("retry-after.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "retry-after.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_server_wait_overrides_cap(self):
        result = check()
        self.assertAlmostEqual(result["summary"]["worst_case_seconds"], 13.4)
        self.assertEqual(result["summary"]["first_overrun"], 3)
        self.assertEqual(
            [t["wait_upper_seconds"] for t in result["details"]["timeline"]], [0, 5, 2.4]
        )

    def test_deadline_boundary_preserves_idempotence_gate(self):
        result = check(deadline_seconds=13.4, idempotent=False)
        self.assertIsNone(result["summary"]["first_overrun"])
        self.assertEqual(result["details"]["flags"], ["non_idempotent_retry"])
        self.assertEqual(check(deadline_seconds=1)["summary"]["attempts_within_deadline"], 0)

    def test_no_gaps(self):
        self.assertTrue(check(attempts=1, retry_after_seconds=[])["ok"])
        self.assertTrue(check(retry_after_seconds=[None, 0])["ok"])

    def test_invalid_or_overflow(self):
        for value in (None, [], [True, 1], [-1, 0], [1, 2, 3]):
            with self.assertRaises(ValueError):
                check(retry_after_seconds=value)
        with self.assertRaisesRegex(ValueError, "numeric range"):
            check(timeout_seconds=1e308)
