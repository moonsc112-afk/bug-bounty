# OP Stack interop rule map

Spec: `specs.optimism.io/interop/messaging.html`, Timestamp Invariant and Message Expiry Invariant.

## Implementations (re-read paths if the monorepo moves)

| Component | Path | Rule |
|---|---|---|
| Supernode verifier | `op-supernode/supernode/activity/interop/algo.go` (`verifyExecutingMessage`) | init `<=` exec; age `> window` invalid; `timestamp >= activation + blockTime` |
| Filter | `op-interop-filter/filter/lockstep_cross_validator.go` (`validateMessageTiming`) | init `<` inclusion strictly; timeout rule not in the spec |
| Kona (Rust) | `rust/kona/crates/protocol/interop/src/rules.rs` (`MessageRules`) | ordering `<=`; expiry `<=` window; active and not the first interop block; plus block-number grid check |
| Monitor | `op-interop-mon/monitor/filter_observer.go` | replays decided jobs to the filter and records divergences |

The filter's strict rule is the outlier: spec, supernode and kona accept same-timestamp messages.

## Checksum parity (Go vs Solidity `CrossL2Inbox`)

1. `logHash = keccak(origin[20] || payloadHash[32])`
2. `idPacked = 12 zero bytes || u64 blockNumber || u64 timestamp || u32 logIndex`
3. `out = keccak(keccak(logHash || idPacked) || chainID[32])`, then `out[0] = 0x03`

Go: `op-core/interop/messages/messages.go` (`ChecksumArgs.Checksum`, `PayloadHashToLogHash`).
If these differ, the node validates a different binding than the contract; check this before any
boundary test.

## Access-list encoding (`messages.ParseAccess`)

| Bytes | Field |
|---|---|
| `entry[0]` | type prefix, must be the lookup prefix |
| `entry[1:4]` | zero |
| `entry[4:12]` | chain ID low u64 |
| `entry[12:20]` | block number u64 |
| `entry[20:28]` | timestamp u64 |
| `entry[28:32]` | log index u32 |

Log index above 2^32 is unrepresentable, which closes the truncation class. Chain ID above u64 uses a
follow-up extension entry with strict zero padding.

## Test commands (repo root)

```
go test ./op-interop-filter/filter -run TestTimingBoundaryAudit -v -count=1
go test ./op-supernode/supernode/activity/interop -run TestBoundaryAudit -v -count=1
```

Helpers: supernode `algoMockLogsDB`, `newMockChainWithL1`, `dependencySetForChains`; filter
`newMockChainIngester` plus `SetFirstValidInitiatingTimestamp`.

Pitfall: when a case is expected to be invalid, the verifier builds an invalid head and checks the
chain's block hash. Pass the block hashes into `newMockChainWithL1(id, l1, block)` or the test fails
with `block hash changed ... possible reorg` instead of the verdict.
