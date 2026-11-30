---
name: chain-scope-guard
description: "Use before testing EVM/Solana bounty targets: enforce scope."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, SmartContract, EVM, Solana, Scope]
---

# Chain Scope Guard

Markdown-program scope validator for EVM contract addresses and Solana program
IDs. Adapted from the `programs/*.md` + `scope_guard.py` pattern in
`DevCop95/bugbounty-lab101`, rebuilt for chain targets with no third-party
dependencies. This is a guard, not a scanner: it only answers "may I touch this
asset for this program?".

## When to use

Load this BEFORE any on-chain interaction for a bounty: RPC probing, fork setup,
PoC deployment, or writing a report against a deployed address. Use it again
whenever a target list grows (address book, docs deployment table, new chain).
Pair with `bugbounty-target-selection` (rep gate, payout clauses) and
`audit-competition-hunt` (pinned commits, known issues): scope is only one gate.

## Files

- `scripts/chain_scope_guard.py` : the validator and CLI.
- `scripts/scope_extract.py` : extracts a DRAFT program from a program page.
- `scripts/scope.sh` : bash wrapper that fixes MSYS path handling on Windows.
  Keep it LF-only; CRLF breaks `set -o pipefail` when it runs under WSL.
- `templates/program_template.md` : program scope file template.
- `references/agntx-scope-evidence-design.md` : gateway + evidence model adapted from AgntX-Hunter/BP5: exact target/method gating, DNS pinning, rate/429, evidence tiers, EVM/Solana mapping, and the working toolchain at `E:/audit/_tools/scope-guard/`.
- `references/cantina-scope-and-live-checks.md` : Cantina API shape, release-labeled scope, live version/ID checks, proxy slots and cross-program mapping.
- `references/arbitrum-nitro-rpc-pitfalls.md` : Arbitrum Nitro L1/L2 block reporting, public RPC rate limits on chain 4663, lender-slot dedupe, tarball acquisition when git clone fails, and invariant campaign budget.
- `references/solana-versioned-tx-enforcement.md` : v0/ALT decoding, lookup-table checks, proxy-suite verification, and Anchor integration pointer.
- `references/mantis-scope-pull.md` : Mantis MCP record shape, envelope unwrap, chain from `notes`, and the `scope.md` / `scope_assets.csv` deliverable.
- `references/automated-scope-watch.md` : watch factory-created children, append authorized local rules safely, roll back on audit failure, and dedupe audit alerts.
- For NEAR repo-only scopes, read-only `contract_source_metadata` and getter calls are intelligence, never a scope grant. The deployed-identity recipe is the `live-bytecode-provenance.md` reference in the `defi-bounty-predive` skill.

## Extract a draft from a program page

```bash
python scripts/scope_extract.py --url <program-scope-url> \
    --output programs/<slug>.md --report reports/<slug>.json
# Offline / saved page:
python scripts/scope_extract.py --input-file page.html --output programs/<slug>.md
```

It fetches with a browser UA and falls back to the keyless Jina reader, strips
HTML, then collects EVM addresses and 32-byte Solana base58 pubkeys. Chain is
read from the address's OWN line, then the preceding heading, never from a wide
window (neighbouring addresses would leak their chain). Out of Scope headings
and Known Issues sections route addresses to the exclusion list. Repos, pinned
commit candidates, docs/address-book links and per-address context excerpts go
to `## Special Rules` as provenance. `Status` is always `Draft`, which the guard
REFUSES to authorize until you verify and flip it to Active.

The extractor is a candidate generator, not an authority. It cannot read
conditional carve-outs ("except tokenId 1001"), KYC gates, or payout clauses,
and a docs address-book link it finds is a FOLLOW-UP, not extracted scope.
Verified live run on the Immunefi 0x resources page produced 7 chain-agnostic
addresses, the repo link and the docs follow-up; the tokenId carve-out still
needed a human read.

## Set up a program file

```bash
# Create programs/<name>.md from the template, then EDIT the scope sections.
./scripts/scope.sh --new-program <program-slug> --platform HackenProof
# Or just print the template and save it yourself.
./scripts/scope.sh --print-template
```

Copy the In Scope / Out of Scope entries VERBATIM from the live program page or
competition Scope tab, including any "Additional Scope" address-book clause.
Set `Last Scope Review` to the date you read the page. When transcribing from a
saved page or an aggregator mirror, the page prints its own count (for example
"In Scope (54)"). Compare your parsed rule count against it and treat an unexpected lower
count as a parsing failure, not a smaller scope: mirror layouts often put the
asset name BEFORE the explorer link, so a URL-only regex silently drops rows or
attaches the wrong name. A lower count is legitimate only when the page's own
list contains non-address assets (for example a web app URL) or duplicate
(chain, address) pairs: dedupe by canonical target, put the non-address entries
in Special Rules, and record the stated total plus the difference. Record each
duplicate pair and each malformed URL verbatim in Special Rules so a later
session can reconcile stated total -> parsed rows -> unique rules arithmetic.
Why: a web URL, a duplicated deployment and a truncated address all make a
correct extraction look short, and a blind "count is low, parsing failed"
conclusion discards accurate scope. Parse the name, URL and description as a triple and
derive the chain from the explorer host (`optimistic.etherscan.io` to `evm:10`,
`basescan.org` to `evm:8453`). Entries in the markdown
file, not the guard, are authoritative: re-verify the page when in doubt.
Keep those two sections to target-format lines only. A prose bullet under
In Scope or Out of Scope is a parse_error that silently drops every rule in the
file, so source-only URLs, carve-outs and pinned revisions belong in Special Rules.

When a reader renders fewer assets than the page's own total (for example 12
visible of 386), first fetch the raw HTML and look for a serialized `assets[]`
array before accepting the rendered subset. If a text reader replaces the table with `...` and the raw HTML is a client-rendered shell with no serialized asset array, read the rendered DOM with a browser tool (`document.body.innerText`) and extract the table rows there; the ellipsis is an elision marker, not the end of the list. Next.js program pages embed the
authoritative list in escaped JSON flight data (`\"assets\":[{...}]`); locate
the opening bracket, replace backslash-quote with quote, and hand the tail to
`json.JSONDecoder().raw_decode()` so trailing flight-data after the array is
ignored. Derive each chain from that entry's OWN explorer URL host
(`etherscan.io` 1, `gnosisscan.io` and `blockscout.com/xdai` 100,
`arbiscan.io` 42161, `basescan.org` 8453, `optimistic.etherscan.io` and
`explorer.optimism.io` 10, `uniscan.xyz` 130, `oklink.com/xlayer` 196,
`worldscan.org` 480, `snowtrace.io` 43114, `bscscan.com` 56,
`polygonscan.com` 137, `celoscan.io` 42220, `moonscan.io` 1284); record
the host-to-chain map in Special Rules and leave an unknown host UNRESOLVED.
An unmapped explorer host stays UNRESOLVED; do not infer its chain from the
contract name or from a neighbouring row.
Omit entries whose URL has no well-formed address, including concatenated
addresses in malformed explorer paths, and never repair them. Explorer hosts
are not self-describing: `snowscan.xyz` is Avalanche C-Chain (43114), not
Sonic, while `sonicscan.org` is Sonic (146), `hyperevmscan.io` is Hyperliquid
EVM (999), and `www.oklink.com/fr/x-layer` / `/fr/fantom` encode the chain in
the path (196 / 250). Verify a sample address with read-only `eth_getCode` on
the candidate RPC and `eth_chainId` before writing the rule, and record the
verified host-to-chain map in Special Rules. For entries omitted from a
rendered subset, record the stated total plus the missing count in Special
Rules. Let
deny-by-default cover the rest. Do not infer the unrendered addresses, and do
not assign a chain from a neighbouring row when the same address appears under
several chains: an address with two chain assignments is UNRESOLVED. A partial
active file is an honest working set, not a claim of full scope coverage; say
which addresses were omitted and why before any report cites a target.

## Target and rule format

```
evm:<chain-id-or-alias>:<0x-address>
solana:<cluster>:<base58-pubkey>
```

Chain aliases: `ethereum`/`mainnet`/`eth` -> 1, `arbitrum`/`arb` -> 42161,
`base` -> 8453, `optimism`/`op` -> 10, `polygon`/`matic` -> 137,
`bsc`/`binance` -> 56, `avalanche`/`avax` -> 43114, `sonic` -> 146.
Solana clusters: `mainnet`/`mainnet-beta`, `devnet`, `testnet`, `localnet`.

A two-part rule (`evm:42161`, `solana:devnet`) or an explicit `*` means every
identifier on that chain. A wildcard CHAIN (`evm:*:0x...`) means that identifier
on every chain; use it only when the program says scope is not chain-limited.
Wildcards are valid in SCOPE RULES only; a concrete target can never be a
wildcard. EVM addresses are normalized to lowercase; Solana base58 identifiers
are case-sensitive and decoded to 32 bytes.

Market, pool, position, campaign and other domain IDs are 32-byte hashes, NOT
EVM addresses. Never turn a 20-byte fragment of one into an `evm:` rule, even
when the fragment looks like a valid address. If a recon pass wrote such rules,
delete them, re-run `--audit`, and record the correction in Special Rules before
checking any further target. Why: an ID fragment is not a deployed contract, so
a plausible-looking address rule silently authorizes or denies the wrong target
and defeats deny-by-default.

## Commands

```bash
SCOPE="./scripts/scope.sh --programs-dir programs"
$SCOPE evm:1:0xabc...                 # exit 0 = authorized, 1 = denied
$SCOPE --explain solana:mainnet-beta:<pubkey>   # structured JSON verdict
$SCOPE --normalize EVM:Ethereum:0xABC...        # print canonical target
$SCOPE --audit                         # stale, parse errors, scope conflicts
$SCOPE --diff old-scope.md new-scope.md # added / removed canonical entries
$SCOPE --filter-file candidates.txt --authorized-out ok.txt \
       --discarded-out no.txt --candidates-out pending.txt
```

Set `CHAIN_SCOPE_DIR` to avoid passing `--programs-dir` every time;
`CHAIN_SCOPE_MAX_AGE_DAYS` (default 30) controls the stale warning and audit;
`CHAIN_RESEARCHER` fills the template handle.

## Decision rules (mirroring the web scope guard)

1. An Out of Scope rule in ANY program file wins, including inactive programs.
2. Only ACTIVE programs can authorize a target.
3. Coverage by an inactive/paused program alone is a denial.
4. No matching rule is a denial. There is no `FORCE` or env override.
5. A review older than the max age prints a stderr warning; `--audit` counts it.
6. `--audit` also flags an in-scope rule shadowed by an out-of-scope rule.
7. `Draft`, `Unreviewed` and `Pending` count as inactive, so an auto-extracted
   draft can never authorize a target until you set `Status` to `Active`.
8. A program whose published scope names only web URLs, accounts, or product
   families (with a docs address book that says it is lookup, not scope) has ZERO
   authorized chain targets. Create its file with an empty In Scope and record
   the URLs in Special Rules, then prove with `--explain` that the precompile,
   core-contract and token addresses you found in public docs are denied.
   Static review of a published SDK artifact does not touch the target and stays
   allowed; RPC reads, fork setup, PoC deployment, and any report naming a
   deployed address do not. Ask the program for an explicit address-book clause
   before touching chain state, rather than inferring scope from documentation.
   When the program's own prose conflicts with the generated guard (repo-only
   scope plus 'include chain and contract address where applicable' implies
   deployed instances are covered), surface the conflict to the operator and
   do not silently pick either side. Label read-only `eth_call` as intelligence
   and keep deployed addresses out of any report until the conflict is resolved.
   Re-fetch both authoritative pages before treating a recorded conflict as
   still open; project docs are often rewritten to match the platform. If they
   now agree, patch the local program file, record the re-check date and the
   resolution in Special Rules, and re-run `--audit` instead of escalating to
   the operator. Why: a stale local conflict note blocks a live program just as
   effectively as a wrong scope rule.
9. An authorized address may be an UNINITIALIZED shared implementation while the
   stateful live instance is an EIP-1167 clone of it. The guard denies the clone
   unless its own address is listed. Verify the delegate target with read-only
   `eth_getCode`, report the denial openly, and add the clone to In Scope only
   when the operator explicitly approves that scope edit: compile-match and PoC
   evidence about the implementation do not by themselves authorize the clone.
10. A scope table can list a broad web wildcard while the prose excludes the
   operator's own web and IT infrastructure. Treat that web target as
   AMBIGUOUS, not authorized: do only passive recon (public page reads,
   certificate transparency, header observation) and stop before active
   probing or any report. Surface both clauses to the operator and ask for a
   written clarification before touching the host. WHY: the wildcard appears
   to grant exactly what the exclusion removes, and silently picking either
   side turns an unresolved scope dispute into an unauthorized test.
11. A policy that names a chain and a public docs address registry but says
   appearance there alone is not sufficient, deferring eligibility to an
   in-scope asset list published "at the time of submission" that is not on
   the public page, is UNRESOLVED even when the registry contains live
   contracts. Record both clauses and the login-gated submit URL in Special
   Rules, keep In Scope empty, and prove with `--explain` that sample registry
   addresses are denied. Ask the operator to read their logged-in asset picker
   and transcribe the confirmed assets as OPERATOR-AUTHORIZED LOCAL ADDITIONS
   before any RPC read, fork, PoC or report. Static source review stays allowed.
   WHY: the public registry is an address book, not an authorization list, and
   treating a plausible address from it as in scope turns a scope dispute into
   an unauthorized test.
12. When a needed target is denied and the remedy requires a program-page change, keep it untouched while waiting. Draft the scope-inclusion request for the operator, and write a readiness script that re-runs `--explain` at startup and exits non-zero until the address is authorized. Resume only after the authoritative page and the guard both authorize it. WHY: the guard has no override, and a locally prepared request is not scope; a script that proceeds on a stale local file turns an unresolved scope request into an unauthorized test. If the program publishes no security.txt and no contact email, and only a disclosure form, do not file a dummy finding to ask about scope. Tell the operator step by step to use the form's comment or contact field, or an official community channel, and keep the drafted question outside any bug report. WHY: a fake report pollutes the disclosure queue and still does not grant scope.
13. In a proxy-fleet scope, the published addresses are the proxies. An implementation address recovered from the EIP-1967 slot or Sourcify `proxyResolution` is provenance, not a report target: run `--explain` on the proxy you will name, and record the impl-to-proxy map in Special Rules. A bytecode match or PoC against a shared implementation transfers to the proxies whose own slots resolve to that implementation, never to the implementation address itself. Why: scope is granted to the listed address, so a fleet sweep that cites the implementation silently reports an unlisted target.
14. Deployment scripts, repo address books, and audit scope tables are provenance,
   not scope. A core contract named there is denied unless the published
   in-scope list contains its address; run `--explain` on it before building a
   hypothesis around it. Why: scripts often wire factories, routers, and
   implementation contracts the program never listed, and a report against one
   is out of scope even when the code is real and deployed.
15. On NEAR, `contract_source_metadata` may name a private repository and an
   exact commit. That is provenance for lineage, not scope: keep the program's
   repo list authoritative and use a public upstream clone only as a source
   proxy for the same deployed asset. Why: build metadata can point at a repo
   the program gates behind KYC, so citing that URL as an in-scope asset reports
   an unlisted target.
16. A contract that holds a role in an in-scope registry is not itself in scope unless the program's asset list names it. Map it read-only (role id, proxy and implementation, public entry points) and ask the program before deep audit or any report. A minter/burner proxy is often unverified and outside the named asset group. Why: scope is code ownership, and a role holder can be a deployment helper the program never listed.
17. When the rules prose names a wider footprint than the asset list (for example "contracts deployed on Arbitrum One, Base" while every listed asset is Ethereum), the ASSET LIST governs eligibility. A chain or component that appears only in prose has zero authorized targets: quote the sentence verbatim into Special Rules as a SCOPE GAP, plan no work on that chain, and re-fetch the record before promising coverage there. WHY: the same page usually also says only explicitly listed assets are eligible, so the prose sentence is stale or promotional, and a hypothesis built on it spends the campaign and ends in a report against an unlisted target.

## Class-based scopes (contract names or source paths, no address list)

Some program pages define scope by contract NAME or repo path, for example 'the deployed token wrappers (`contracts/partners/tokenWrappers/`)', with carve-outs such as 'deprecated wrappers excluded', instead of by address. Unlike rule 8's URLs-only scope, this IS a chain scope: transcribe each cited instance as a concrete `evm:<chain>:<address>` rule using the official address book plus on-chain evidence, record the derivation and the carve-out in Special Rules, set Status Active only after reading the authoritative page, then run `--audit` and `--explain` on every cited address. State in the deliverable that the address list is derived rather than quoted verbatim, so a later dispute can be settled against the page.

A program that names ONLY repository paths, with no authoritative in-scope address list and no explicit address-book clause, stays SOURCE-ONLY: keep In Scope empty, record the repo URLs and any technical-docs deployment table as lookup/intelligence in Special Rules, and prove with `--explain` that the deployed addresses are denied. Why: a docs deployment table is a lookup aid, not a scope grant, and deriving addresses from it would authorize unlisted targets. Static review of those repos stays allowed; RPC reads are intelligence only, and fork, PoC deployment and any report naming a deployed address wait for written clarification.

Back the program file up BEFORE any edit to it, including recon-driven additions and later corrections, not only edits that follow an explicit operator authorization. Any script that appends factory-discovered children must read existing rules from the In Scope section only, because a whole-file address grep treats Special Rules prose and Out of Scope mentions as existing rules. Validate the write with `--audit` and `--explain` and roll back on failure; recipe in `references/automated-scope-watch.md`. When the operator authorizes adding derived addresses, write one `## Special Rules` line that names the authorization, the source rows used for the derivation, and the review date.

If the operator authorizes a class of targets but not a bounded address set, enumerate candidates with read-only calls to getters on already-authorized contracts, save the candidate list, and ask for the specific subset. When the clarification times out, add only the smallest recommended subset and record the timeout plus the exact added addresses in Special Rules; leave every other candidate denied. WHY: a broad approval to open a path is not approval to enable every discovered target, and a timeout must never widen scope by assumption. Mark the addition explicitly as an OPERATOR-AUTHORIZED LOCAL ADDITION, not official platform scope, then re-run `--audit` and `--explain` on every new target and keep the `authorized: true` output as the working list. If a later check shows an added rule was malformed, remove the rule, re-run `--audit`, and append the removal to that same Special Rules line rather than leaving a silent gap. Why: without the backup and the labelled correction a later session treats a locally expanded In Scope section as platform-backed and loses the pre-addition state needed to settle a scope dispute.

An approval for one product family or surface does not silently carry over to another. When the operator asks to reuse it, restate the new surface explicitly in the Special Rules line and re-run `--audit` plus `--explain` on the new targets before any RPC or fork work. Why: the guard authorizes targets, not intents, and a reused approval with no surface label leaves later sessions unsure which product family the operator actually cleared.

Never invent the missing middle of a truncated address to fill a rule. Omit it and let deny-by-default cover it, or re-fetch the full value from a primary source. Why: a plausible-looking fabricated hex string silently authorizes or excludes the wrong contract and defeats the guard's purpose.

## Integration rule

Before creating a program file, search the whole audit tree for an existing
guard file for the same program (`programs/`, `scope-programs/`, and any prior
`<slug>.md`); reuse and re-audit it instead of writing a second one, because a
prior session may already contain operator-authorized scope edits that a fresh
file would silently discard. Before hunting, transcribe the scope into a
program file, run `--audit`, then run `--explain` on every candidate address
from the address book and keep the authorized output as your working target
list. When a regenerated program adds addresses that a DIFFERENT program file
lists as out of scope, `--audit` reports a conflict and `--explain` denies them;
surface each conflict to the operator instead of treating the local addition as
official scope. Also read the `Matched active in-scope rule ... in <file>` reason
in every `--explain` output: an authorized address can be covered by a rule in a
DIFFERENT program file, so record which file actually granted authorization
instead of assuming the target's own program file did. Why: a later scope
dispute is settled against the file that matched, not the file you expected. After the operator authorizes a resolution, if the conflict comes from the other program's third-party-protocol carve-out, delete those addresses from the OTHER program's Out of Scope list rather than dropping them from the target program: with no matching in-scope rule they stay denied for that other program, while the target program's authoritative page keeps them authorized. When the conflicting rule is a wildcard chain rule (`evm:1`, `evm:1:*`) in a source-only program, you cannot delete individual addresses from it: back the file up, remove the wildcard, and add a Special Rules line saying that program stays source-only and its empty In Scope section still denies every deployed target. Prove the resolution with a combined-directory `--explain` on both sets of targets. Why: rule 1 makes another program's wildcard deny global across the directory, so leaving it in place silently blocks an authoritative in-scope list from a different program.
Record that rationale in the other file's Special Rules, back the file up before editing, and re-run `--audit` and `--explain` on both. When merging program files from several roots into one directory for a cross-program audit, name copies by the full relative parent path plus filename. Using only the immediate parent name collides for sibling directories with the same basename (for example `programs/` and `scope-programs/` under one target), so later copies silently overwrite earlier ones and the audit undercounts programs. Re-run after any scope change or
proxy implementation upgrade, and again before filing a finding against every
address the report cites. Before any report, re-fetch the platform's authoritative
scope (revision, `assets[]` with `inScope` flags, and rules text) and diff the
addresses against the local program file. An operator-authorized local addition
such as an EIP-1167 clone is NOT official scope until the program confirms it,
and a locally skipped ambiguous-chain asset is an acknowledged gap: state the
deviation explicitly instead of treating `authorized: true` from a locally
edited guard as program-backed. The guard does NOT fetch the program page,
verify payouts, or check KYC/reputation gates.

When the scope was machine-extracted (e.g. an API JSON with per-address
`inScope` flags), generate the program .md from that JSON: one
`evm:<chain>:<address>` rule per in-scope entry, the excluded ADDRESSES under
Out of Scope, `Status: Active` and the date the page was read. Put non-address
entries (URLs, product names, prose carve-outs) in Special Rules, never in the
two scope sections, because a prose line there is a parse_error that silently
drops every rule. Parse the chain from each entry's OWN notes field: chain
words inside a contract name (`ChainlinkBasePriceFeed`, `MainnetDolaFlashMinter`)
are not chain assignments. An address with two chain assignments is UNRESOLVED:
leave it out of In Scope and let it deny by default instead of guessing a chain.
If the notes name both chains and read-only checks confirm a verified contract at that address on each, resolve it by adding one rule per chain with provenance in Special Rules, with explicit operator approval and a backup of the guard file first.

When a policy prose page names older addresses than the authoritative scope JSON or deployment manifest, transcribe both from the JSON, mark the prose pair as superseded provenance in Special Rules, and verify live bindings before building a PoC. Why: prose lags releases, and an older core or factory can still be present in the JSON as a previous generation, so silently picking one side either reports a dead target or misses the live one.

Write generated program files to a durable audit path, not the Hermes scratch
dir (scratch is pruned), and re-run `--audit` after the copy. An `--audit` that
reports `total_programs: 0` is a PATH failure, not an empty scope: on this host
native Python receives MSYS paths as `\e\audit\...`, so pass a native
`E:/...` path to `--programs-dir` and re-check the reported rule counts.

## Verify the tool itself

```bash
python -m pytest -q scripts/test_chain_scope_guard.py scripts/test_scope_extract.py
```

For the local gateway toolchain, run each test file with `python3 -B`; when driving WSL through separate `wsl.exe` calls, keep multi-call scratch under `/root` because `/tmp` can reset between invocations.

## Solana liveness probes with public RPC

Use the Solana CLI through WSL (`solana program show <id> --url mainnet-beta`) to decode upgrade authority, ProgramData address, last deployed slot and data length. Do not hand-parse ProgramData: its bincode layout is easy to misread and produces plausible but wrong authority keys. For JSON-RPC, `getAccountInfo` returns `{context, value}` while `getSignaturesForAddress` returns a BARE ARRAY under `result`; indexing `['value']` on signatures crashes. Public endpoints 429 quickly after a few calls, so batch reads, sleep between probes and fall back to a second endpoint. `getTransaction` with `jsonParsed` gives parsed top-level instructions; a program-only signature list does not prove which mint it touches. To identify an unlabelled program, dump it with `solana program dump` and grep `strings` for `programs/<name>/src/instructions/*.rs`, error messages and instruction names. Bytecode strings are provenance for hypotheses, not scope or source-code proof. Before treating a scope entry labelled "smart contract" as callable program code, read `getAccountInfo`: `executable: false` with an owner such as `TokenzQdBNbLqP5...` is a Token-2022 mint, not a program. Record its supply, mint, freeze, permanent-delegate and pausable authorities plus its extensions, and require the reported root cause to be in that exact mint or in another named in-scope ID. A bug in the issuer's other programs or backend is unpayable even when the same token appears in the exploit. WHY: the scope label grants an address, not a code shape, and a mint has no instruction entry points to audit.

## Live RPC gateway toolchain

The tested EVM + Solana implementation is at `E:/audit/_tools/scope-guard/` (EVM/Solana guards and gateways, loopback proxy, `cast`/`forge`/`solana`/`anchor` wrappers, Anchor IDL instruction mapping, 198 tests). Start it per `README.md` there. Use `solana_idl_map.py --idl target/idl/<program>.json` to resolve instruction names, then list `initialize` instead of hex in the scope. Solana v0 transactions, including address table lookups, are decoded and scope-checked; unknown versions are read-only-local only, and a mutating call with an unknown version is refused. Resolve lookup tables at the `confirmed` commitment: finalized can miss a just-created table. When the program is built with `testing`, add its test-only instruction names to the local scope, or the guard denies those calls. For the Anchor suite path, `--provider.cluster`, `--upgradeable-program ... <provider-wallet>` and a WS forwarder for `http-port + 1` are required; grep the log for `target not authorized`/`cannot decode` to separate guard denials from program failures. The wrappers are guardrails, not a sandbox; the proxy is loopback-only. Detail: `references/solana-versioned-tx-enforcement.md` and `references/agntx-scope-evidence-design.md`.
