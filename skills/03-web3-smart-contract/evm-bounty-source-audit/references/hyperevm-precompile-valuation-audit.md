# HyperEVM / HyperCore precompile valuation audit

Use when a target's NAV, share price or accounting reads Hyperliquid precompiles on HyperEVM (chain 999): leveraged tokens, hedged vaults, carry strategies. The precompiles read HyperCore state, not EVM state, which changes what a block tag means and how a mismatch must be verified.

## Precompile surface

- `0x800` `position(address user, uint16 perp)`, `0x801` `spotBalance(address user, uint64 token)`, `0x80F` `accountMarginSummary(uint32 perpDexIndex, address user)`, plus mark/oracle price, token info and `coreUserExists` entries. Calldata is plain `abi.encode(args)` with NO selector; the address is the function.
- `0x801` returns `{uint64 total; uint64 hold; uint64 entryNtl}` in the token's 8-decimal units. Convert to 6-decimal USDC with `/100` before comparing with `totalAssets`.
- `0x80F` returns `{int64 accountValue; uint64 marginUsed; uint64 ntlPos; int64 rawUsd}` in 6-decimal USDC. `perpDexIndex` 0 is the validator perp dex; HIP-3 dexs are 1 and up.

## The false-lead factory: precompile reads are not block-pinned

A precompile is served by the node at execution time and ignores the `eth_call` block tag. Two calls pinned to the same block can disagree, so a multi-call valuation sweep manufactures mismatches.

- Never rate a mismatch from separate `eth_call` reads of `totalAssets`, base balance, spot and margin.
- Settle it with ONE atomic read: compile a tiny reader that returns two full snapshots plus a staticcall success mask, then inject its runtime at a scratch address through the `eth_call` state override and read the components in a single execution.
- JSON shape: `[{"to": <scratch>, "data": <selector+args>}, "latest", {<scratch>: {"code": "0x<runtime>"}}]`. The code value must carry exactly one `0x` prefix; a doubled prefix returns `-32602 Invalid params`, which reads like an unsupported override.
- Two identical snapshots plus a zero gap close the class. A gap or a moving snapshot inside one call is a real finding candidate.
- Known-good result shape: `totalAssets == baseAssetBalance + spot.total/100 + accountMarginSummary(lt.perpDexIndex, lt).accountValue`, with the second snapshot equal to the first, for every instance at once.

## Fork harness

- Fork HyperEVM and `vm.etch` mocks at `0x801`/`0x80F` returning the ABI structs. revm has no HyperCore precompiles: the address is empty code, `staticcall` succeeds with empty returndata, and the `abi.decode` reverts. `vm.etch` copies runtime code, not storage, so bake the values into `immutable` fields and etch `address(new Mock(values)).code`; a mock that reads its own storage reads zero at the etched address.
- `mint`, `redeem` and `prepareRedeem` all call `_checkpoint()` which reads `totalAssets()`, so etch a baseline in `setUp`, not only in the valuation tests, or every state-changing test reverts with a bare `EvmError: Revert`.
- To prove per-LT dex routing, use a mock that decodes `(uint32 dex, address user)` and returns a different accountValue per dex. A constant mock cannot distinguish a correct `perpDexIndex` read from a hardcoded dex 0.
- Public HyperEVM RPC throttles JSON-RPC batches: chunk to about 15 calls, retry, and drop responses whose id is null. An empty result set usually means the batch was rejected, not that the calls reverted.
- The repo interface can lag the deployed surface (a 4-arg `mint` overload, a struct return value, a ReferralsV2 interface that is absent from the tree). Define a minimal local interface in the test file with only the functions the test calls; importing the stale repo interface fails to compile the calls the deployed version actually exposes.
- `vm.expectRevert()` with no selector passes on ANY revert, including the un-etched-precompile decode failure, so a negative test can go green for the wrong reason. Assert post-state as well (no shares minted, no token moved), and etch baseline mocks in `setUp`.

## Edge cases and their expected behavior

- `accountValue < 0`: the handler returns 0. No underflow and no revert, but bad debt contributes zero NAV, so the last redeemer absorbs it. Record it as policy, not a code bug.
- `spot.hold > 0`: `spotUsdc` counts `total`, not `total - hold`. USDC locked in spot orders is still owner equity, and redemptions pay from the EVM base balance, so counting it is not a valuation gap by itself.
- Market id mapping: a leveraged-token factory commonly maps `marketId >= 100000` to `dex = (marketId - 100000) / 10000` and rejects the 100000 to 109999 gap. Verify both `perpDexIndex()` on the instance and the factory's create guard. Two index spaces coexist: `perpAssetInfo` takes the global perp index (`dex * 10000 + asset`, so market 110080 probes 10080), while `accountMarginSummary` takes the dex index (1). Decode `perpAssetInfo`'s `coin` and match it to the token's name before trusting a create or valuation path; the wrong index reads a different asset without reverting.
- Deprecated dex-0-hardcoded getters (`hyperliquidUsdc(user)`, `marginUsedUsdc(user)`): grep every in-scope caller. If only out-of-scope helpers use them, the live valuation path is safe.

## Async redemption (prepare / execute / cancel)

- `prepareRedeem` escrows shares in the contract and records `userCredit` plus a queue entry; an executor role (`GlobalStorage.isExecutor`) executes and pays; the user can cancel after a fixed delay (commonly 1 hour).
- Test matrix: execute pays and clears credit and queue; a second execute returns `wasExecuted = false`; cancel before the delay reverts with `CancelDelayNotElapsed`; cancel after the delay returns the shares and clears both credit and queue; a user repeated in the batch is a no-op on the second pass.
- Set the executor on the fork by pranking the GlobalStorage owner (usually a Safe): that is test setup, not an exploit. Say so in the report.

## Streaming fee and checkpoint

- Formula: `periodFee = totalAssets.mul(streamingFee).mul(targetLeverage).mul(elapsed/365 days)`. A 5x token at 2 percent charges roughly 10 percent a year on NAV, so compare against the double-mul floor exactly (`(nav * sf / 1e18) * lev / 1e18`), not an approximate.
- Dust banking: when `periodFee` rounds to 0 the checkpoint is not advanced, so the time accrues. Prove both halves: a 1-second warp leaves `lastCheckpoint` unchanged, a 1-year warp advances it and pays.
- Roll the checkpoint first by pranking a real registered agent (`agents()` entry) to call `checkpoint()`; otherwise the first measurement includes the token's historical accrual instead of the period under test.
- The fee is paid from the EVM base-asset balance. A token whose liquidity is all bridged to core makes the fee transfer revert and blocks mint/redeem until an agent bridges back; record that as an operational liveness assumption, not a finding.
- `blockBridging[block.number]` offsets the same-block double count only. Cross-block bridge settlement cannot be exercised against a precompile mock; leave it as residual.
- Take the treasury balance snapshot AFTER funding the payer. Reading it before a `transfer` out of the treasury and then asserting a positive delta underflows by the funding amount and reads like a contract bug.

## Referral-volume integration: prior-art trap

When a token records referral volume on mint and redeem, read the audit's remediation text before rating anything:

- Crediting volume to the funded recipient (`to_`) is the audited fix for "volume is credited to msg.sender, so integrators absorb their users' volume". A deployed behavior that looks like a fresh deviation can be that fix applied verbatim.
- Gifting volume by redeeming to a fresh address that then clears the code-creation threshold is a direct consequence of the audited fix, so it is prior art, not a submission. Test it anyway and file it under verified behavior.

## Provenance

The live implementation can be newer than the public repo and still verified on the explorer. Pull each implementation's own compilation closure with the Etherscan-family `data-cname`/`data-csource` recipe in `deployed-source-provenance.md`. If Factory, GlobalStorage and the handler diff to zero against repo HEAD and only the token differs by a few dozen lines, the live delta is that one file, and the audits' scope sections decide whether the delta was already reviewed.
