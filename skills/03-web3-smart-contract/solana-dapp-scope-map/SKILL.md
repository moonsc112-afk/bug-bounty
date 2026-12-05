---
name: solana-dapp-scope-map
description: "Use when mapping a Solana dApp frontend to on-chain scope."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [bug-bounty, solana, scope, recon, frontend]
---

# Solana dApp frontend to on-chain scope

Owns the step before any Solana audit: turn a dApp URL into the exact list of
programs it calls, with deploy authority and dates, then diff that list against
the bounty's published asset list. Smart-contract skills own the hunt; this file
owns the scope discovery and the go/no-go evidence.

## When to use

- A Solana bounty names a protocol, not an address, and you need the program IDs.
- The protocol may have relaunched, forked or migrated (new program ID, old app live).
- The bounty scope looks small and you suspect the frontend calls programs outside it.
- Before spending hours on a repo: confirm which deployed program the app actually uses.

## Procedure

1. **Find the real app route, not the landing page.** Fetch the root, list internal
   links (`/trade`, `/app`, `/swap`), and use the one that embeds the SDK. A marketing
   page yields 7 scripts and zero program IDs; the app route yields 50+ chunks.
2. **Fetch HTML and bundles, extract 32-byte base58 strings.** Keep only strings that
   decode to exactly 32 bytes. A bare length regex admits non-key strings and the RPC
   rejects the whole batch with `Invalid param: WrongSize`.
3. **Classify on-chain.** `getMultipleAccounts` with `dataSlice length 36` gives
   `executable` and `owner` per candidate. Executable means program. Native-loader
   programs and legacy BPF-loader programs have no programdata account; handle them
   separately or their authority reads as empty.
4. **Read programdata for the survivors.** Program account is 4-byte tag + 32-byte
   programdata address. Programdata header is 4-byte tag, 8-byte slot, 1-byte authority
   flag, 32-byte authority. Size is the account `space` minus 45. Convert the slot with
   `getBlockTime`.
5. **Classify the authority.** Owner `11111111...` is a single key; `SQDS...` is a Squads
   multisig; no authority means immutable. A single-key upgrade authority on a protocol
   that holds user funds is a risk note, never a payable finding by itself.
6. **Diff against the bounty.** Fetch the program page's scope tab and pull the asset
   list. Any first-party program the app calls but the scope omits is unpaid work.
7. **Size the out-of-scope surface before caring.** Count pools/accounts with
   `getProgramAccounts` plus a `dataSize` filter (Whirlpools `Whirlpool::LEN = 653`),
   then read vault balances. A scope gap with $50k of TVL is a note; one with $50M is a
   decision changer.

## Tools on this host

- `~/web3recon/programmap.py <url> --out <dir> [--max-js N]`: full map, writes
  `report.md` and `programs.csv` with label, size, authority kind, deploy date.
- `~/web3recon/jsmap.py <urls-file|dir> <outdir>`: bundle analysis, source maps,
  endpoints, wallet stack, pubkey classification.
- `~/web3recon/b58pub.py`: stdin filter that keeps only valid 32-byte base58 keys.
- `~/web3recon/progid.py <program...>`: derives the Anchor IDL PDA and prints name and
  instructions when the program publishes an on-chain IDL. Most do not; absence is not
  evidence of anything.
- `~/web3recon/jitprobe.py <program> --limit N --dump`: for closed-source programs,
  isolates the program's real instructions in recent transactions, groups them by Anchor
  discriminator, attributes its own log lines, and dumps the programdata ELF for replay.

## On-chain data as attacker-controlled input

The same bundles that reveal program IDs also reveal which on-chain strings the
UI renders. For Solana launchpads and NFT apps this is a real test class, not a
web2 detour: the attacker pays a few cents of rent to put a string on chain, and
the protocol's own indexer serves it to every visitor.

1. **List the strings the attacker owns.** Metaplex metadata `uri` JSON (`name`,
   `symbol`, `description`, `image`, attributes), the mint's own name and symbol,
   memo fields, DAO or listing text. Treat every one as untrusted input.
2. **Grep the bundle for the sink, not just the string.** Look for
   `dangerouslySetInnerHTML`, `document.write`, template-built HTML, and the
   decode-entity idiom `div.innerHTML = s; return div.textContent`. That last one
   looks safe because React escapes the return value, but the HTML parser runs
   first and fires `onerror` synchronously even on a detached node, so the
   handler has already executed by the time the function returns.
3. **Trace the source to the indexer.** Confirm the exact endpoint the page
   calls for the field, then confirm the indexer serves the on-chain value
   verbatim. If the frontend sanitizes but the indexer is the only copy, there is
   no finding.
4. **Verify the payload read-only.** Derive the metadata PDA with seeds
   `["metadata", metadata_program_id, mint, bump]`, read the `uri` field (offset
   115 as u32 length plus the string), fetch the JSON, and compare the field to
   what the page renders. No wallet, no browser payload run.
5. **Frame the impact in wallet terms.** In-origin script can hook
   `window.solana.signTransaction`, `signAndSendTransaction` and
   `signAllTransactions`, then substitute a `SystemProgram.transfer`; the user
   still clicks approve, for a transaction that does not match the UI. That is
   the drainer primitive the whole Solana drainer market runs on.

**Check the scope before building any of this.** Most Solana programs pay only
for on-chain program code and exclude the frontend by name. Raydium's own
disclosure page lists `Frontend (raydium.io) including XSS, CSRF, auth-flow bugs,
wallet-spoofing` under "not in bounty scope", so the most impactful finding in
its public research portfolio had no payer at the program. A verified on-chain
payload is evidence for the pattern, not eligibility for a payout.

Reference case, read-only verified 1 Dec 2026: mints
`Gjm1kBiCbfx8LfCAgswHFdFzKs7uogCNUw7yCjVaocfY` (alert) and
`3XkkorkMhMZDJtpcwd3ESC8WBRKxH3xHXukDUA4MoKWU` (drain) still carry metadata
whose `description` holds the `<img src=x onerror=...>` payload, months after the
frontend build changed. On-chain persistence outlives a frontend patch.

## Pitfalls

- A dApp can serve a marketing root and a separate app route. Mapping the root and
  concluding "no programs" is a false negative, not a finding.
- The app may call a newer program than the bounty lists. Orca's live pool list has
  14,983 pools on `whirLbMiic` (in scope), while `iwhrL` (Immutable Whirlpools, out of
  scope) has only 5 small pools. Check the owner of the specific pool before a PoC.
- A protocol that suffered a non-code incident can relaunch under a new ID and close the
  old bounty page. Drift became Velocity with a new program deployed 26 Nov 2026; the
  old Immunefi page returns 404 while the old `SECURITY.md` still advertises a payout.
- DefiLlama may track the successor as a child (`parentProtocol: parent#drift`), so the
  headline TVL is a family aggregate, not the program in your scope.
- A public RPC rejects a browser User-Agent unless the full browser header set is sent.
  Use a plain client UA for all JSON-RPC calls.
- In a versioned transaction, `programIdIndex` indexes the combined account list:
  static keys, then writable loaded addresses, then readonly loaded addresses. Using only
  `message.accountKeys` misattributes instructions to the wrong program and fills the
  sample with spam. Confirm the discriminator against `sha256("global:<name>")[:8]`
  before trusting an inferred instruction name.
- A stripped BPF binary still exposes Anchor discriminators: each is loaded by `lddw`
  as a 4-byte low half and a 4-byte high half 8 bytes apart. Scan for those pairs, map
  file offset to vaddr (often 1:1 in the first segment), and confirm each name with
  `sha256("global:<name>")[:8]`. Source paths, log strings and struct field names often
  survive in `strings` even when symbols are gone.
- A closed source plus a public audit report means the audit's findings are your exclusion
  list. Parse the report before hunting: a 154-finding report can cover every obvious path.
- **A protocol's disclosure page can exclude the whole web asset class while the on-chain
  programs stay in scope at a six-figure cap.** Frontend XSS, wallet-spoofing, the SDK and
  the REST or indexer hosts are commonly listed as unpaid, with the UI path reduced to a
  security@ email. Read that page, quote the exclusion, and do not treat a wallet-drain bug
  in the dApp UI as target work even when it is the most impactful bug in a writeup. WHY:
  scope discovery exists to find what pays, and a frontend finding on a contract bounty
  converts to zero no matter how good the exploit is.

## Verify

- Every program in `programs.csv` has an on-chain owner and a deploy date you fetched,
  not a label you recalled.
- The in-scope program from the bounty appears in the map. If it does not, the app route
  or the scope page is wrong, and you stop.
- Out-of-scope first-party programs are sized before you describe them as a risk.
- Any on-chain payload claim is verified by reading the account (metadata PDA or mint),
  not by rendering the page or trusting the writeup's screenshot.

## Report

Answer in casual Indonesian, no em-dash. Lead with the verdict, then a table of programs
with authority and deploy date, then the scope gap with its dollar size, then short
numbered next actions. Keep submission-ready text in English and leave submission to the
operator.

## References

- `references/worked-examples.md`: Drift/Velocity and Orca runs with the numbers.
