# Output-compression fidelity

Use when a post promotes a tool that shortens terminal output before an AI agent
reads it (RTK, a wrapper, a hook), or before trusting such a tool in a hunt. The
claim to verify is not "N% less output" but "how many results survived".

## Metrics

| Metric | How to get it | Why it matters |
|---|---|---|
| Bytes and lines | raw vs compressed stdout | The headline number, and the least useful alone |
| Token estimate | `bytes / 4` | An estimate, not a bill; label it |
| Coverage | regex the result keys from both outputs, intersection divided by raw | The real fidelity number |
| Truncation | count compressed lines ending in the marker (`...`) | Invisible to line counts |
| Exit-code fidelity | compare exit codes | A compressor that returns 127 can look like 99% savings |
| Bypass equality | run the tool's raw escape hatch, compare bytes | Proves a lossless path exists |
| Spurious keys | compressed keys absent from raw | Catches path abbreviation and reformatting |

## Worked example

RTK 1.3.0 on Windows, `grep -rn 'function ' --include=*.sol .` over a 32-file
Solidity repo, key = `path:line`:

| Run | Bytes | Lines | Savings | Coverage | Truncated | Exit |
|---|---|---|---|---|---|---|
| raw grep | 30,512 | 230 | | 100% | 0 | 0 |
| `rtk grep` | 23,245 | 205 | 23.82% | 81.74% (188/230) | 99 | 0 |
| `grep | head -n 50` | 6,247 | 50 | 79.53% | 21.74% | 0 | 0 |
| `rtk bypass grep` | 30,512 | 230 | | 100% | 0 | 0 |

Reading: RTK keeps more results than a blind head, still loses 30 matches
outright, shortens long paths to `./.../libraries/CalldataPtr.sol` for 12 more
(so the key changes even though the line is present), and truncates 99 lines
with `...`. The bypass is byte-identical, so the escape hatch works.

## Failure patterns

1. **Error output scored as savings.** A 42-byte `command not found` at exit 127
   reads as 99.86% saved. Compare exit codes and print stderr before believing
   any ratio.
2. **Path abbreviation.** `./.../x.sol` breaks joins against raw output. Detect
   it in the spurious-key sample, not the line count.
3. **Truncated match lines.** A `...` suffix hides the parameter or value the
   hunt needs. Count them; a clean truncation count is not proof of clean lines
   when the marker is configurable or absent.
4. **Exit-code changes.** A compressor that normalizes a failing command to 0
   breaks agent control flow.
5. **Lossy bypass.** If the raw escape hatch differs from raw, there is no
   recovery path and the tool is not safe for evidence work.
6. **Spawn failures look like compression.** Filters that need POSIX binaries
   fail on native Windows PATH while the git filters work, so the verdict must
   name which filters were exercised and with which PATH.
7. **Wrong shell on Windows.** From native Python, `bash -c` can resolve WSL
   bash instead of Git Bash, so the tool is "not found" and every run looks
   empty. Pass the Git Bash path explicitly.

## Script

`scripts/compression_fidelity.py` runs raw, compressed and optional bypass,
prints the table above, and exits 2 with `--gate` when anything is lost.

```bash
python3 scripts/compression_fidelity.py \
  --raw "grep -rn 'function ' --include=*.sol ." \
  --compressed "rtk grep -rn 'function ' --include=*.sol ." \
  --bypass "rtk bypass grep -rn 'function ' --include=*.sol ." \
  --cwd E:/audit/<target> \
  --pattern '^(\./[^:]+):(\d+):' --bash --gate
```

On Windows the script picks `C:/Program Files/Git/bin/bash.exe`; override with
`--shell`. For commands whose output has no stable key, drop `--pattern` and
report bytes, lines, exit and truncation only.

## Gate for adoption

- Evidence or audit work: coverage 1.0, zero truncated lines, exit codes equal,
  bypass identical. Anything less means `rtk bypass` or skip.
- Casual listing: coverage at least 0.95 and no truncated lines, otherwise bypass.
- Never publish a savings percentage without the coverage and truncation numbers
  beside it.
