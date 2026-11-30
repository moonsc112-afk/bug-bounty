# Cosmos stack: scope map for bounty work

Load when a Cosmos-stack program is on the table. It answers which repo is live, who
maintains it, and what a Cosmos scope table is really promising, before any time is
spent on code.

## Maintainer split

- Cosmos Labs: `cosmos-sdk`, `cometbft`, `cosmos/evm`, `cosmos/gaia`, `cosmos/iavl`,
  `cosmos/ics23`, `cosmos/ledger-cosmos`.
- LF Decentralized Trust: `lfdt-ibc/ibc-go`, `lfdt-ibc/ibc-contracts`, `lfdt-ibc/ibc`
  (relayer CLI). Old `github.com/cosmos/ibc-go` links redirect; a scope table that still
  says `cosmos/ibc-go` is describing the same code under its old name.
- CosmWasm: `wasmvm`, `wasmd`, `cosmwasm`, `cw-storage-plus`, `cw-utils`,
  `serde-json-wasm`, `rust-optimizer`.
- Dormant: `informalsystems/hermes` and its five crates have had no commits for over a
  year and are outside the active release families. A scope table that still lists them
  is stale text, not a payable surface. The live relayer is `lfdt-ibc/ibc`.

## Release families gate the version, not the component

- Active families only: `2026.1` (SDK 0.55.x, CometBFT 0.40.x, EVM 0.7.x) and `2025.1`
  (SDK 0.53.x, CometBFT 0.38.x, EVM 0.6.x).
- EOL and unpatched: CometBFT 0.37.x and below, EVM 0.5.x and below, SDK 0.50.x and
  below. CometBFT 1.x was retracted.
- A real bug in an EOL line is out of scope by policy. Confirm the version the target
  actually runs before writing a line of PoC.

## What each surface is actually like

- CometBFT, SDK, IAVL, ICS23: years of audit and adversarial traffic. Chain-halt finds
  are rare and usually land in the middle tier, so they only pay when the program prices
  halts at five figures. Check the tier table before committing.
- `cosmos/evm`: newer and thinner, but a heavy advisory cadence (StateDB balance
  underflow, non-atomic commit, precompile call-limit bypass, EIP-712 field coverage,
  mempool panics). The obvious accounting and DoS classes get swept first; the fresh
  ground is the post-advisory delta, not the module as a whole.
- `wasmvm` / `cosmwasm`: Rust, VM/FFI boundary, metering and panic classes. CWA
  advisories cluster around "crashes the chain" and "slows block production".
- `ledger-cosmos`: C, signing-display and blind-signing classes. Display or item-count
  defects become known issues quickly because they are easy to report.
- `lfdt-ibc/ibc-contracts`: two stacks in one repo. `ibc-solidity` holds about 93
  non-test `.sol` files (ICS26Router, ICS20Transfer, ICS27GMP, IFT upgradeable, Besu,
  SP1 Tendermint and attestation light clients, TrieProof). `ibc-solana` holds about 319
  `.rs` files across six Anchor programs (access-manager, ics07-tendermint,
  ics26-router, ics27-gmp, ift, attestation). Audit coverage is uneven, three Solidity
  reports and one Solana report (37 issues, 1 Critical), so the post-audit delta is the
  surface worth reading.
- `ibc-solana` deployment: `Anchor.toml` carries only `[programs.localnet]`, and the
  default `declare_id!` keys return null from mainnet `getAccountInfo`. Impact must be
  proved on a local validator, and a report cannot lean on on-chain TVL.

## Reading a Cosmos scope table

- The asset rows name repos and modules; the impact oracles name components
  (02-client, transfer, x/auth, StateDB). The oracle wording is the payable definition,
  so a bug in a listed repo that fits no oracle pays nothing.
- `gaia` is usually reference-implementation only; Hub-specific and third-party modules
  are excluded even when the repo is listed.
- Modules get retired by PR (`x/group`, `x/circuit`, `x/crisis`, `x/nft`, and
  `x/precisebank` in EVM at various points). Read the exclusions section, not just the
  asset rows.
- CosmWasm and IBC components are split across repos and crates that each count as a
  separate asset. Count unique repos or crates, not table rows, when quoting scope size.
