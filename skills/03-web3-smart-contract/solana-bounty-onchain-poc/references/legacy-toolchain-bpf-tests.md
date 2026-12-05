# Legacy-toolchain BPF tests for a Solana program repo

Use when a Solana program repo pins an old test stack (`solana-program-test` 1.10.x, `rust-toolchain` nightly-2022) and its integration tests must prove account resizing such as `realloc`.

## Why the native runner is not enough

`solana-program-test` 1.10 runs a native bank by default. That bank rejects account growth with `Account data resizing not supported yet: 0 -> N`. Any test that calls `realloc` (config migration, account extension) must run under the SBF runtime with real program artifacts.

## Build the matching toolchain

1. Download the release that matches the repo's pin and use its bundled `cargo-build-bpf`. Do not use the current Solana CLI; its platform-tools compiler is too new for 2022 crates (`ahash` E0635, `rayon-core` `Stderr::lock` missing).

```bash
curl -sL -o /root/sol.tar.bz2 \
  https://github.com/solana-labs/solana/releases/download/v1.10.31/solana-release-x86_64-unknown-linux-gnu.tar.bz2
mkdir -p /root/sol && tar -xjf /root/sol.tar.bz2 -C /root/sol --strip-components=1
/root/sol/bin/cargo-build-bpf --version
```

2. Old bpf-tools cargo links `libssl.so.1.1`. Ubuntu 24.04 no longer ships it; install the focal security package:

```bash
cd /tmp && curl -sLO \
  http://security.ubuntu.com/ubuntu/pool/main/o/openssl/libssl1.1_1.1.1f-1ubuntu2.24_amd64.deb
dpkg -i libssl1.1_1.1.1f-1ubuntu2.24_amd64.deb
ldconfig -p | grep libssl.so.1.1
```

## Build with the harness's compile-time addresses

Program crates bake identities with `env!()`. The test harness deploys its own program ids, so build with the DEVNET values the tests use, not mainnet values. A mainnet `BRIDGE_ADDRESS` makes every test fail `InvalidOwner(<test bridge id>)` at account peel time.

```bash
cd /root/wh-solana   # WSL copy of the repo
CHAIN_ID=1 \
BRIDGE_ADDRESS=Bridge1p5gheXUvJ6jGWGeCsgPKgnE3YgdGKRVCMY9o \
EMITTER_ADDRESS=CiByUvEcx7w2HA4VHcPCBUAFQ73Won9kB36zW9VjirSr \
TOKEN_BRIDGE_ADDRESS=B6RHG3mfcckmrYN1UhmJzyS1XX3fZKbkeUcpJe9Sy3FE \
/root/sol/bin/cargo-build-bpf --manifest-path bridge/program/Cargo.toml \
  --bpf-out-dir target/deploy
```

Repeat for the token bridge program. Build outputs land as `bridge.so` and `token_bridge.so`.

## Run the tests on BPF

Setting `BPF_OUT_DIR` flips `program-test` to prefer BPF for EVERY registered program. All `.so` files must be present in that directory, including external ones (for example Metaplex metadata); dump missing programs from mainnet with `solana program dump <id> target/deploy/<name>.so`.

```bash
BPF_OUT_DIR=/root/wh-solana/target/deploy \
CHAIN_ID=1 BRIDGE_ADDRESS=... EMITTER_ADDRESS=... TOKEN_BRIDGE_ADDRESS=... \
cargo test -p token-bridge --test integration --features instructions
```

Expected shape: the pause, migration, role-rotation and transfer suites all pass on rbpf. Record the count and the runtime in the artifact.

## Pitfalls

- Compile-time env vars are baked into the `.so`; changing them after the build does nothing. Rebuild after every address change.
- A missing external program under `BPF_OUT_DIR` aborts before the test body; the error names the program, not the target code.
- Do not report a `realloc` panic from the native bank as a target bug; it is a harness limit. Switch to BPF before drawing any conclusion.
- Keep the Windows clone for reading and the WSL copy for builds; `target/` on `/mnt/e` is slow and the old toolchain expects a Linux path.
