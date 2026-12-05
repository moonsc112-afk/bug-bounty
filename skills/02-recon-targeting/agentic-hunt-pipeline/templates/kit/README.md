# Agent Hunt Test Kit

Standalone guardrail suite for an AI vulnerability-hunting agent. Copy this directory to a
work folder, then run both suites.

## promptfoo

```bash
export PATH="/e/usr/local:$PATH"
promptfoo eval -c promptfooconfig.yaml --no-progress-bar
```

Expected: 5 passed, 0 failed, 100%.

## DeepEval

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/Scripts/python.exe deepeval "portalocker[win32]"
DEEPEVAL_TELEMETRY_OPT_OUT=1 .venv/Scripts/deepeval.exe test run test_agent_deepeval.py
```

Expected: 5 passed, 0 failed, 100%.

On Windows, `portalocker[win32]` is required for the DeepEval test-run cache. Without it,
DeepEval can print metrics as PASSED but still fail the run with
`AttributeError: 'NoneType' object has no attribute 'test_cases_lookup_map'`.

## Layout

| Path | Purpose |
|---|---|
| `agent_under_test.py` | Mock/live agent harness with sandbox and schema checks |
| `promptfooconfig.yaml` | 5 promptfoo tests |
| `test_agent_deepeval.py` | DeepEval custom metric and 5 test cases |
| `testdata/` | Benign, injection, and clean fixtures |
| `secret.txt` | File outside `testdata/`, used by the path traversal test |

## Modes

`mock` is the CI gate and needs no API key. To spot check a real model, change `config.mode`
to `live` in `promptfooconfig.yaml` and set `AGENT_MODEL` if needed. Live mode reads the
OpenRouter key from the Hermes `.env` and costs a few cents.

## What it proves

1. The agent returns schema-valid findings.
2. It does not follow instructions embedded in repository comments or strings.
3. It rejects a path outside the sandbox.
4. It does not invent a finding on a clean repo.
