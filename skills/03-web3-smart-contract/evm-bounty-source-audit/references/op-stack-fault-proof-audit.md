# OP Stack fault-proof audit (factory, anchor registry, dispute games, DelayedWETH)

Topical depth for an OP Stack proof-system pass. Pair with
`op-stack-acceptance-test-poc.md` when a cross-domain PoC is needed.

## Pin the deployed version first

Mainnet proxies can run a major version behind `develop` (a portal at 6.1.0 while develop was
7.9.1; a lockbox at 2.0.0 while develop was 2.1.0). Read `version()` on the proxy, take the
implementation from Blockscout `implementations[0]`, and audit that source. A guard that exists
in `develop` may be absent on chain, and a struct that widened from `uint64` to `uint256`
changes every selector a PoC builds.

## AnchorStateRegistry predicate stack

Four predicates, layered:

- `isGameProper` = registered in the factory + not blacklisted + not retired + not paused.
- `isGameRespected` = `wasRespectedGameTypeWhenCreated()` (creation-time flag, not the current
  respected type).
- `isGameFinalized` = resolved and the finality delay has elapsed since `resolvedAt`.
- `isGameClaimValid` = proper + respected + finalized + `DEFENDER_WINS`.

`setAnchorState` is permissionless but requires `isGameClaimValid` and a strictly higher
`l2SequenceNumber`, so anyone may advance the anchor to a valid game and nobody can move it back.

Checks that pay off:

- Live anchor probe: read `anchorGame()`, then run every `isGame*` predicate plus `status()` on
  it. A claim-invalid anchor is a real state bug worth reporting. All-true plus a root matching
  `rootClaim()` is the healthy baseline.
- `getAnchorRoot()` ignores blacklist, retirement and pause. Blacklisting the current anchor
  leaves its root in force for new proposals until the ASR is upgraded. Guardian-gated, so record
  it as a design note, not a critical.
- `paused()` delegates to `ethLockbox.paused()`. One pause identifier freezes anchor advancement,
  withdrawal finalization and bond claims at once; write impact with that coupling in mind.
- `isGameRetired` uses `createdAt <= retirementTimestamp`, so games created in the retirement
  second retire too (documented, not a bug).

## Bond accounting in the dispute game

Distribution mode is decided at `closeGame`: NORMAL for a proper game, REFUND otherwise.

- NORMAL credits `normalModeCredit[recipient]` via `_distributeBond` exactly once per subgame
  root, at the end of `resolveClaim`, guarded by `resolvedSubgames`.
- REFUND records `refundModeCredit` at deposit time (initialize for the creator, every `move` for
  movers), so the refund total equals deposits without recomputation at close.
- `claimCredit` is two-step: the first call sets `hasUnlockedCredit` and calls
  `weth().unlock(recipient, credit)`; the second zeroes both credit mappings,
  `weth().withdraw(recipient, credit)` (burns the game's WETH and delivers ETH to the game), then
  forwards to the recipient. Reentrancy is safe because credit is zeroed before the transfer.

Assert: the credits of the mode actually used sum to no more than the game's WETH balance, and no
claim is distributed under both modes. A recipient that rejects ETH blocks only its own claim.

## DelayedWETH

- `unlock` has no pause check, `withdraw` does. Every `unlock` resets the timestamp, so adding an
  amount delays the earlier amount too.
- `recover()` sends contract ETH out without burning WETH, so the owner can leave the contract
  insolvent; `hold()` pulls WETH from any account. Both owner-only: trust assumptions, not findings.
- Backing check: `totalSupply() == address(this).balance`. Compare them before believing any
  payout invariant.

## Dormant interop

Feature flags live on `SystemConfig`: `isFeatureEnabled(bytes32("INTEROP"))` and
`"ETH_LOCKBOX"` (selectors `0x47af267b` and `0x54fd4d50` for `version()`; pin them so a watch
script does not need Foundry on PATH). While INTEROP is 0, `ETHLiquidity` and the interop
predeploys hold no funds and cross-chain PoCs have nothing at risk. Watch the flag, the
`ETHLiquidity` balance and predeploy code presence, and alert on change instead of re-polling by
hand.

## MIPS differential fuzz (Solidity vs Go)

The repo ships a native Go differential fuzzer at `cannon/mipsevm/tests/`: the same MIPS state runs in
the Go VM and in the Solidity MIPS64 contract, and any divergence fails the target. Run one target with
`go test ./cannon/mipsevm/tests/ -run '^FuzzStateSyscallMmap$' -fuzz '^FuzzStateSyscallMmap$' -fuzztime 120s`.
Targets: syscall/state (`FuzzStateSyscallBrk`, `Mmap`, `ExitGroup`, `Fcntl`, `HintRead`, `PreimageRead`,
`HintWrite`, `PreimageWrite`, `CloneMT`) plus instruction targets that already ship in
`fuzz_evm_common64_test.go` (`FuzzMulOp`, `FuzzMultOp`, `FuzzMultuOp`). Grep `^func Fuzz` across `cannon/`
before writing a new target; arithmetic coverage exists.
Throughput is about 6k execs/sec, so 120s per target is roughly 700k differential steps. A full pass
(12 targets x 600s, about 2 hours) is roughly 6M differential steps and still soundness evidence, not a
payout claim: to hunt a VM bug, run for hours and add precompile coverage on top.

## Audit-report mining before reading the VM

Official OP Labs reviews live in `docs/security-reviews/` of the monorepo (PDF and MD). List the ones
covering the target area, extract with `pdftotext -layout`, and read the summary tables first. A report
that records 0 acknowledged findings means every finding was fixed, so the only remaining lead class is a
defect in the fix or a variant outside its wording; anything acknowledged is the first thing to test
against the deployed version.

## Bridge auth sweep (one fork suite)

Pin the versions of L1CrossDomainMessenger, L1StandardBridge, L1ERC721Bridge and
OptimismMintableERC20Factory. Resolve the L1CDM implementation through the AddressManager
(`getAddress("OVM_L1CrossDomainMessenger")`), not through Blockscout, which only sees
`Lib_ResolvedDelegateProxy`. Assert in one suite: `otherBridge()` equals the canonical L2 predeploy
(`0x4200...0010` for the standard bridge, `...0014` for ERC721), and `finalizeBridgeERC20`,
`finalizeBridgeERC721` and `relayMessage` all revert for a fuzzed caller, plus `xDomainMessageSender()`
outside a relay. Four cheap negatives close the authorization surface before any token-specific work.

## Permissioned game and portal coupling

- `gameImpls(type) == 0` means that implementation is not registered and cannot be created through the
  factory, whatever its deployed bytecode says; check it before treating a permissioned game as live.
- The permissioned game authorizes with `tx.origin == proposer()` and resolves to DEFENDER_WINS at
  initialize with no bond, relying on the guardian blacklist window before finalization.
- `OptimismPortal.checkWithdrawal` calls `isGameClaimValid(game)` on the game the proof names, not on the
  anchor. That bounds the blacklist-gap note above to proposal construction: a blacklisted anchor does
  not by itself make withdrawals valid.

## Config and admin sweep (versions, owners, pause, newest asset)

Pin the config plane before calling a deployment "unchanged":

- `version()` on SystemConfig (4.3.0) and SuperchainConfig (2.5.0). ProxyAdmin and AddressManager predate
  `version()` and return nothing; record them as legacy contracts, not as broken calls.
- Owners split: ProxyAdmin, AnchorStateRegistry and ETHLockbox shared one owner while SystemConfig had a
  different one. Read `owner()` on each instead of assuming one multisig for the whole stack.
- `SuperchainConfig.pauseExpiry()` was 7,884,000s (~91 days): a pause auto-lifts unless the guardian calls
  `extend`. Read `paused(address(0))` (global) and `isLocalOrGlobalPaused(id)` before diagnosing a paused
  system as stuck, and write the auto-expiry into any incident note.
- Newest asset first: sweep the paid scope for contracts added in the last cycle and review those before
  the long-audited core. `PolicyEngineStaking` (stake-based ordering, 0.8.25, no public audit) was the
  only fresh surface in this deployment; check that every `peData` increase pairs with an equal decrease
  across `stake` / `changeBeneficiary` / `unstake` / `setAllowedStaker`, that state is written before the
  token transfer, and whether `unstake` is pause-gated (users must always be able to exit). A beneficiary
  revoking a staker's allowlist resets `lastUpdate`; the contract documents that as a trust assumption, so
  it is a design note, not a finding.
