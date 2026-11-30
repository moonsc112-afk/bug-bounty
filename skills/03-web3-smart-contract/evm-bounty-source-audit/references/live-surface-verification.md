# Live surface verification (diamonds, oracles, liveness, PoC portability)

Use after the source audit and before filing, when the target is an upgradeable or diamond deployment and the report needs proof that the live surface matches the repository.

## EIP-2535 diamond surface

- Pull the selector map from the proxy: `cast call <diamond> "facets()((address,bytes4[])[])" --rpc-url <rpc>`. Parse the `(facet, [selectors])` pairs in Python; count unique selectors and print duplicates (a selector mapped to two facets is a collision, not cosmetics).
- Check for `diamondCut` (`0x1f931c1c`) and for every helper selector you plan to call. Compute a helper's selector with `cast sig "seedClasses(address[])"`; an upgrade-initializer contract that is not in the facet list is not callable through the proxy, so its lack of modifiers is not an exposed entry point.
- Read `owner()` and `pendingOwner()`; the owner must be the expected multisig with no pending transfer.
- Byte-compare each live facet with the repo artifact: `cast code <facet>` versus the artifact's `deployedBytecode.object`. A tail-only difference at `len - 43` bytes is the CBOR metadata hash; compare the common prefix and treat the logic as identical. A difference before the metadata tail is a real code mismatch and reopens the audit.
- Diff the live facet address set against the release manifest (`protocol-config/<chain>/releases/v<version>.json`) and `versions.json`. A facet registered on-chain but absent from the release table means the diamond was upgraded after that release. Fetch its source (Sourcify/Blockscout), record verified or UNVERIFIED, and compare length and selector map with the repo. Scope any "deployed == audited source" claim to the diamonds that still match, and re-run the PoC at a post-upgrade block before filing. Why: the release JSON lists the set at release time, not the current one, and an unlisted facet can be unverified code no audit covers.

## Cross-chain runtime body match

When an implementation address is deployed on several chains with chain-specific immutables, raw `cast code` output is not a source-match gate: registry, owner, voter and gauge addresses differ per chain, and the solc metadata footer can differ between patch versions.

1. Fetch `eth_getCode` for the address on every chain and the artifact `deployedBytecode.object` from the local build.
2. Zero every `deployedBytecode.immutableReferences` range on both sides, then strip the CBOR metadata tail: the last two bytes encode the metadata length, so remove that many bytes plus the two length bytes.
3. Compare the remaining body byte-for-byte across all chains and against HEAD. Record body length and metadata tail per chain.
4. A footer ending `24 0033` live versus `25 0033` local is solc 0.8.36 versus 0.8.37; treat it as expected metadata, not logic drift, and state it in the report so a raw hash mismatch is not misread as a finding.
5. Body equality proves runtime logic matches HEAD with different immutables. It does not prove constructor args or live role values; read those from live getters separately.
6. If the canonical RPC for a chain is unreachable from the host, use an independent public RPC, verify `eth_chainId` and `eth_getCode` there, and record the endpoint plus chain ID in the artifact. The fallback provider becomes a stated trust assumption, not evidence of a different chain.

Why: a multi-chain fleet can share addresses while carrying different immutable configuration, so a raw hash comparison manufactures source drift and reopens an already closed audit.

## Oracle staleness / cadence

- Read the getters and the implementation slot (EIP-1967) before designing a staleness test. If the oracle is pure `view` over live token supply and has no cache, update function, timestamp, or heartbeat, the cadence class is closed at source: there is nothing that can go stale.
- Pin the implementation: read the EIP-1967 implementation slot (`0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc`), then `cast code <impl>` and compare length plus prefix with the artifact.
- Read the same getter at two blocks (pinned fork block and latest). Values that track state changes prove live reads; identical values across active state would suggest a cache.

## Protocol liveness ("is it still alive")

- Chain head: `cast block-number`, `cast block latest --field timestamp`; compare with today.
- Keeper lag: current epoch index from `getAdjacentMidnightInfo(block.timestamp)` versus the engine's last-distribution index; equal means lag 0.
- Entrypoint smoke test: call the main quote for one unit (for example a 1-tonne retirement quote) and require a non-revert.
- Activity without logs: token `totalSupply()` delta over several days (burn/mint), pool `getReserves()` change, vault balances. Public RPCs rate-limit wide `eth_getLogs` ranges (HTTP 429); when that happens, report activity from supply/reserve deltas and say the log count was not measured.
- Program side: bounty page status and last-updated line, app/website reachable, repo mirror commit count. A release mirror with one commit is not a dead project; judge liveness on chain and on the program page.

## Multi-block PoC and flash-loan composability

- Make the fork block an env override (for example `H2_FORK_BLOCK`) and rerun the same PoC at two nearby blocks; identical numbers are the reproducibility artifact. At a much later block a state-dependent threshold can fire BEFORE the impact leg (drain assert passes, retire never runs), so a failed run is not evidence the exploit still works. Make the threshold an env override, relax it for the head run, and require the full impact asserts (asset delta, retire, restore) to execute; report the measured discount as a dilution bound, never the threshold failure as a regression.
- Flash-loan test: a mock lender transfers the token, calls `onFlash`, and requires repayment in the same transaction. Assert the lender is made whole and the exploit leg still moves the asset. A flash loan cannot manufacture an allocation or a lock; it only removes the funding precondition. Size realism from the live pool reserves before claiming the loan is available.

## Factory-deployed children and live clone parameters

- Enumerate every child before judging a market. `deploymentsLength()` plus `deployments(uint256)` (a public struct array returns a flat tuple in declaration order) and `isDeployed(address)` / `hasCoinDAO(address)` map the family. Batch the per-child getters that decide eligibility and state: `interestModel()`, `collateral()`, `coin()`, `vault()`, `totalPaidDebt()`, `totalFreeDebt()`, `lastBorrowRateMantissa()`, `deployTimestamp()`.
- Match each child address against the program's asset table, not only the factory's `isDeployed` flag. A permissionless factory can spawn third-party markets that are not payable victims; record each child as listed or unlisted in the coverage ledger.
- Read live clone parameters instead of the implementation's constants: `quorumNumerator()`, `quorumDenominator()`, `proposalThreshold()`, `votingDelay()`, `votingPeriod()`, timelock `getMinDelay()` and `hasRole` for proposer/canceller/executor. A prior governance proposal can change them, and a clone initialized by an older factory can carry different values than the repo source.
- Compare quorum against proposal threshold before writing a governance finding. When quorum <= threshold, one proposer holding that stake can pass any proposal; then check the program's accepted-risk paragraph, because a disclosed small-stake control window can cover the entire class.

## Deployment registries and dispatcher wiring

- A first-party address registry that annotates each address with `File.sol@commit (vX.Y.Z)` is the fastest deployment provenance map. Pull it, list the highest live version per component, and compare against the newest audit PDF in the repo's `audits/` directory. A component running a version above the last audit is fresh deployed code; a scope page pinned to an older commit does not cover it. Why: a factory or controller can be pinned at one tag while controllers and facets on another chain run a newer tag.
- A deployed address is not a live surface. For a dispatcher or diamond, read the selector mapping (`getDispatch(bytes4)` or `facetAddress(bytes4)`) for every entry point you plan to hunt. A zero facet means the code is deployed but dormant and cannot carry a payout; do not count it in funds at risk or in the coverage ledger as reachable. Why: scope pages list deployed addresses, and a baked-but-unwired facet looks identical to a live one until the selector map is read.
- Verify the controller actually controls the fund-holding proxy (`controller.proxy()`) and read `controller.beacon()` separately. A registry's shared-beacon constant can differ from the per-deployment beacon a controller uses, so the version comment beside the shared address is not proof for that controller.
- Enumerate role holders through AccessControlEnumerable (`getRoleMemberCount(bytes32)` then `getRoleMember(bytes32,uint256)`) instead of guessing EOAs or multisigs. A single ALLOCATOR or CONTROLLER held by a contract (agent, keeper, router) moves the trust boundary into that contract's own admin and actor set, which becomes the real audit surface.

## Rank live vault children before choosing a PoC

- When a protocol ships a resolver or factory view, enumerate its children and rank by live state instead of the repo's deployment list. For a Fluid-style vault family: `VaultResolver.getAllVaultsAddresses()`, filter `getVaultType(address)`, then `getVaultState(address)` -> `totalSupply` / `totalBorrow` / `totalPositions`. The resolver address is in the deployment manifest; do not guess `totalAssets()` on the vault proxy, which can revert with a custom vault error.
- `cast call` human output appends annotations such as `40000 [4e4]` and `8756... [8.7e21]`; strip `\[[^\]]+\]` before `int()` or `ast.literal_eval`, or use raw JSON output. A filter that calls `.isdigit()` on the annotated string silently returns zero matches.
- Rank in token/share units, not USD. A T4 smart-collateral vault's `totalSupply` is LP-share units; price only the token you can defend and state the assumption. Use the largest funded vault with the fewest positions as the first PoC target, then the largest stable pair as the second.

## Pause state and pause-bypass

Use this when `paused()` is true or the protocol advertises a circuit breaker. A pause is a live-state fact and a source-control question, not a dead end.

- Read `paused()` at latest and at the pinned audit block. If the live value is true, binary search the first true block between the deployment block and head with `cast call <target> "paused()(bool)" --block <n>`; the boundary is the block that contains the state change. Record the first-true and last-false blocks.
- Pull the boundary block with `eth_getBlockByNumber(..., true)` and filter transactions whose `to` is the target, the owner, or the guardian. A direct `pause()` call is not required: a Safe or multisig can call `setPauseFlag(true)` through `execTransaction` -> `multiSend` -> `setPauseFlag`. Decode the outer Safe call, then each MultiSend entry, and map every `setPauseFlag` target. The Safe Transaction Service (`https://safe-transaction-base.safe.global/api/v1/safes/<safe>/multisig-transactions/?nonce=<n>`) returns the decoded `multiSend` payload and the signer set, which is faster and more reliable than hand-decoding nested calldata.
- Record who signed and how many confirmations were required. A pause by owner or guardian is a privileged action; map it to the program's trusted-role clause before treating it as a finding. Check token balances of the paused contract for the supported assets at the block before the pause, the pause block, and latest. Zero balances before and after means no visible drain; do not call the pause an exploit without a transfer.
- Search the repository and public pages for a same-week fix or version bump. A pause followed within a day by a commit that adds a domain binding, signature-format check, or guardian fix is evidence of a precautionary circuit breaker, not proof of an exploit. State the observable facts and label the motive as inference when no incident report is public.

### Pause-bypass matrix

For every contract that inherits the pause guard, list every external/public state-changing function and classify it. A function without `whenNotPaused` is not automatically exposed:

| Class | Check | Typical verdict |
|---|---|---|
| Fund-moving entry | Has `whenNotPaused`? | Missing guard is the finding candidate |
| Callback (`executeAction`, `onSet...`) | Is there a transient/storage `account` or `msg.sender` gate set only by the paused entry? | Direct call reverts before moving funds |
| Config path | Is the caller the Account, owner, factory, or guardian? | Config-only, not a fund bypass |
| Trusted role | Liquidator, creditor, owner, factory | Out of scope under most programs |
| Self-only | Mapping keyed by `msg.sender` | No victim, no fund movement |
| Permissionless allowance | `approveToken`, idle EIP-1271 magic | Check program known-issues and live balances before rating |

- `WITHOUT_PAUSE_CHECK` is not an unguarded function. Read the modifier: a cross-account guard can still call `lock(false)`, which skips only the pause check and still enforces the reentrancy lock and the Account caller. State this explicitly instead of reporting a bare modifier name.
- Separate margin and spot accounts. A margin account's owner `withdraw` can remain open during pause but must still run the health check and auction guard; a spot account has no debt, so an unrestricted owner `withdraw` is by design. Check the account type before calling the missing health check a bug.
- For a paused manager, test the gate at a pre-pause block and the pause state at latest. Pinning latest makes the call revert with `Paused()` before the intended access-control error; pin the pre-pause block for `OnlyAccount`/`OnlyRouter` evidence and use `vm.prank(guardian)` only for a clearly labelled negative control. Never present a guardian-pranked pause as a permissionless exploit.

## Asset allowlist reachability for a pricing or collateral module

A pricing branch that exists in source is not reachable until the deployed allowlist accepts the asset. Enumerate the allowlist directly instead of scanning history:

- For a DEX-pool Asset Module, compute candidate pools from the DEX factory: `cast call <factory> "getPool(address,address,bool)(address)" <tokenA> <tokenB> <stable>` for each major pair, for BOTH `false` and `true`. `getPool` returns the zero address when the pool does not exist.
- Confirm with `cast call <assetModule> "isAllowed(address,uint256)(bool)" <pool> 0` AND `cast call <registry> "isAllowed(address,uint256)(bool)" <pool> 0`. Module and Registry keep separate allowlists; a pool present in one can be absent from the other.
- Do not plan a full-history `AssetAdded` log scan: public RPCs cap `eth_getLogs` ranges by orders of magnitude and the deployment can be millions of blocks old. Candidate enumeration through the factory answers reachability in dozens of calls.
- Record the block number plus both flags. An allowlist that contains only volatile pools kills a stable-pool branch, and vice versa; a branch no deployed pool can enter is not a finding.
- Once reachable, still prove the valuation direction in `oracle-manipulation-bounds.md` before writing a manipulation PoC.

