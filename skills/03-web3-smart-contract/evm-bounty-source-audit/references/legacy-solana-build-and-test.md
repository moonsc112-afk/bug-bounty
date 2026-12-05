# Legacy Solana program: build and run the repo's integration tests

Use when a bounty repo's program is pinned to `solana-program-test 1.10.x` (2022 era) and its integration tests must run on BPF, for example a token bridge whose tests call `realloc` during a config migration.

## Symptoms that mean "run on BPF, not the native bank"

- Native `cargo test` panics `Account data resizing not supported yet: 0 -> N` from `solana-program-test`. The native bank does not implement realloc, so the test cannot run there.
- Native `cargo test` panics `Program processor not available for <external program>` for a dependency the fixture loads (for example `mpl_token_metadata`).
- A 2026 `cargo build-sbf` fails on the 2022 code: `ahash` E0635 unknown feature and `rayon-core` `no method named lock found for struct Stderr`. The modern platform-tools Rust is too new for the pinned code.
- Every test fails `InvalidOwner(<test bridge address>)` when the BPF artifacts were compiled with mainnet address constants. Compile with the fixture's devnet addresses instead.

## Procedure

1. Read the repo Makefile test target first. It carries the exact compile-time env and the addresses the fixture deploys. For a Wormhole-style bridge the test values are devnet: `CHAIN_ID=1`, `BRIDGE_ADDRESS=Bridge1p5gheXUvJ6jGWGeCsgPKgnE3YgdGKRVCMY9o`, `TOKEN_BRIDGE_ADDRESS=B6RHG3mfcckmrYN1UhmJzyS1XX3fZKbkeUcpJe9Sy3FE`, `EMITTER_ADDRESS=CiByUvEcx7w2HA4VHcPCBUAFQ73Won9kB36zW9VjirSr`. Never reuse the mainnet program IDs for a test build.
2. Install the matching old Solana release, not the host CLI. Download `solana-release-x86_64-unknown-linux-gnu.tar.bz2` for the release whose `solana-program-test` version matches the repo (1.10.31), extract to `/root/sol`, and use `/root/sol/bin/cargo-build-bpf` (it reports `solana-cargo-build-bpf 1.10.31`, `bpf-tools v1.27`).
3. On Ubuntu 24.04 install `libssl1.1` before the first BPF build. The 2022 bpf-tools cargo links it and the distro ships OpenSSL 3 only:
   `curl -O http://security.ubuntu.com/ubuntu/pool/main/o/openssl/libssl1.1_1.1.1f-1ubuntu2.24_amd64.deb && dpkg -i libssl1.1_*.deb && ldconfig`.
   Without it: `error while loading shared libraries: libssl.so.1.1`.
4. Build every program the fixture loads into one out dir, with the devnet env exported:
   `/root/sol/bin/cargo-build-bpf --manifest-path bridge/program/Cargo.toml --bpf-out-dir target/deploy` and the same for `modules/token_bridge/program/Cargo.toml`. Dump any external program the fixture expects (`solana program dump <id> target/deploy/mpl_token_metadata.so --url mainnet-beta`); the `.so` filename must equal the name passed to `add_program`.
5. Run the tests with `BPF_OUT_DIR`:
   `BPF_OUT_DIR=$PWD/target/deploy cargo test -p <crate> --test integration --features instructions`.
6. Verify the final log line is `test result: ok. N passed; 0 failed` and that the run used the BPF VM (rbpf log lines), not the native bank.

## Pitfalls

- Setting `BPF_OUT_DIR` flips `solana-program-test` to prefer BPF for every program, including ones registered with a native processor. Every required `.so` must exist or the run panics `Program file data not available for <name>`.
- Compile-time env is baked into the program. A mainnet address constant against a devnet fixture produces `InvalidOwner` in every test and reads like a code bug; compare the Makefile values first.
- Removing an external program registration from the local test fixture can unblock non-metadata tests, but that is a harness tweak. Label it, and restore the fixture before the final run.
- The repo's `rust-toolchain.toml` may pin an old nightly; the host test binary can still build with the system toolchain, while the BPF artifacts must come from the matching old bpf-tools. Do not assume one toolchain serves both.
- A background wrapper of the form `cmd; echo EXIT:$?` reports the wrapper's status. Read the appended `EXIT:` line in the log before trusting a success notification.
