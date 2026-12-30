<div align="center">

<img src="assets/banner.svg" alt="RetryContourKit · Bound retry latency before a request leaves your service." width="100%">

**Check whether a server-requested wait pushes retries past the deadline.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/RetryContourKit/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

**One-minute check** · Python 3.11+ · Run from the checkout · Standard library only

A 5-second server delay replaces a local 1.2-second wait. With three 2-second attempts, the worst-case finish moves from 9.6 to 13.4 seconds, beyond the 12-second deadline.

```bash
python retrycontourkit.py examples/retry-after.json --json
```

[Input](examples/retry-after.json) → [Full report](examples/retry-after.report.json) · `REVIEW` · exit `1`.

Reported `summary`

```json
{
  "attempts": 3,
  "worst_case_seconds": 13.4,
  "deadline_seconds": 12.0,
  "flags": 1,
  "attempts_within_deadline": 2,
  "first_overrun": 3
}
```

## Combining two wait policies

Give `retry_after_seconds` exactly `attempts − 1` entries, one for each gap after the first attempt. A nonnegative number is the server floor in seconds. `null` means there is no extra wait. Compare the floor with `min(max_delay, local_delay) × (1 + jitter_fraction)` and use the larger value. Local backoff keeps advancing independently.

The example reports `first_overrun: 3`. `attempts_within_deadline` counts only timing feasibility. The non-idempotent retry flag still applies separately. This is a worst-case simulation for the supplied delay sequence. It never sends requests or predicts future headers.

## Why RetryContourKit?

- A request outlives its deadline.
- Backoff grows faster than expected.
- Repeating a write risks duplicate work.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · flags" width="100%">

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python retrycontourkit.py examples/clean.json
python -m pip install .
retrycontourkit examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
retrycontourkit examples/flagged.json
```

<img src="assets/demo.svg" alt="RetryContourKit terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Retry configurations can silently exceed end-to-end deadlines. Compute per-attempt latest finish times including capped exponential backoff and declared worst-case jitter; flag unsafe side-effect retries.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from retrycontourkit import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["deadline_seconds"] = 5
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "attempts": 3,
  "worst_case_seconds": 9.600000000000001,
  "deadline_seconds": 5.0,
  "flags": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
retrycontourkit examples/clean.json --json > report.json
```

## Input and output

attempts (1–100), timeout_seconds, initial_delay, multiplier (>=1), max_delay, jitter_fraction (0–1), deadline_seconds, idempotent (boolean).

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `attempts` | `3` | `3` |
| `timeout_seconds` | `2` | `2` |
| `initial_delay` | `1` | `1` |
| `multiplier` | `2` | `2` |
| `max_delay` | `3` | `3` |
| `jitter_fraction` | `0.2` | `0.2` |
| `deadline_seconds` | `12` | `5` |
| `idempotent` | `true` | `false` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `attempts` | `3` | `3` |
| `worst_case_seconds` | `9.600000000000001` | `9.600000000000001` |
| `deadline_seconds` | `12.0` | `5.0` |
| `flags` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
retrycontourkit [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Assumes every attempt times out and every delay hits its largest bound; excludes queue/network work outside the declared timeout.

## Development

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
