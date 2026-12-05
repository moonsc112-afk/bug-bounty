# Partial recon negatives

Pass-1 leads kept here so the verdict register stays under its size limit. These are PARTIAL recon
negatives, not full target closures. Do not re-run pass 1 without new code or a newly resolved scope
question.

## USDT0 (Immunefi)

`E:/audit/usdt0/PASS1-RECON.md`, guard `E:/audit/scope-programs/usdt0.md` (4 unambiguous addresses, 0
parse errors). Ethereum OAdapterUpgradeable `0x6c96de...` is a thin LayerZero OFTAdapter holding
3,768,925,328,571,754 USDT; destination Arbitrum OUpgradeable mints only through token
`onlyAuthorizedSender` with live `oftContract()` == the scope OApp. `lzReceive` checks endpoint and peer.
No unbacked-mint path found on the two representative legs. 35 of 47 scope assets and multi-chain
addresses with ambiguous chain assignment are NOT covered.

## Cap (Sherlock #114)

`E:/audit/cap/PASS1-RECON.md`, guard `E:/audit/scope-programs/cap-sherlock.md` (repo-path scope, empty In
Scope). Repo HEAD `695c828` matches remote main; npm install + forge build green; Slither 348 contracts /
110 results ALL INFO (`E:/audit/cap/slither-pass1.txt`); partial Forge run 5 passed on a 128,000-call
Vault invariant before the 600 s local timeout. TVL $139.2M on 23 Nov 2026, down 31.6% in 30 days, inside
the Spark/Compound peer range. Max reward needs ~$10M funds at risk at the 10% formula, arithmetically
reachable. Full suite is the cloud-offload candidate.

## Hyperlane (Immunefi)

`E:/audit/hyperlane/PASS1-MAILBOX-RECON.md`, guard `E:/audit/scope-programs/hyperlane.md` (12 Arbitrum
entries). Mailbox proxy `0x979Ca5...` impl `0x4826ce...` matches scope. `process()` checks version,
destination and delivered id before ISM verification, writes effects before interactions; setters are
onlyOwner. Default ISM `0xE09D...` is unverified on Sourcify with `moduleType()==2` and is NOT on the
rendered scope list. That ISM, not Mailbox, is the next target.

## BlazePhoenix (contracts)

Master index for every BlazePhoenix memo and the reopen conditions: `E:/audit/blazephoenix/INDEX-2026-12-01.md`.
Session closed 1 Dec 2026 with eight surfaces negative and no submission; read the index before re-running any
check below.

`E:/audit/blazephoenix/PASS1-RECON.md`. Five repos cloned, heads 20-23 Nov 2026. Staking suite: 567 PASS /
0 FAIL in the first 600 s plus all 12 remaining files re-run individually with `Suite result: ok`;
Slither 9 contracts / 161 results ALL INFO. `test/formal/MathLibFormalSpec.t.sol` uses Halmos `check*` and
was NOT run. Author claims 2,074 tests pass at DEX commit `b9db56d` and 62 Hall-of-Fame credits. First-party
conflict: campaign page and DEX SECURITY.md say payout after 15 Dec 2026, staking SECURITY.md lines 110-112
say after October 2026. BZPX had USD 0.00 on Basescan and no indexed GeckoTerminal pool, so reward value is
unpriceable. Draft clarification emails:
`C:/Users/TUF-GAMING/Documents/draft-pertanyaan-polymesh-blazephoenix-2026-11-23.md`.

## BlazePhoenix hostile token hook

`E:/audit/blazephoenix/HOSTILE-HOOK-NEGATIVE-2026-12-01.md` and `HOSTILE-MATRIX-EXTENT-2026-12-01.md`. Hypothesis: a token that runs code on
`transfer`/`transferFrom` reenters the Router mid-swap. Closed by design and by the project's own regression
suite, rerun at HEAD `6387350`: `HostileTokenRowsByDoor` 44/44 (47 hostile rows x 6 venue kinds x 4 doors),
`HostileTokenDoorGuards` 13/13, `V4LockedRegionReentrancy` 1/1, `ReentryFromTheOutputTransfer` 1/1, 59 tests
0 failures. All four value doors carry `whenLive nrEntrant` (Router 441/461/516/555); `selfExecutePrePulled` is
self-only (602), `unlockCallback` requires the V4 manager (2181), `claimFee` is locked, `moveTreasury` is
self-slot. Reopen only for a new fund-moving door without the lock, a venue kind outside the matrix, or a
callback that moves funds outside the locked region.

## BlazePhoenix non-standard token parity

`E:/audit/blazephoenix/SDK-API-PARITY-NONSTANDARD-2026-12-01.md`. X-Ray (SDK's own instrument, tier A:d4) over
candidates found one non-standard token with a live route: gELON on Base, reflection/over-credit. SDK and API quotes
agree within block drift (0.04%), same 2-hop route, same floor rule. A pinned `eth_simulateV1` of the SDK calldata
returned 1.529269854293052010e18 and the recipient's balance delta was identical, 1.0017x the quote, above minOut.
No taxed token with liquidity above USD 20k exists on Base by name search, so fee-on-transfer could not be measured
live. Structurally closed: `BlazePhoenixRouter.sol:1646-1652` measures the recipient delta and reverts when
`delivered < userMinOut`, and `1672` republishes the floor net of both taxes. Quote basis is `preview`, not a net-of-tax
promise, so the residual gap (delivered between minOut and quote on a taxed token) is token behaviour, not a false claim.

## BlazePhoenix web, MCP, SDK

`E:/audit/blazephoenix/web-scope.json` and `E:/audit/blazephoenix/WEB-P3-LEDGER.md`, raw live probes in
`E:/audit/blazephoenix/web-evidence/`. Eight coverage classes recorded, no payable finding. 15 Worker API
paths, 5 hosted MCP tools (all pure, no RPC or signing), 8 local MCP tools, SDK `verifySwapExactIn` and
Worker `decodeQuote` both verify calldata field by field. No object/role/authz surface exists, so the authz
matrix is N/A with evidence. `Access-Control-Allow-Origin: *` on read-only JSON with no cookies is not a
finding. `/api/verify` takes only a fact id from the caller; the RPC URL comes from committed `/facts.json`,
not from HTTP input. Observation, not payable: `quoteCacheKey` omits `nativeIn`/`nativeOut`, but
`cachedExec` is only used by `handleQuoteFirstParty`, which the Worker never routes. Not covered: website
with no published source, off-repo build of `/facts.json`, Halmos `check*` suite, Certora and mutant guard.

Rechecked the website surface on 1 Dec 2026 and closed it: `E:/audit/blazephoenix/WEB-XSS-LEAD-CLOSED-2026-12-01.md`.
39 chunks (1.9 MB) from `/`, `/swap/`, `/app/` carry no app-level DOM sink (all `dangerouslySetInnerHTML` hits are
React/Next vendor code), no markdown renderer or sanitizer, no `eval`. Token names render as server-side text and
JSON-LD. Radar is a curated list of 476 URLs: a live token with four Dexscreener pairs and USD 1.65M liquidity still
404s, so an attacker-named token cannot reach the page. 404s do not reflect the requested path. Only reopen if a
curated radar token gains `<` in its name, a new build ships a token-driven `dangerouslySetInnerHTML`, or a
search route starts reflecting parameters.
