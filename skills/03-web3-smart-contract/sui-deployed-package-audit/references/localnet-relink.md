# Relinking deployed Sui bytecode onto localnet

Use when a Sui package exists only as deployed bytecode (source private or stale) and the code must be executed, fuzzed, or used in a PoC. The on-chain module bytes contain the original package IDs, so they cannot be published as-is.

## Prerequisites

- Sui CLI (mainnet build) on PATH. Download the `sui-mainnet-<ver>-ubuntu-x86_64.tgz` release, extract, install the `sui` binary.
- Node with `@mysten/sui`; the raw-bytecode publish path is SDK-only (`sui client publish` rebuilds from source).
- A running localnet: `sui start --with-faucet`. Default gRPC is `http://127.0.0.1:9000`, faucet `:9123`. The default client env `localnet` points at it.

Localnet startup pitfalls:

- `--force-regenesis` cannot be combined with `--network.config`; with `--network.config` the directory must already contain a genesis `network.yaml`.
- If direct `POST http://127.0.0.1:9123/gas` returns 500, use `sui client faucet --address <addr>` instead.
- CLI publish needs `[environments] localnet = "<chain-id-hex>"` in `Move.toml`; the SDK publish path does not.
- `sui start --with-faucet` serves gRPC on `:9000` and the faucet on `:9123` but no GraphQL. `--with-graphql` needs a Postgres-backed index; for the harness, query objects through `SuiGrpcClient` or the CLI instead of the mainnet GraphQL recipe.

## 1. Build the dependency graph

For every package to deploy:

1. Fetch module list and module bytes/disassembly (see SKILL.md steps 2-3).
2. Read the module header self-ID (`module <64hex>.<name>`) and all `use <64hex>::<module>` lines.
3. Map referenced IDs to labels. Exclude `0x1`, `0x2`, and the self-ID. Anything unmapped is an external package to fetch recursively.

Upgraded dependencies need special handling. The original package object can expose the old module set; the live code may be a later package object. Query:

```graphql
object(address: $a) {
  asMovePackage {
    packageVersionsAfter(first: 10) { nodes { address version digest } }
  }
}
```

Fetch modules from the later address, but keep the module self-ID as the original ID for patching. Example: Pyth Pro v2 added `channel_v2` and `update_v2` only in the later package object; the original ID's module list lacks them and the dependents fail to link.

Topologically sort by direct deps. Example order: framework deps, then math, wormhole, pyth core, pyth lazer, stork, xOracle, protocol, leverage, governance.

## 2. Patch module bytes

For each module, in dependency order:

- Decode the base64 `bytes`.
- Replace every 32-byte occurrence of the package's own original ID with 32 zero bytes. A published module must have a zero self address.
- Replace every dependency's original ID with the already-published local package ID.
- Normalize every address to 64 hex chars with `zfill(64)` before matching. A 63-char ID such as `42a1...` silently misses and leaves a non-zero address in the bytes.

Check the self-ID occurrence count first. It is normally exactly one (the address-pool entry). If a module contains multiple occurrences, inspect whether one is a string constant before replacing all.

## 3. Publish with the SDK

Use `SuiGrpcClient` and `Transaction.publish`, not the CLI:

```js
import { SuiGrpcClient } from '@mysten/sui/grpc';
import { Transaction } from '@mysten/sui/transactions';
import { Ed25519Keypair } from '@mysten/sui/keypairs/ed25519';

const client = new SuiGrpcClient({ network: 'localnet', baseUrl: 'http://127.0.0.1:9000' });
const kp = Ed25519Keypair.fromSecretKey(process.env.SUI_PRIVKEY); // suiprivkey... from `sui keytool export`
const address = kp.toSuiAddress();

const tx = new Transaction();
const [upgradeCap] = tx.publish({ modules, dependencies });
tx.transferObjects([upgradeCap], address);
tx.setSender(address);
tx.setGasBudget(2_000_000_000n);

const out = await client.signAndExecuteTransaction({
  transaction: tx,
  signer: kp,
  include: { effects: true, objectTypes: true },
});
const t = out.Transaction || out;
const pkgId = (t.effects?.changedObjects || []).find((o) => o.outputState === 'PackageWrite')?.objectId;
```

`dependencies` must be `['0x1', '0x2', ...transitiveClosureNewIds]`. Direct deps only will fail at build time. `tx.publish` returns an `UpgradeCap` with no `drop`; transfer it in the same transaction or the build fails with `UnusedValueWithoutDrop`.

Persist each new package ID to a JSON file after every success so a rerun resumes instead of republishing earlier packages.

## 4. Common publish errors

| Error | Cause | Fix |
|---|---|---|
| `PublishErrorNonZeroAddress` | self-ID not zeroed, or a 63-char dep ID not normalized | zfill(64) every address; zero the exact header self-ID |
| `PublishUpgradeMissingDependency` | dependencies array missing framework or a transitive dep | include 0x1, 0x2 and the full closure |
| `VMVerificationOrDeserializationError` | dependency package lacks a module the bytecode imports | check module names; fetch the upgraded package version |
| `UnusedValueWithoutDrop` | unused `UpgradeCap` result | `tx.transferObjects([cap], address)` |
| `Unable to perform gas selection` | sender has no SUI | `sui client faucet --address <addr>` or use a funded CLI address |

## 5. Verify

Call a public function on the republished package:

```bash
sui client call --package <new-protocol-id> --module app --function current_version \
  --gas-budget 100000000
```

Success is the evidence that self-references, dependency links, and the transitive table resolved. Record the package IDs and the call digest in the harness notes.

## Mainnet fork (real state)

A relinked localnet has no markets, oracles, or balances. When the test depends on
real state, use the `sui-fork` binary that ships beside `sui` in the same mainnet
release tarball. It replays mainnet checkpoints and serves a local RPC, normally on
`127.0.0.1:9001` so it does not collide with the CLI localnet on `:9000`.

```bash
sui-fork start --help   # flag names move between releases; read them first
sui-fork start --data-dir <dir> --checkpoint <mainnet-checkpoint> \
  --rpc-listen-address 127.0.0.1:9001
```

Add the fork as a client environment (`sui client new-env --alias fork --rpc
http://127.0.0.1:9001`) and switch to it. The fork has no faucet: a freshly
generated key has zero gas, and a fork transaction needs a coin that existed at
the fork checkpoint. Seed the address on mainnet first, then start or restart the
fork at a checkpoint at or after that funding transaction and include the address
through the fork's seed option. Verify with `sui client balance` against the fork
before writing any PoC. If no funded seed exists, the fork cannot execute a
state-dependent PoC; say that plainly instead of presenting a fork plan as a test.

## Limits

Publishing runs each package's `init`, but the localnet copy has no markets, assets, oracle feeds, or eMode configuration. The harness is for executing and fuzzing logic, not for replaying mainnet state; governance onboarding and oracle updates must be reproduced locally. Never describe a relinked localnet as a mainnet fork. A `sui-fork` replay is a real-state fork, but it still has no faucet and only the coins that existed at its checkpoint.
