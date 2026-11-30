# Deployed source drift check, exact recipe

Use before reading a live target, and again after an announced upgrade. Everything here is read-only.

## 1. Collect proxies

- Upgradeable manifests: `.openzeppelin/<network>.json` (`proxies[]`).
- Deployment records: `deployments/<network>.json` (name to address).
- Docs and frontend config when there is no manifest.

## 2. Read implementation slots in one batch

```python
import requests
SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"  # EIP-1967 impl
BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"  # beacon
payload = [{"jsonrpc":"2.0","id":i,"method":"eth_getStorageAt","params":[p, SLOT, "latest"]}
           for i, p in enumerate(proxies)]
res = requests.post(rpc, json=payload, timeout=60).json()
impls = {proxies[r['id']]: "0x" + (r.get('result') or '0x0')[-40:] for r in res}
```

A zero slot means a non-proxy or beacon proxy; try the beacon slot before concluding. Deduplicate impls: a dozen vesting proxies often share one implementation.

## 3. Fetch verified source

```bash
curl -s "https://eth.blockscout.com/api/v2/smart-contracts/<impl>"
```

Fields to keep: `name`, `file_path`, `source_code`, `additional_sources[]`, `compiler_settings`, `compiler_version`, `verified_at`, `optimization_runs`. Retry a 500 once; it is usually transient. Fall back to Sourcify (`https://repo.sourcify.dev/contracts/full_match/1/<addr>/`) or the explorer API.

## 4. Map to the repo

1. `os.path.exists(repo + file_path)`.
2. Else search for `contract <Name>` across `**/*.sol`.
3. Else mark `not in repo` and check `git log --diff-filter=D -- contracts/<path>` for the deletion commit.

## 5. Token-level diff

Flattened sources have a blank line between every line. Line diffs are useless.

```python
import re, difflib

def tokens(text):
    return [t for t in re.findall(r"[A-Za-z_$][\w$]*|\d+|.", text) if not t.isspace()]

a = tokens(live_section)   # section between '// File ' markers
b = tokens(repo_file)
ops = [o for o in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes() if o[0] != 'equal']
```

Classify each non-equal block: pragma/SPDX/import (ignore), comment/format only (ignore), literal change (small but real), guard/event, or logic/feature. Only the last two change exploitability.

## 6. Bytecode proof

Build a standard JSON input from `source_code` + `additional_sources` + `compiler_settings`, set `outputSelection` to `evm.deployedBytecode.object`, compile with the exact compiler, and compare with `eth_getCode`.

```python
inp = {"language":"Solidity","sources":{fp:{"content":src}, **{a['file_path']:{"content":a['source_code']} for a in additional}},
       "settings":{**settings, "outputSelection":{"*":{"*":["evm.deployedBytecode.object"]}}}}
subprocess.run([f"C:/Users/<user>/.solc-select/artifacts/solc-{ver}/solc-{ver}","--standard-json"], input=json.dumps(inp), text=True, capture_output=True)
```

Compare after masking: `code.replace(addr[2:], "0"*40) == compiled.replace(addr[2:], "0"*40)`. Five hits is normal for OZ UUPS `__self`.

If `solc-select` lacks the version: `solc-select install <ver>`, and restore the user's global version afterwards.

## 7. Report

| Contract | Impl | Verified | Compiler | Runtime match | Delta | Class |
|---|---|---|---|---|---|---|

State explicitly: bytecode hash comparison against a repo HEAD build is meaningless when the source differs (metadata plus code moves about 86 percent of the hex). Equality only means something for identical source.

## Fix-after-deploy delta

When live source is missing a guard that exists in repo HEAD:

1. Normalize comments from both sources and diff live verified source against repo HEAD. A tiny diff
   that removes one `if`/`require` is a real candidate; a diff of imports and comments is not.
2. Find the introducing commit without cloning:
   `gh api 'repos/<owner>/<repo>/commits?path=<file>&per_page=30' --jq '.[].sha'`, then fetch each
   commit JSON and search `files[].patch` for the guard identifier or its custom error name.
3. Compare that commit date with the implementation's `verified_at`. Treat it as a lead, not proof:
   verification date is not deployment date.
4. Read the project's audit reports and search the guard's error name before calling it a finding. A
   guard added after deploy can already be a published, acknowledged issue, which makes it ineligible.
5. Prove exploitability before a PoC: identify who supplies the unvalidated parameter, and whether the
   consumer compares full width or truncates. When only the caller himself can set it, the impact is
   self-harm and not payable.

Why: a missing guard is a payable delta only when it postdates the relevant audit and a third party
can steer the parameter; otherwise it is either known or self-inflicted.

## Pitfalls that cost time

- Public RPC pruned history: a fork at an old block fails with `pruned history unavailable`. Pin a recent block or use an archive RPC.
- `verified_at` is the verification date, not the deployment date. Confirm the current impl slot before claiming a fix is live.
- Cross-chain deployments diverge. Read the slot per chain; a fix on Ethereum can be missing on Polygon or an L2.
- A dust cutoff inside a `balanceOf` (returns 0 below N wei) turns any "transfer the remaining balance" sweep into a zero-amount transfer and a revert. When a drift delta touches balances, check the getter before dismissing it as cosmetic.
- Blockscout can return 500 for an impl that exists. Retry once before parking it.
