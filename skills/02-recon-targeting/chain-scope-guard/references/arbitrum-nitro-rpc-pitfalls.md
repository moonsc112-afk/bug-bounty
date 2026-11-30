# Arbitrum Nitro RPC and fork pitfalls

Use when setting up fork probes or long on-chain scans on an Arbitrum Nitro chain (for example Robinhood Chain, chain 4663).

## Block numbering

Foundry reports the L1 block in `block.number` when forking an Arbitrum Nitro chain. Pin the L2 block explicitly through an env var and log both numbers in the evidence; a mismatch between `vm.createSelectFork(url, l2Block)` and `block.number` is expected, not a bad pin. `vm.getBlockNumber()` is not a substitute for the L2 head.

## Public RPC behaviour verified on chain 4663 (29 Nov 2026)

- `https://robinhood.drpc.org`: works for all read and fork probes, but a long `eth_getStorageAt` campaign exhausts the public quota and returns HTTP 429. It recovers after a cooldown.
- `https://rpc-robinhood.blockmachine.io`: keyless access serves only the most recent 5000 blocks and 60 CU/min. A block that was valid minutes ago can fall outside the window. It also drops connections under sustained batch scans.
- `https://robinhood-rpc.publicnode.com`: archive reads need a personal token.
- `https://triport.io/public/robinhood`: rejects historical calls for Arbitrum system addresses such as `0xA4b000...` with `invalid or unsupported block parameters`.
- `https://robinhood-mainnet.gateway.tatum.io`: 5 requests/minute.
- `https://rpc.nodeflare.app/robinhood/public`: 1 request per 10 seconds.
- `https://robinhood.api.pocket.network`: no historical state at older L2 blocks.

For a long scan, prefer one `cast call` per item in batches, sleep between batches, and retry connection errors as well as 429. A failed endpoint is not a negative protocol result; record it separately.

## Counting lender slots

A lender array can repeat the same address in several slots. Deduplicate by lowercase address before counting distinct lenders or vaults. Four slots pointing at one vault are one vault lender, not four. A readiness gate that counts slots will false-positive and start a PoC that then reverts for lack of a second target.

## Acquiring public repos

If `git clone https://github.com/...` fails from the host, `gh api repos/<owner>/<repo>/tarball/<sha>` works. GitHub tarballs omit submodule contents: fetch each pinned library from `lib.lock.json` via the tarball API, read nested gitlink SHAs from `repos/<owner>/<repo>/git/trees/<sha>?recursive=1`, and fetch those tarballs too. Verify with the repo's own reproduce script and a `forge build` before trusting the source.

## Invariant campaign budget

A 256-run fork invariant campaign can hit a public RPC quota. Consolidate invariants into fewer view calls, lower depth, and record `runs`, `calls`, `reverts`, and `discards` from the final output. A setup failure with `runs: 0` is not evidence of correctness and must never be reported as a clean campaign.
