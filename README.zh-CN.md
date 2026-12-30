<div align="center">

<img src="assets/banner.zh-CN.svg" alt="RetryContourKit · 第三次请求何时结束？" width="100%">

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/RetryContourKit/actions/workflows/ci.yml)

</div>

**综合超时、抖动和服务端 Retry-After 等待时间核算重试预算，定位首次可能超期的尝试。**

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

## 一分钟试跑

服务端要求等待 5 秒，超过本地 1.2 秒的退避上界。三次请求各耗时 2 秒，最迟完成时间由 9.6 秒延至 13.4 秒，超过 12 秒期限。

在仓库根目录用 Python 3.11 或更高版本运行

```bash
python retrycontourkit.py examples/retry-after.json --json
```

[输入](examples/retry-after.json) → [完整报告](examples/retry-after.report.json)，`REVIEW`，退出码 `1`。

<details>
<summary>查看 JSON 示例</summary>

报告中的 `summary`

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

</details>

<img src="assets/concept.zh-CN.svg" alt="第二次尝试前，服务端要求等 5 秒，覆盖本地的 1.2 秒。最后一次最晚在 13.4 秒结束。" width="100%">

> 按服务端等待和本地退避中较大的值预留时间。12 秒截止时，只有前两次能保证按时结束。

## 如何合并两种等待策略

`retry_after_seconds` 必须恰好有 `attempts − 1` 项，按顺序对应相邻尝试间的等待。非负数表示服务端要求的最短秒数，`null` 表示没有附加要求。实际计算取服务端下限与 `min(max_delay, local_delay) × (1 + jitter_fraction)` 的较大值。本地退避独立递增。

示例中 `first_overrun` 为 3。`attempts_within_deadline` 仅统计时间上可行的尝试，非幂等重试仍单独标记。工具按给定等待序列进行最坏情况试算，不发起请求，也不预测响应头。

## 为什么用 RetryContourKit

- 请求超过截止时间。
- 退避增长过快。
- 重复写入可能造成重复处理。

## 工作原理

按每次尝试都超时、每段退避都取最大抖动计算最晚完成时间。逐次检查是否跨过总期限。即使时间足够，只要非幂等操作会被重试，也会单独标记。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python retrycontourkit.py examples/clean.json
python -m pip install .
retrycontourkit examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
retrycontourkit examples/flagged.json
```

<img src="assets/demo.zh-CN.svg" alt="RetryContourKit 终端实录，clean.json 退出码 0，flagged.json 退出码 1" width="100%">

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "attempts": 3,
  "worst_case_seconds": 9.600000000000001,
  "deadline_seconds": 5.0,
  "flags": 1
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
retrycontourkit examples/clean.json --json > report.json
```

## 输入与输出

`attempts` 是 1 到 100 的整数。`timeout_seconds` 和 `deadline_seconds` 必须为正，`initial_delay` 和 `max_delay` 非负。`multiplier` 至少为 1，`jitter_fraction` 在 [0, 1] 内，`idempotent` 为布尔值。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `attempts` | `3` | `3` |
| `timeout_seconds` | `2` | `2` |
| `initial_delay` | `1` | `1` |
| `multiplier` | `2` | `2` |
| `max_delay` | `3` | `3` |
| `jitter_fraction` | `0.2` | `0.2` |
| `deadline_seconds` | `12` | `5` |
| `idempotent` | `true` | `false` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `attempts` | `3` | `3` |
| `worst_case_seconds` | `9.600000000000001` | `9.600000000000001` |
| `deadline_seconds` | `12.0` | `5.0` |
| `flags` | `0` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
retrycontourkit [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

按尝试和等待都达到声明上限计算。单次超时范围之外的排队和网络开销需另计。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，仅用标准库，版本 0.1.0，0BSD" width="490">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
