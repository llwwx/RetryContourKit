# RetryContourKit

**Bound retry latency before a request leaves your service.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Retry configurations can silently exceed end-to-end deadlines. Compute per-attempt latest finish times including capped exponential backoff and declared worst-case jitter; flag unsafe side-effect retries.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
retrycontourkit examples/clean.json
retrycontourkit examples/flagged.json --json
```

Or run without installing: `python retrycontourkit.py examples/clean.json`.

## Input contract

attempts (1–100), timeout_seconds, initial_delay, multiplier (>=1), max_delay, jitter_fraction (0–1), deadline_seconds, idempotent (boolean). See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from retrycontourkit import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
attempts: 3
worst_case_seconds: 9.600000000000001
deadline_seconds: 12.0
flags: 0
exit: 0
```
### Flagged fixture

```text
attempts: 3
worst_case_seconds: 9.600000000000001
deadline_seconds: 5.0
flags: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Assumes every attempt times out and every delay hits its largest bound; excludes queue/network work outside the declared timeout.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
