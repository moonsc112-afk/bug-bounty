# Optimism: program rules and the payable-surface gaps

Domain note for the Optimism Immunefi program. Use it to pre-kill surfaces before
a pass and to pick the next one after the contract layer comes back clean.

## Mechanics that decide what pays

- Reward is 10% of funds directly affected, capped at $2,000,042. KYC and a
  runnable PoC are required; triage is by Immunefi.
- Critical impacts explicitly exclude proposer/challenger bonds and fee vaults.
  Bond and DelayedWETH bugs are therefore low value no matter how clean the
  exploit is.
- Primacy of Impact covers Smart Contract and Blockchain/DLT at Critical, High
  and Medium.
- Impacts are judged on OP, Ink, Soneium and Unichain. A feature not active on any
  of those chains, and not in a governance proposal, is downgraded one level.
  Interop sits here while the `INTEROP` feature flag is 0.
- Out of scope by name: op-geth (end-of-service client), Alt-DA in op-node and
  op-batcher, devp2p known issues, L1-reorg dispute-game reordering, and any
  privileged/admin path.

## Known issue #10 is the one open door

Of the ten known issues, only the fake ERC-20 withdrawal via L2StandardBridge (item 10) is
explicitly eligible: it is blocked by a check in L1StandardBridge, and
circumventing that protection pays. Check the legacy route first: L2OutputOracle
is dead (last output L2 block 121,217,263 against a head of 160,076,940), so the
bypass must go through L1StandardBridge accounting or the L1CrossDomainMessenger
relay, not an old output proof.

## What a contract-layer pass leaves untouched

The scope carries 36 assets: ~25 addresses plus repo assets including op-node,
op-supernode, op-interop-filter, op-reth, op-dispute-mon and
op-acceptance-tests. A pass over the L1 contracts (lockbox, portal, factory,
bridges, config) is the most-audited part of the program and says nothing about
the clients.

## Remaining payable surfaces, in order

1. Fault-proof soundness: a false claim accepted by the portal means direct
   theft of the lockbox balance (182,310 ETH at the time of writing). Compare
   op-program, cannon Go, MIPS64 Solidity and kona on the same block range, then
   PreimageOracle large-preimage/KZG and a full propose-challenge-resolve cycle on
   a local devnet. Heavy, highest ceiling.
2. Client divergence: op-node, op-supernode, op-interop-filter, op-reth. The
   op-acceptance-tests harness already builds; mutate inputs instead of running
   the happy path.
3. Known issue #9 bypass, cheapest check.
4. Interop adversarial once the flag turns on.

## Fuzz-depth caveat

A 12-target, 10-minute-per-target differential run proves the harness works, not
that the VM is sound. Without a persisted corpus, coverage measurement and
multi-step state-hash comparison, do not present the result as a bug-absence
claim.
