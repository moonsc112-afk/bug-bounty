# Deployed source recovery (NEAR)

Goal: tie a source tree to the live `code_hash` before audit. A version string alone is not proof.

## 1. Read the deployed account

Query `view_account` for the account with `finality: final`; keep `code_hash` (base58) and `storage_usage`. Download the code with `request_type: "view_code"` and keep `code_base64`.

## 2. NEP-330 metadata

Call `contract_source_metadata` with empty args. A present result looks like:

```json
{"version":"1.0.2","link":"https://github.com/org/repo/tree/<commit>","build_info":{"build_environment":"sourcescan/cargo-near:0.16.0-rust-1.86.0","build_command":["cargo","near","build","non-reproducible-wasm","--locked"],"contract_path":"contracts/lst"}}
```

This gives the exact commit and build image even when the repo is private. `get_version` is a separate view call; use it to match a public branch's `Cargo.toml` version.

## 3. Code-hash check for a candidate mirror

NEAR `code_hash` is base58 of `sha256(wasm)`. Compute it for every `releases/*.wasm` in the candidate repo:

```python
import hashlib
A='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58(b):
    n=int.from_bytes(b,'big'); s=''
    while n: n,r=divmod(n,58); s=A[r]+s
    return A[0]*(len(b)-len(b.lstrip(b'\0')))+s
d=open('releases/contract_release.wasm','rb').read()
print(b58(hashlib.sha256(d).digest()))
```

Exact match proves the release WASM is the deployed bytecode. It does not by itself prove the checked-out source produces that WASM; say so explicitly if you did not reproduce the build.

## 4. Find mirrors

- Search GitHub for the repo name, org, and forks; inspect the repo tree and `releases/`.
- List remote refs, fetch all branches locally, and compare each branch tip date and `Cargo.toml` version with the deployed `get_version`.
- A public one-commit copy can still be byte-exact. Use it, but describe it as an unofficial mirror in the report.

## 5. Reproducible-build checks

The repo may ship `rust-toolchain`, `build_local.sh`, `Dockerfile`, `codehash.sh`, and `releases/`. Common official flags: `RUSTFLAGS='-C link-arg=-s'`, crate-type `["cdylib"]`, `panic="abort"`, `overflow-checks=true`, `opt-level="z"`, `lto=true`. A local build that differs in size/hash can be due to toolchain or flags, not source. Before discarding the source, grep the deployed WASM for distinctive strings from the code path you care about:

```python
d=open('release.wasm','rb').read()
for s in [b"Margin entrypoint is closed", b"Route after final token_out must restart"]:
    print(s, d.find(s))
```

## 6. WASM-only / custom-feature recon

- Disassemble with wabt: `wasm2wat release.wasm -o release.wat`.
- Export index: search the WAT for `(export "method_name" (func `.
- Compare export sets against public release WASMs with Jaccard similarity; the closest release is a proxy, not proof.
- Embedded source paths in strings (for example `ref-exchange/src/user_blacklist.rs`) reveal new modules and error codes.
- **Do not infer ACL from the method prologue.** Every near-sdk exported method shares the same wrapper prologue (stack frame, `assert_one_yocto`, predecessor and argument parsing), including permissionless swaps, view functions, and owner setters. Prologue similarity proves nothing about ACL.
- Map a storage key to its writer and readers instead (next section).

## 6a. Map a storage key to its writer/readers

Use this to answer "who can change this state?" and "which entrypoints enforce this check?" without full decompilation.

1. Find the data segment with the module path or key strings: `grep -n 'user_blacklist.rs\|(data' release.wat`.
2. Capture `(data (;N;) (i32.const BASE) "...")` and decode the WAT escapes (`\xx`, `\n`, `\t`, `\"`, `\\`) to bytes.
3. Find the key string offset inside the blob and compute `addr = BASE + offset`. Short storage keys such as `ub` or `bm` usually appear next to the module's error strings.
4. Search function bodies for `i32.const <addr>`; those functions load the key pointer directly:
   `hits = [idx for idx, body in funcs.items() if 'i32.const %d' % addr in body]`
5. Extract `call N` from every function body to build the reverse call graph. Start from the internal reader (the function that passes the key address to the storage primitive), walk callers upward, and map the top-level callers to export names.
6. Interpret: setters are the writers; entrypoints that call the reader are the enforcement points. A setter reachable only through owner/guardian ACL helpers is privileged. A check wired into `withdraw`, `transfer`, `swap`, and liquidity entrypoints is a freeze mechanism, not a bounty unless an unprivileged actor can write the list.

Rust `&str` constants can also be referenced through a pointer/length table, so the string start may have no direct `i32.const`. If so, use a short storage key that is loaded directly, or inspect the 8 bytes before the string for a pointer/length pair. Do not fall back to prologue guessing.
