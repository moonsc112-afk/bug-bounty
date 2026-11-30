# LiteSVM with a real dependency program, not a mock

Use when a finding's payability depends on a third-party program's guard (a bridge minter, an attestation verifier, a token program extension) and a mock cannot prove what production does. The pattern: load the DEPLOYED dependency binary and its real state into a local LiteSVM, patch only the trusted config the harness must control, and let the real code accept or reject the attack.

A mock is evidence about the harness, not about production. If the mock enforces the replay PDA and the real program does not, the report is wrong in the direction that pays nothing.

## Fetch the real binary and accounts (read-only)

```bash
solana program dump -u https://api.mainnet-beta.solana.com <PROGRAM_ID> fixtures/dep.so
solana account -u https://api.mainnet-beta.solana.com --output json <PDA> > fixtures/dep_state.json
solana account -u https://api.mainnet-beta.solana.com --output json <CUSTODY_PDA> > fixtures/dep_custody.json
```

- `program dump` writes the ELF from the programdata account. Record the byte size and sha256, and state in the report that only a read-only dump was performed.
- `solana account --output json` returns `{"account":{"data":["<base64>","base64"],"owner":...}}`, which is directly usable as a fixture; no base58 library is needed for the account data.
- Compute PDAs with `sha256(seeds || bump || program_id || "ProgramDerivedAddress")`. Verify every computed PDA by fetching it: an account that exists at the address is the proof, and a wrong bump returns `AccountNotFound` rather than a wrong answer.
- Derive the state and custody PDAs from the repo's own helper or the program's fixture script (`tests/fixtures/*/constants.ts`), and keep every seed as raw bytes, not a hex string.

## Patch only the trusted config

A real dependency reads its trusted keys from a state account. Find the mainnet key by value, not by guessing an offset:

```python
b = base64.b64decode(state["data"][0])
assert b.count(mainnet_attester_bytes) == 1
offset = b.find(mainnet_attester_bytes)
patched = b[:offset] + test_attester_20_bytes + b[offset+20:]
```

- The 20-byte EVM-style attester is `keccak256(uncompressed_secp256k1_pubkey[1:])[12:]`; derive it from the same test key the harness signs with.
- Keep every other byte of the mainnet state. Replacing the whole account with a hand-built layout is how a harness tests a program that does not exist.
- Do not rewrite the custody token account's owner. It is often a separate authority PDA, not the state PDA; the program signs with its own seeds. Load the account as-is.

## LiteSVM setup

- `svm.add_program_from_file(program_id, "fixtures/dep.so")` installs the real binary at its production address.
- Load the patched state at its real PDA, the real custody token account, and a mint at the real mint address with the real decimals. A `transfer_checked` path only needs the mint account to exist with the right decimals; the mint authority matters only if the dependency mints.
- Create or overwrite the vault/recipient token accounts for that mint and set the vault balance directly with `set_token_account`. Keep the amounts in base units and quote them in the report.
- If the dependency CPIs into another program (SPL Token, Token-2022, an event authority), load that program too; a missing program surfaces as `InvalidProgramExecutable` or an unresolved CPI, not as the guard under test.

## Tests that decide the verdict

1. Negative control: mutate the field under test (amount, recipient, transfer spec hash) and call the real dependency. Assert the exact error code and log line, and that the failure came from the dependency program id, not from Relay's wrapper. This proves the dependency, not the wrapper, enforces the binding.
2. Positive control: a valid first call must succeed far enough to create the dependency's own replay PDA or consumed marker. If it cannot succeed, report the exact missing account or field with the full logs; do not call the guard proven.
3. Replay: send the second call with the same spec hash. Expect the dependency's `AlreadyUsed` error. If Relay's own PDA blocks first, say so; that is a different trust story.
4. Read the balance delta for the recipient and the vault before and after. A revert with unchanged balances is not a finding; a successful second payout is.

## Pitfalls

- A mock that implements the guard is not a substitute for the deployed binary. Keep it for the fast iteration loop, then re-run the security-critical cases against the real `.so`.
- The real program may validate more than the repo's source suggests (state fields, denylist, fees, domain). Every rejection is a fact to report, not a reason to patch the binary.
- Mainnet reads are allowed only when the operator authorizes them; never send a transaction. The dump and account reads are public, read-only calls.
- `anchor build` can fail at the IDL step when host rustc is newer than the locked proc-macro crate; the program `.so` is produced before that step, so build it with `cargo build-sbf` and load that file. State the IDL failure as a toolchain note, not a finding.
- Compile the harness in the WSL home filesystem, not `/mnt/e`. A harness crate that builds in 4 seconds took 22 minutes on the mounted Windows drive; copy the project to ext4 (`~/relay-...`) and copy artifacts back.
- Persist the fixture hashes and the exact test command in the report. A reviewer reproduces the real-binary claim by checking the sha256 and rerunning one test file.
