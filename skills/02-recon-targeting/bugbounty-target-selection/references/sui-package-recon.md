# Sui package recon without a local toolchain

Use when a bounty scope pins Sui object IDs and you need an architecture map
before deciding whether the target justifies installing Move tooling. This is
package-level recon, not a Move audit, and it produces no finding on its own.

## Public JSON-RPC is gone

A `sui_getObject` or `sui_getNormalizedMoveModulesByPackage` POST to
`https://fullnode.mainnet.sui.io:443` now returns
`-32601 Method not found. JSON-RPC on public fullnodes has been deprecated.
Please migrate to gRPC or GraphQL endpoints.` Do not hunt for alternate
JSON-RPC hosts; use GraphQL.

## GraphQL endpoint and package header

POST `https://graphql.mainnet.sui.io/graphql` with
`{"query": ..., "variables": ...}`.

```graphql
query($a: SuiAddress!) {
  object(address: $a) {
    address
    version
    digest
    asMoveObject { contents { type { repr } } }
    asMovePackage { modules(first: 50) { nodes { name } } }
  }
}
```

Packages, which are what a smart-contract scope usually pins, return
`asMoveObject: null`. That means "not a Move object", not "missing": read
`asMovePackage` instead.

## Enumerate every module

The `modules` connection caps at 50 per page (`Page size is too large: 100 >
50`), so paginate with the cursor:

```graphql
query($a: SuiAddress!, $c: String) {
  object(address: $a) {
    asMovePackage {
      modules(first: 50, after: $c) {
        pageInfo { hasNextPage endCursor }
        nodes { name }
      }
    }
  }
}
```

Loop until `hasNextPage` is false. Plain `urllib` is enough; no SDK install.

## Read module names as the architecture map

A lending target's modules (`market`, `obligation`, `ctoken`, `borrow_index`,
`interest`, `reserve`, `flash_loan`, `liquidate`, `adl`, `emode`) tell you the
bug classes that apply before any source read: cToken accounting, borrow-index
rounding, liquidation math, flash-loan composability. A separate `leverage_*`
set means a leveraged/margin surface on top of the money market; an `x_oracle`
with `pyth_adaptor`/`stork_feed` means oracle freshness and confidence handling.
Module names also separate a full protocol from a thin wrapper, which is the
first go/no-go input.

## Scope IDs versus docs IDs

Program docs usually publish the original package ID, while the bounty scope
can pin a newer one after a redeploy. Compare three things per in-scope ID:

- the scope target ID,
- the docs `Protocol Package ID` / `X Oracle Package ID`,
- `object.version` and the scope row's `New` flag.

A different ID with version >= 2 and a recently added scope row is a fresh
deployment. The audit report that names the older commit does not automatically
cover it. Record the delta; do not call it unaudited until you locate the actual
source tree or verified source for that package.

## Source availability decides the next step

On-chain packages store bytecode, not source. Before planning a Move audit,
locate verified source on Suiscan or a public repo named by an audit report. If
neither exists, stop at architecture recon: no finding, and no "unaudited"
claim. Park the hunt on the missing Sui toolchain (`sui` CLI, Move test runner)
until source or bytecode disassembly exists.
