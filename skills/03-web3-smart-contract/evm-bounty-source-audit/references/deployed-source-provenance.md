# Deployed-source provenance and bytecode equivalence

Use when a local source tree does not byte-match the deployed implementation, or before claiming any static result or PoC against a deployed address. A finding built from the wrong tree is not a finding.

## Procedure

1. Resolve the implementation behind a proxy with `eth_getStorageAt(proxy, 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc, 'latest')` and take the low 20 bytes. Then `eth_getCode(impl, 'latest')` for the live runtime bytecode.
2. Ask Sourcify for verified source: `https://sourcify.dev/server/v2/contract/<chainId>/<address>?fields=all`, or `?fields=sources` when only the file map is needed. A bare call returns match metadata only; `fields=sources` returns the same `sources` map (path -> `{content}`) without the megabytes of ABI and bytecode, which is the cheap way to pull several handlers in one pass. Accept only `runtimeMatch` and `creationMatch` equal to `exact_match`; a bare `match` means runtime bytes agree but metadata differs, so record it but do not call it exact verification. A 400 for a scope address can mean a proxy without its own verification entry, or simply a contract Sourcify never indexed: check the EIP-1967 slot and query the implementation first, then try Blockscout `https://eth.blockscout.com/api/v2/smart-contracts/<address>` before declaring the source unavailable. Invoke that call with `curl` (a plain `curl` in a subprocess succeeds where a Python HTTP client is rejected on User-Agent) and read `name`, `file_path`, `is_verified` and the ABI function list to identify the contract. When `is_verified` is true, the same response's `source_code` field carries the complete verified source; save it verbatim rather than reconstructing it from the ABI.
2b. For a fleet of in-scope addresses, batch Sourcify `fields=all` and read `proxyResolution` (`isProxy`, `proxyType`, `implementations[]`) instead of assuming each row is a standalone contract. The proxy's own `sources` map is only proxy boilerplate; the business logic lives in the implementation. Follow each implementation address to its own verification entry, dedupe implementations, and record the unverified ones separately. Do not transfer a static or fork conclusion from one proxy to another until their implementation addresses match.
3. Fetch the response with `curl`/`urllib`, not a page-extraction tool: the payload is megabytes of source and an extractor will truncate it into malformed JSON. Save each response verbatim.
4. Rebuild a source tree by merging the `sources` map of every contract under test: key by source path, dedupe identical content, and stop if the same path has two different hashes. If a shared file such as `BoringVault.sol` has two different hashes, do not merge at all: keep one source tree per verified contract so each harness compiles against the version that was actually deployed. Write files with the original paths so imports resolve.
5. Recompile with the exact settings in the response `metadata` (`compiler.version`, `optimizer`, `evmVersion`), not the host project's defaults.
6. Compare compiled `deployedBytecode.object` to `runtimeBytecode.onchainBytecode`. Before comparing, zero every byte range listed in `deployedBytecode.immutableReferences` on BOTH sides, replace any `__$<34 hex>$__` library placeholder with the linked address from `metadata.settings.libraries` (or zero it on both sides when no link is recorded), then strip the CBOR metadata tail. Do not hardcode 43 or 53 bytes: the tail length varies with the compiler version and the `bytecodeHash` setting. Locate the CBOR map marker near the end (`a2 64 69 70 66 73` = `\xa2dipfs`, or the `bzzr0`/`bzzr1` variants), cut from that marker, and record the tail length. Equal prefix means executable code is identical and the fuzz results can be claimed against the deployment. A masked hash match proves logic identity only: decode every masked range in the live code and match it to the expected constructor value (address left-padded to 32 bytes, bytes32 verbatim, uint256 numeric). Zeroing both sides hides a wrong immutable config, so a config claim needs the decoded values, not just the masked hash. Why: constructor-bound immutables and library placeholders are expected differences in an otherwise identical build, so treating them as source drift either rejects a valid deployment or hides a real one.
7. A first difference at or after the CBOR marker is only the metadata hash. A difference before the marker, or a different code length, means the source really differs, unless it lands inside a masked immutable range or a substituted library slot. Do not explain away a settings mismatch: recompile with the deployed metadata's `compiler.version`, `optimizer`, `evmVersion` and `viaIR` before calling it a source diff.
8. Sourcify match labels include `exact_match` and `match`; compare or count the literal value, not only `match`. A bare `match` agrees on runtime bytes but not metadata.

## Exact build: standard JSON outranks a Foundry artifact

A Foundry rebuild with the same source, compiler, optimizer, `viaIR`, and `evmVersion` is still not the reference artifact. Foundry's build pipeline can produce a different byte sequence, commonly a short shift around a library call, while the explorer-verified source is correct. Settle exact equivalence with the explorer's own standard JSON input.

1. Save the complete explorer response. Build `sources` from `file_path` plus every `additional_sources` entry, keyed by its original path. Do not reconstruct the tree from the ABI or a repository clone.
2. Use `compiler_settings` verbatim, including `libraries`, `remappings`, `metadata`, `optimizer`, `viaIR`, and `evmVersion`. Run the same solc binary the explorer reports, with `--standard-json`.
3. Read `contracts.<path>.<Name>.evm.bytecode.object` for creation code and `evm.deployedBytecode.object` for runtime. If the standard JSON output matches live but the Foundry artifact does not, the Foundry artifact is build-path noise, not source drift.
4. Compare runtime after masking `immutableReferences` and the CBOR metadata tail. Compare creation code by prefix: the deploy transaction `input` must start with `evm.bytecode.object`, and the remaining bytes must equal the ABI-encoded constructor args. A creation-prefix mismatch is a source or args problem; resolve it before searching runtime diffs.
5. For a linked library, compile the library from its own verified entry, not from the manager's settings. A manager can be built with `viaIR=true` while its linked library is `viaIR=false`. When a library runtime begins with `73` followed by its own 20-byte address, mask that embedded self-address at bytes 1 through 20 before the metadata and body comparison.
6. Record the standard JSON input/output paths, the solc binary, the masked ranges, and both lengths and hashes. A standard JSON body match is the strongest provenance claim; a Foundry artifact match is only a weaker local check.

## Cross-chain bytecode matrix

When the same address appears on several chains, do not reuse one chain's verification. Run the standard-JSON build once, then produce a per-chain matrix:

1. Fetch `eth_getCode` and the creation transaction for every chain. Same address does not imply same runtime, immutable config, or constructor args.
2. Mask every chain's own `immutableReferences` ranges and the CBOR tail before comparing. Raw code hashes legitimately differ when reward token, factory, emissions handler, or chain-mode immutables differ.
3. Compare the masked **body hash** and length first, then the creation prefix. The deploy transaction `input` must start with `evm.bytecode.object`; the remaining bytes are the constructor args and may differ per chain.
4. Record per chain: runtime length, body length, body SHA-256, creation prefix equality, args length, tx hash, and the standard-JSON input/output path. A single JSON artifact is easier to audit than a prose claim.
5. On a Cloudflare-challenged Blockscout API, fetch the same JSON through the Jina reader (`https://r.jina.ai/https://<explorer>/api/v2/addresses/<address>`) and parse the body; it returns `creation_transaction_hash` and creator data even when plain curl or a browser daemon is unavailable. A browser timeout is not a missing creation record.

Why: a multichain address can carry different chain configuration while sharing identical executable code, and comparing raw hashes either reports false drift or hides a real source difference. `references/live-surface-verification.md` covers the immutable-value side once the code match is settled.

Why: a three-byte difference after a library link read as source drift until the live verified source was compiled as standard JSON and reproduced the runtime exactly. Blaming the source, or auditing HEAD instead of the live tree, sends the whole review to the wrong code.

## Selector-routed modular proxies

Some proxies do not expose one EIP-1967 implementation. An `InfiniteProxy` maps each selector to an implementation and exposes `getSigsImplementation(bytes4)` and `getImplementationSigs(address)`.

1. Compute the selector with `cast sig`, then call `getSigsImplementation(selector)` on the proxy. That return value, not the EIP-1967 slot or the newest artifact, is the live implementation for the function.
2. `eth_getCode` the returned implementation and compare it with the repo deployment artifact (`deployments/<network>/<Contract>.json` -> `deployedBytecode`). Exact equality is the strongest provenance; a constructor-immutable range is the only expected mismatch.
3. A same-length code diff confined to a short PUSH-data range is an immutable. A different code length, or a diff outside the immutable range, is source drift and must be resolved before auditing.
4. A newer artifact at another address is not live because it exists. If no selector on the proxy routes to it, do not treat it as deployed surface.
5. Not every proxy uses the EIP-1967 slot. A custom proxy can return its implementation from storage it owns (for example `_implementation()` reads `IGlobalStorage(<immutable>).ltImplementation()`), so the standard slot reads zero and looks like a non-proxy. Read the few-hundred-byte proxy source first, call the getter it actually uses, and resolve that implementation's own verification entry.

Why: a Fluid Liquidity proxy routed `operate` to UserModule `0x4bdc...`, while a newer `FluidLiquidityUserModuleMainnet` artifact sat at `0x8bd9...` with byte-identical source but no live selector mapping. Auditing the newer address would have produced a correct-looking report against a contract holding no funds.

## Artifact-versus-HEAD trap

A deployment artifact that byte-matches live proves artifact == live, not repo HEAD == live.

1. Resolve the active implementation through the proxy (EIP-1967 slot, `getSigsImplementation`, or the project's router) and compare its runtime to the artifact. Equality closes the artifact-to-live leg only.
2. Fetch the explorer-verified source for that same implementation and save it as the live tree. Do not assume the artifact was built from the current HEAD.
3. Normalize CRLF and diff the live source against HEAD in BOTH directions. A HEAD-only hunk means HEAD is a pending upgrade. A live-only file or hunk means the live branch carries code no public ref contains (a release-branch cherry-pick), so HEAD is NOT a superset and an audit of HEAD misses it. Audit the live tree for payable findings either way; record HEAD-only changes as upgrade-contingent and do not submit them before deployment.
4. Use a missing-getter probe to confirm the ABI generation: call a function that exists only in HEAD and treat an empty revert as "not present in this implementation", after checking the selector on the proxy router.
5. When NO release tag or artifact matches the live runtime, the live build is a later patch that no tag names. Check every candidate tag by hashing `deployments/<chain>/<Contract>.json` `deployedBytecode` against `cast code <impl>`; when all differ, do not pick the nearest tag. Extract the verified `sources` map for each in-scope handler, hash every file against HEAD, and report the identical-versus-differing counts plus the differing file list. That list is the live delta, and a test harness started from a tag exercises code that was never deployed.
6. A Sourcify `sources` map is the compilation closure of ONE contract, not of the protocol. A function with no call site in the withdrawal handler's graph can still be called from the order, liquidation, ADL or deposit handler graph, each verified separately. Pull every handler the flow touches before calling a function dead, a feature absent or a guard bypassed, and apply the same check in reverse when a guard appears in only one graph. Why: a cap helper looked unreachable across one handler graph and the decision flipped on the second, so "no call site" was a property of the bundle, not of the deployment.

Why: a modular proxy's live module matched its `deployments/` artifact exactly, but the artifact embedded a source tree older than HEAD (different math library, pause layout, and a ratio rounding fix). The HEAD audit was valid only for the unshipped upgrade.

## A deployed guard can be inert

A guard present in live source does not mean the risk it checks is reachable. Prove three things before rating it:

1. **A writer exists.** Grep every handler graph for the call site that raises the guarded state. A helper with a definition and no caller is dead code in that bundle, and another branch can wire it while the live build still lacks it. Same for the state itself: a guard reading `lent` or `pendingImpact` is inert when nothing increments them.
2. **The switch is on.** Read the config the guard depends on. A zero factor commonly caps the dangerous branch to nothing: with a lendable cap of zero, positive impact is capped exactly at the pool, so the excess the guard would reject can never be produced.
3. **The zero is real.** Cross-check one key whose value you can obtain independently before trusting a page of zeros (see the key-value probe rules below).

Report the outcome as "deployed but dormant" with the switch value and the missing writer, not as "not deployed" and not as a finding. Why: a guard without a producer reads as a live vulnerability in source and as a false negative in a bytecode-only check, and both mislead the next session.

## Key-value config probes

- Encode the key exactly as the contract encodes it, then validate the encoding against a value you can obtain independently (a pool amount the protocol API reports, a token balance, a known non-zero rate). A page of zeros usually means a wrong preimage, not empty state. GMX keys are `keccak256(abi.encode("NAME"))`, not `keccak256("NAME")`; per-market keys append the market address; some take `(market, token)`.
- Batch JSON-RPC to a public endpoint can return 403 even when single calls work; sequential `eth_call` with a browser User-Agent handles a few hundred reads fine. Print progress so a slow provider does not read as a hang, and cap the scan instead of letting a fleet sweep time out.
- Read one instance's full key set (the guard threshold, the state it reads, the config that bounds it) before scanning a fleet. The layout repeats, so the scan only needs the keys that can move.

## Runtime code length

`eth_getCode` returns a 0x-prefixed hex string, not a byte count. The runtime byte length is `(len(hex) - 2) / 2`; reporting the string length doubles the code size and makes a 19,617-byte runtime look like 39,236 bytes. State the byte length and the comparison basis (full runtime versus immutable-masked) consistently in provenance notes.

## Audited-commit identity (cheap precheck before reading audit PDFs)

When the local repo is shallow/grafted, fetch full history first (`git fetch --unshallow`). Then compare the source BLOB, not just the commit message: `git rev-parse <last-audited-commit>:src/<File>.sol` against `git rev-parse HEAD:src/<File>.sol`. Equal hashes prove the deployed source reviewed locally is the exact code the auditors saw. List `git log --oneline <audited>..HEAD` and `git diff --stat <audited> HEAD` and confirm every post-audit commit touched only `script/`, config or `test/`; if `src/` changed, the audit no longer covers the deployed code and must be re-dated.

This settles the "are the four PDFs even about this code?" question in two commands. Check it before spending time diffing audit editions: duplicate reports that differ only in date and commit hash are TWO documents, not four independent reviews. Extract each PDF with `pdftotext -layout` first and diff the text to find unique reports, then read the summary and scope-exclusions sections of each unique one.

## Dating the live implementation without a build

When the only post-audit change is one file and the question is whether it is
live, date the implementation before compiling anything. Blockscout v2
`/api/v2/smart-contracts/<impl>` returns `verified_at`; compare it with the fix
commit date.

- An implementation verified BEFORE the fix commit cannot contain that fix, so
the live code is the audited version and the commit is an undeployed
improvement. A provenance note is enough; do not spend a byte-diff on it.
- Treat the date as a filter, not proof. Verified-source upload, an upgrade that
  reuses an old implementation, or a later re-verification can all move the date
  away from the upgrade time, so confirm with a masked bytecode compare before a
  report depends on it.
- This decides whether a post-audit delta is attackable surface or a portfolio
  sample, which is the difference between ranking a program as fresh and
  ranking it as densely audited.

## Deployed version drift (run before reading any tree)

- Call `version()` on the implementation behind the proxy and compare it with the
  `@custom:semver` in the repo HEAD. One `eth_call` settles whether HEAD is even the
  deployed code; on live rollup deployments the repo can be a major release ahead.
- When the strings differ, walk the file's history and fetch the file at each commit
  until `@custom:semver` matches the deployed value (`git log --follow -- <path>` in a
  full clone, or the commits API `?path=<path>` plus a raw fetch at each sha). That
  blob is the audit target. Diff it against HEAD to size the delta, which is often a
  single guard, and read the deployed copy, not HEAD, when judging exploitability.
- A missing getter is a second version probe. `staticcall` the getter you expect
  (for example `bridgeHook()`) and treat a revert with no data as "not present in this
  implementation". Confirm against the deployed `abi` field from Blockscout before
  concluding a feature is absent rather than dormant.
- Build calldata from the deployed ABI, not from the repo's types: a struct field that
  widened (`uint64` to `uint256`) changes the selector, and the proxy fallback then
  reverts with empty data.
- Read a version constant (`ERC712_VERSION`, `version()`) and two named features before
  choosing an audit to trust. A live build can be OLDER than both HEAD and the newest
  audit: if the live source lacks a whole feature family that HEAD has, the newer audit
  covers code that is not deployed. Map the live version to the older audit and state in
  the artifact that the newer audit is upgrade-only. Why: a repo with a fresh 2.0.0 audit
  can sit behind a live 1.1.0 build that has no transfer-authorization or queue surface,
  so auditing HEAD answers a question the target does not ask.

## Explorer quirks and diamond staleness

- An explorer's verified contract name and compiler badge can describe a different address or a stale index. One Blockscout page showed `StubContract` compiled with solc 0.8.7 for a runtime whose CBOR tail encoded `0x081900` (0.8.25). Decode the tail (`64736f6c6343` plus three version bytes) and compare it with the page before trusting the record; on a mismatch treat the explorer entry as unreliable and pull source another way rather than auditing the named file. Source retrieval is not closed until the metadata agrees with the page.
- Etherscan V2 `getsourcecode` returns `SourceCode` as standard-json wrapped in one extra brace pair. Strip one leading and one trailing brace before `json.loads`; a parse failure here does not mean the contract is unverified.
- Explorer verification can lag a diamond's live facet set. Enumerate `facetAddresses()` and call a getter that exists only in the new feature; a non-zero result proves the feature is live even when the verified `System.sol` still lacks the new fields. Do not conclude the feature is undeployed from stale verified source alone.
- When live facet bytecode does not match local `deployedBytecode`, report that as a provenance caveat rather than a bug: compiler settings, library linking and dependency versions can all differ. Use on-chain behavior getters for liveness and reserve byte equality for claims that need exact source equivalence.

## Reading constructor config with no public getter

Upgradeable contracts often expose no getter for `endpoint`, `accountingReceiver`, or role addresses. Read the ERC-7201 namespace slot constant from the source, then `eth_getStorageAt(proxy, slot + fieldOffset, 'latest')` walking the struct field order. Remember Solidity packs a trailing `uint32` into the same slot as a preceding `address`: parse both out of one 32-byte word. Verify the result against a known on-chain value before trusting it.

## Constructor args with no deployment record or getter

Use when a manager or contract exposes immutables only in runtime code, the repo's `broadcast/` or deployment JSON has no constructor args, or the fine-grained live config is itself part of the audit.

1. Ask the explorer address API for `creation_transaction_hash`, `creator_address_hash`, and `creation_status`. For a Cloudflare-blocked Blockscout host, open the same API URL in a real browser and parse `document.body.innerText`; a blocked CLI is not a missing record.
2. Fetch the creation transaction and require `to == null`, receipt status 1, and `receipt.contractAddress == target`. For a direct deployment, `input` is the creation bytecode followed by the ABI-encoded constructor args.
3. Decode the tail using the source constructor's exact arity and order: take the last `N * 32` bytes for N static args, or decode the full ABI tail when the constructor has dynamic types. For address args, require 12 zero bytes followed by the 20-byte address; a shifted word or a non-zero prefix means the wrong constructor or an encoded tuple.
4. Validate each decoded address rather than trusting the count: `eth_getCode` must be non-empty for contract roles; query `name()` and `symbol()` on token, NFT, or wrapper args; verify wiring such as `positionManager.factory() == cLFactory` and `factory.poolImplementation() == poolImplementation`. Classify owner and guardian proxies with `getOwners()`, `getThreshold()`, and `VERSION()`; a 171-byte runtime that answers those getters is a Safe proxy, not an EOA.
5. Compare every dependency address with the scope manifest. An in-scope manager can accept an out-of-scope wrapper or factory; record that as a trust boundary and residual surface, not as a finding by itself.
6. Record the creation tx, block, decoded args, byte lengths, and the chain-specific differences in one artifact. Only after this can a runtime body match be described as source plus config evidence.

Pitfalls:

- A factory or CREATE2 deployment has a non-null `to` and no constructor args in the top-level input. Trace the factory's internal create, read its deployment event or broadcast `additionalContracts`, or decode the factory's deploy calldata; do not take the last words of the factory call as constructor args.
- Proxy constructors encode proxy-admin and initializer bytes, not the implementation's constructor. Resolve the implementation and decode its initializer or verified source separately.
- `creation_transaction_hash` can be absent for an old or unindexed contract. Fall back to the contract's first transaction, the factory event, or a trace; do not label the contract unverified from the address API alone.
- Same address on several chains can carry different factory, reward-token, or wrapper addresses. Decode each chain separately; the body match section in `references/live-surface-verification.md` proves logic, not configuration.

## Fork test for a cross-chain compose handler

- Build the LayerZero compose message in the codec's order: `nonce(8) || srcEid(4) || amountLD(32) || composeFrom(32) || composeMsg`, where `composeMsg = abi.encode(SendParam, minMsgValue)`.
- Fund the composer through its real roles rather than guessing storage slots: have the accounting receiver mint to the vault, then prank the vault to transfer the OFT to the composer.
- For `lzReceive` tests on an OApp, call `setPeer(srcEid, sender)` on the receiver first. `_getPeerOrRevert` otherwise reverts `NoPeer`, which reads as a broken message path rather than a missing setup step.
- `vm.prank(endpoint)` and call `lzCompose` with the real endpoint address read from storage. This exercises the composer's `msg.sender == endpoint` guard; it does not exercise the endpoint's own validation. Say that limit in the report.
- Assert the downstream effect, such as shares credited to the intended recipient, and add a negative test that a non-endpoint caller reverts.

## Fork test for a backend-signed quote flow

When an entrypoint verifies an EIP-712 signature from an off-chain signer whose key you do not have, do not skip the flow or stub the verifier. On the fork, `vm.prank(owner)` the admin setter that rotates the signer to `vm.addr(TEST_PK)`, then build the digest exactly as the contract does (its type hashes, its `hashQuote` getter, and a live-computed domain separator), sign with `vm.sign(TEST_PK, digest)` and pass `abi.encodePacked(r, s, v)`. Change only the signer key so the test still exercises the real role configuration, and state that substitution in the report.

Public RPCs commonly reject historical-state requests with an archive-token error. For a state-dependent fork test that does not need a particular block, call `vm.createSelectFork(url)` with no block number instead of pinning one; this avoids the archive requirement while still running against live state. Record the block Forge reports in the test output so the result remains reproducible.

For a settlement path, capture token balances before the submit, not before the fill: the submit already moves the offer asset, so measuring afterwards silently drops the deposit leg. Simulate any per-call allowance the privileged manager normally grants with `vm.prank(sourceAddress)` on the token's `approve`, and set it to the exact fill total. An allowance larger than the filled amount tripping a residual-approval guard is confirmation of the invariant, not a bug.

## Historical state and source-less targets

- When the hypothesis depends on a particular historical block, probe several RPC providers concurrently with `eth_getCode`/`eth_call` at an old block to find one that actually serves archive state; answering `eth_blockNumber` does not prove archive access. If its logs endpoint rate-limits, reconstruct candidate blocks with state scans: call a view getter at sampled blocks and narrow the range around a transition instead of relying on event logs. Record the provider and the block in the evidence file.
- For a deployed contract with no verified source, triage read-only instead of guessing: fetch runtime code, run `evmole analyze --file <code.hex>`, resolve selectors against 4byte, then use `eth_call` on view and privileged entry points from a random EOA to map role gates. A revert carrying an AccessControl custom error or an only-provider error is a negative result: label the surface role-gated and do not spend audit time on a permissionless hypothesis.

## No verified source anywhere: attribute by compiling history

When Sourcify and Blockscout both lack a live implementation, do not stop at
"unverified" and do not claim source identity from a selector match. First check
the protocol's SIBLING repositories under the same org: an unverified helper is
often committed in another product's repo rather than in the target's own
history. Grep every org repo for the contract name, compile that one file with
its real imports and the deployed compiler settings, strip the CBOR tail, and
compare. Full-length equality is `MATCH_EXACT`; equality everywhere except
20-byte address constants is `MATCH_AFTER_MASK`, with the differing offsets
listed as constructor or immutable injection. Set the
fork project's `evm_version` to the deployed chain's active version first: BSC
proxies that use PUSH0 need `cancun`, and `paris` aborts with
`EvmError: NotActivated` before any test logic runs.

1. Fetch the live runtime with `eth_getCode` and extract the CBOR metadata tail.
   Decode the IPFS hash from the metadata bytes and try
   `https://ipfs.io/ipfs/<CIDv0>` for the exact source or metadata bundle.
2. List every revision of the candidate source file in the full clone:
   `git log --all --format=%H -- <path> | sort -u`, then export each blob with
   `git show <commit>:<path>`.
3. Compile each blob with the deployed settings, mask every
   `immutableReferences` range and library placeholder, strip the CBOR
   metadata tail at its marker, and compare runtime bytes. Exact bytes win.
4. If no exact byte match, compare dispatcher-aligned function-body spans:
   build the selector-to-offset map on both sides and compare body length and
   bytes. A length change in one function is a real code difference; a
   metadata-only difference is not.
5. Report the strongest label actually achieved: `MATCH_EXACT`,
   `MATCH_AFTER_MASK`, `SELECTOR_MATCH`, or `UNKNOWN`. Never upgrade
   `SELECTOR_MATCH` to "the deployed source is X".

Why: an unverified implementation still has a source somewhere (a past commit,
a private branch, or IPFS metadata), and the gap between "same selectors" and
"same code" is exactly where a false provenance claim enters a report.

## Is the live source even in the repo? (history-membership test)

A source diff against HEAD only tells you the deployment is stale. To distinguish *stale build* from
*off-repo code* — the only version worth reporting — test membership in the full history.

1. Fetch full history first. A shallow clone makes this test return a false negative for every contract:
   `git rev-list --all --count` of 1 means `git fetch --unshallow` before anything else.
2. Normalise each historical blob (strip comments, blank lines, CR) and hash it, then take the newest
   commit whose hash equals the live verified source. That commit is the deploy point.
3. `git log <deploypoint>..HEAD --pretty='%h %ad %s' -- <path>` is the exact set of changes live code
   does not have. Read that list, not the raw diff: commit subjects mark what is behavioural (`fix`,
   `🐛`, `♻️`) versus `pragma`/`lint`/`fmt` noise.
4. `NO_MATCH_IN_HISTORY` on a verified contract means the deployed code was never committed. Treat that
   as a serious provenance finding, but only after unshallowing.
5. When no commit matches but Sourcify returns the full `sources` map, reconstruct the live tree from the verified source closure of every in-scope implementation, merge files by path, remove the repo test tree, and build with `forge build --skip test --skip script`. Audit that reconstructed tree. Record `NO_MATCH_IN_HISTORY` as provenance, not as a reason to stop; a repo snapshot newer than the live build is not the paid code.

Why: this turns "two years behind HEAD" from a scary 89-line diff into the single owner-only guard that
actually differs.

## Pinning optimizer runs from code length

When the repo does not record deployment settings and the target is unverified, compile the same file at
several `--optimize-runs` values and compare **runtime code length**, not the hash. The runs value that
reproduces the exact live length is the deployment setting; only then does a byte comparison mean
anything. A same-length diff whose first divergence sits at the CBOR marker (`a2 64 69 70 66 73` or
`a2 65 62 7a 7a 72 30`) is metadata-only — executable code is identical. A same-length diff before the
marker is real drift.

## Selector coverage when the canonical repo omits a legacy file

A V2 repo can drop the legacy contracts that still hold funds (market, attestation, vote, old vouch). Do not conclude the legacy source is unavailable because the current repo lacks the file; pull the audit-era repo or ABI and compare its function selectors against the deployed runtime.

1. Compute every selector from the audit-era ABI or source with `cast sig`, then collect the deployed `PUSH4 <selector> EQ` dispatcher entries (`scripts/evm_dispatcher_selectors.py`). Ignore non-selector PUSH4 constants such as `4e487b71` (Panic) and embedded code runs.
2. 100% selector coverage proves the function surface, not exact source. Label it `SELECTOR_MATCH`; never upgrade it to `MATCH_EXACT`.
3. A different runtime length with 100% selector coverage is usually optimizer or settings drift, or a newer/older source revision, not a missing function. Audit the logic from the matching source and state the provenance label in the artifact.

Why: a legacy file that compiles to a different length can still expose the same live API, and a repo that omits the file entirely can still be audited from its audit-era ABI; selector coverage is the cheap bridge between the two.

Count the unknown selectors before reading any code: extract the deployed dispatcher, compute every selector from the repo ABI, and the residue is the new public surface. One unknown selector out of 44 pointed straight at a new `mint(...,string)` overload that the verified source confirmed; zero unknown means the repo ABI still describes the live API even when the version string and code length differ.

## Same address on several chains is not the same code

Manifests listing one address across Base/Optimism/Unichain invite the assumption that code is shared.
Check per chain with `compilation.compilerVersion` plus `compilation.fullyQualifiedName`: the identical
address can carry a 2024 compiler generation on one chain and a 2026 generation on another, with
different runtime lengths. Report it as an audit-surface observation, then check whether the older
generation is missing a behavioural commit before calling it a vulnerability.

## Toolchain gotchas that read as "unverified" or "no history"

- Sourcify v2 rejects `match` inside `fields` (HTTP 400); `match` is always returned. `fields=all` is the
  simplest correct call, and `runtimeBytecode` comes back as an object, not a string.
- Querying an address on the wrong chain returns 404, which looks exactly like "not verified". Confirm
  the chain before recording a contract as unverified.
- On Windows, MSYS `git` (`/ucrt64/bin/git`) cannot be launched from a Python `subprocess`
  (`WinError 5: Access is denied`) even though it works in the shell. Use
  `C:/Program Files/Git/cmd/git.exe`.
- `solc-select install 0.5.16` drops an extensionless `solc-0.5.16` binary; point subprocess at that
  exact path, not `solc-0.5.16.exe`.

## Etherscan-family explorer: verified source from the address page HTML (no API key)

When Sourcify 404s and the Blockscout API needs a proxy or a key, the Etherscan-family page (HyperEVMScan, Basescan, Arbiscan) still ships the whole verified source inline:

1. GET `https://<explorer>/address/<address>#code` with a browser User-Agent. The page is ~1 MB when verified.
2. Each file is an input attribute pair: `data-cname='<path>' data-csource='<html-escaped source>'`. Match with `data-cname='([^']*)'\s+data-csource='([^']*)'` under DOTALL, `html.unescape` each body, and write files under their original paths so imports resolve. One page yielding 30 to 45 files is normal.
3. That bundle is the compilation closure of ONE contract, not the protocol. Fetch each in-scope implementation in its own pass (Factory implementation, GlobalStorage, Handler, Referrals, token), then diff each tree against the repo separately: byte-identical files plus one changed file is the real delta and the audit queue.
4. The page also settles compiler and settings: the badge carries `v0.8.28+commit...` and the embedded metadata JSON carries `optimizer` / `runs`.
5. Verified source plus an explorer that lags the repo is the normal case for a shipped-once repo whose live build is newer than HEAD: the live delta is what the program pays for, the repo is context only.

## Blockscout: pull the full verified bundle through a browser download

When the explorer is behind a Cloudflare challenge, `curl` returns the challenge HTML and the browser `js()` evaluation has a short timeout, so a 400KB `smart-contracts` JSON cannot be returned through one evaluation. Save it to disk from the browser session instead.

1. Navigate to the explorer origin first: open `https://<explorer>/address/<proxy>` and wait for load. A relative `fetch('/api/v2/...')` from `about:blank` fails to parse.
2. In `js()`, fetch `/api/v2/smart-contracts/<implementation>` from that origin and build a bundle from `source_code`, `additional_sources`, `compiler_version`, `optimization`, `evm_version`, and `constructor_args`. `additional_sources` is an ARRAY of `{file_path, source_code}`, not a path-keyed map; read those fields, not the object keys.
3. Gzip the JSON with `CompressionStream('gzip')`, base64 it, and store it in `window.__b64`. Splitting the base64 with `window.__b64.slice()` avoids returning the whole payload through the model.
4. Before triggering a download, set the browser download directory: `cdp('Browser.setDownloadBehavior', behavior='allow', downloadPath='<absolute dir>', eventsEnabled=True)`. Then build a `Uint8Array` from the base64, wrap it in a `Blob` with `type:'application/gzip'`, and click an `<a download='bundle.tar.gz'>`.
5. Read the downloaded file with normal file tools, `gzip.decompress`, `json.loads`, then write `source_code` plus every `additional_sources[i].source_code` under its original `file_path`. The saved length must equal the API's `gz_len`; a short file is a truncated download, not a source difference.
6. Keep each `js()` call to two or three fetches. A loop over eight ranges exceeded the 5s evaluation timeout; persist accumulated state in `window.__...` and split the work across calls.

Why: a Cloudflare challenge and an evaluation timeout both look like "source unavailable", while the browser already has a session that can hand the exact verified bytes to disk.

## Pitfalls

- A Sourcify 404 for one live instance does not end fleet provenance: Blockscout v2 `is_verified` plus `additional_sources` carries the full import graph. Hash the exact in-scope source file from that bundle and compare it with an `exact_match` sibling; an identical hash is the citable provenance for the instance that Sourcify lacks.
- When a program scope is a family of markets sharing a wrapper or oracle, hash the deployed source file per instance before transferring any static or fork result. Identical hashes let the conclusion transfer, a different hash reopens that instance. Record the per-instance match level (`exact_match` versus `match`) beside the hash. Why: exploitability is source-specific, and a fleet sweep otherwise silently generalizes from the one deployment that was actually tested.
- Same solc version with a different metadata hash is a different source, not an optimizer setting. Do not explain it away and proceed.
- `web_extract` silently truncates large JSON responses into a head/tail string that cannot be parsed; use a direct HTTP client for source and bytecode payloads.
- A verified source for one chain does not transfer to another chain's deployment of the same protocol. Repeat the bytecode check per chain even when the labels and addresses look familiar.
- A Sourcify `sources` map is the compilation closure of the target, not a full repository. Proxy bases such as `Proxy.sol` or `ERC1967Proxy.sol` are commonly absent, so a harness cannot import them: write a minimal inline EIP-1967 proxy (ERC1967Utils slot plus a delegatecall fallback) instead. The same rule applies to hand-written mocks: an ERC4626 mock must also pass the ERC20 name/symbol constructor args, or the build fails on an indirect base rather than on the code under test. Copy stub signatures exactly from the interface file: a Solidity enum ABI-encodes as `uint8`, so substituting `bytes32` changes the selector and makes handlers revert before reaching the code under test. Confirm non-zero handler call counts after every campaign.
- State plainly which paths the fork test covers and which it does not; a pranked endpoint is not end-to-end cross-chain delivery.
- Compile each implementation from its own verification entry, not from a dependent's bundle. A token or proxy's verified `additional_sources` can embed an older copy of a dependency (observed: a token bundle carried a GaugeVotes version missing `balanceOf`, while the deployed GaugeVotes implementation matched its own newer source). The dependent's runtime code is still the dependent; the embedded dependency copy is metadata only, so do not audit or report the stale copy as the deployed dependency.
