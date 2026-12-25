"""Local-first project analysis and CLI."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "RetryContourKit"
TAGLINE = "Bound retry latency before a request leaves your service."


def analyze(data, base_dir):
    count = integer(data["attempts"], 1, 100)
    timeout = num(data["timeout_seconds"])
    delay = num(data["initial_delay"])
    m = num(data["multiplier"])
    cap = num(data["max_delay"])
    j = num(data["jitter_fraction"])
    deadline = num(data["deadline_seconds"])
    idem = data["idempotent"]
    if (
        min(timeout, delay, cap, deadline) < 0
        or timeout == 0
        or deadline == 0
        or m < 1
        or not 0 <= j <= 1
        or not isinstance(idem, bool)
    ):
        raise ValueError("invalid retry parameters")
    t = 0
    timeline = []
    for i in range(count):
        wait = 0 if i == 0 else min(cap, delay) * (1 + j)
        if i:
            delay = min(cap, delay * m)
        t += wait + timeout
        timeline.append({"attempt": i + 1, "wait_upper_seconds": wait, "finish_upper_seconds": t})
    flags = []
    if t > deadline + 1e-12:
        flags.append("deadline_exceeded")
    if count > 1 and not idem:
        flags.append("non_idempotent_retry")
    return report(
        not flags,
        {
            "attempts": count,
            "worst_case_seconds": t,
            "deadline_seconds": deadline,
            "flags": len(flags),
        },
        {"timeline": timeline, "flags": flags},
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
