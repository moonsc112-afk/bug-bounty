# IOTA Move: object versus package

Mainnet GraphQL: `https://graphql.mainnet.iota.cafe` (POST, JSON `{"query": "..."}`). The mainnet chain identifier observed was `6364aad5`; print `{ chainIdentifier }` first so a testnet endpoint cannot pass as mainnet.

## Framework package addresses

`0x1` MoveStdlib, `0x2` Iota framework, `0x3` IotaSystem (staking, rewards, epochs, upgrades), `0x107a` Stardust. Read them from each package's `Move.toml` `published-at` under `crates/iota-framework/packages/` in `iotaledger/iota`. A bounty that lists only these addresses still grants the package even when its repo file allowlist names no `.move` file: audit the deployed modules and cite the address.

## Query

```graphql
{
  object(address: "0x<id>") {
    digest
    version
    asMoveObject { contents { type { repr } } }
    asMovePackage { modules { nodes { name } } }
  }
}
```

- `asMoveObject` non-null: a single object. Read its type and fields.
- `asMoveObject` null and `asMovePackage` non-null: the scope id is a **package**. List modules; an OFT package shows modules such as `oft`, `oft_impl`, `oft_sender`, `oft_msg_codec`, `oft_limit`, `rate_limiter`, `pausable`; a coin package shows the coin module.
- `modules { name }` is rejected; the connection shape is `modules { nodes { name } }`.

## Consequence for coverage

A package id proves the code is published, not that the state object exists or that any path works. To audit logic, find the shared objects created by the package (OFT store, coin store, rate limiter config) through the indexer, then call them with the Move CLI or a PTB. If that toolchain is absent, record the lane as package-verified only and name the unblock. Do not convert `asMovePackage` success into a clean verdict.

## CLI setup and state reads

Install the release binary instead of building from cargo: take `iota-v<ver>-windows-x86_64.tgz` (or the matching OS asset) from the IOTA GitHub releases, extract, and run `iota.exe`. First run prompts for a key scheme and network; make it non-interactive with:

```bash
printf '0\nmainnet\n' | ./iota client new-env --alias mainnet --rpc https://api.mainnet.iota.cafe --graphql https://graphql.mainnet.iota.cafe
./iota client switch --env mainnet
./iota client chain-identifier   # must print the mainnet chain id, e.g. 6364aad5
```

The client generates a local throwaway keypair and prints its recovery phrase. Never fund it; it exists only because the client refuses to run without one.

- `client object <id> --json` reads a shared object (OFT, OApp, treasury).
- `client dynamic-field <table_uid> --limit 60 --json` enumerates a `Table`: each entry gives the key (`name.value`), the entry object id, and its type. Read the entry object with `client object` to get the value bytes or struct.
- Tables seen on an OFT: `peer.peers` (eid -> bytes32), `enforced_options`, inbound/outbound `rate_limit_by_eid` (eid -> RateLimit).
- An all-`ff` bytes32 peer is the dead/delisted sentinel; only an entry holding a 20-byte address is a live peer.
- OFT object fields to read: `treasury.*.treasury_cap.total_supply`, `pausable.paused`, `fee`, `shared_decimals`, `decimal_conversion_rate`, `oapp_object`, and the two rate-limiter table ids.

## Read module logic without source

GraphQL exposes the disassembly:

```graphql
{ package(address: "0x<package>") { module(name: "rate_limiter") { disassembly } } }
```

Use it when the repo is private. On the OFT rate limiter, `has_rate_limit` is `table::contains`, so a table entry with `limit = 0` counts as configured and `try_consume_rate_limit_capacity` aborts for any amount above zero; `rate_limit_capacity` returns 0. A market with peer entries but limit 0 is frozen, not unlimited. Read the module before calling a zero limit a misconfiguration.
