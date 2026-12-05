---
name: mint-claim-vetting
description: "Use when checking NFT mint eligibility or claim-site safety."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [crypto, nft, airdrop, evm, wallet, security]
    related_skills: [opportunity-vetting, smart-contract-vulnerabilities, chain-scope-guard]
---

# Mint & Claim Site Vetting

The user drops a mint, airdrop or claim URL and asks some variant of "cek elig ga",
"ini legit ga", "aman ga connect wallet". Two independent answers are owed:
**ELIGIBLE** (does this address meet the criteria, and by how much) and **SAFE**
(what will the wallet be asked to sign, and what can the contract or its owner
still do). Never connect a wallet to produce either one.

## When to Use

Load when the user points at a mint, airdrop, allowlist or claim page and asks
any of: "cek elig ga", "wallet aku masuk ga", "ini legit ga", "aman ga connect
wallet", or when they ask what a claim transaction will actually do. Also load
when the contract behind such a page is unverified and its interface has to be
recovered before anyone signs. Do NOT load for driving an airdrop-farming CLI
(use `airdrop-agent`), for vetting a bounty or grant program (use
`opportunity-vetting`), or for auditing a contract that ships verified source
(use `web3-audit` or `smart-contract-vulnerabilities`).

## Rules

- **Check eligibility by address, never by connection.** Mint SPAs ship their own
  checker endpoint (`/api/<slug>/check`) that accepts a wallet string and returns
  the verdict. Find it in the bundle and POST it. Connecting an OG wallet to a
days-old domain buys zero information and exposes the wallet for free.
- **Quote the checker's own numbers** (cutoff date, per-criterion have/need,
  per-wallet cap, supply left) instead of paraphrasing the FAQ. Marketing copy and
  the server's rule engine drift apart; the JSON is the rule engine.
- **Answer "aman ga" with the single transaction**, not adjectives: function,
  4-byte selector, payable amount, and what it does NOT request (no approve, no
  permit, no `setApprovalForAll`). Then list the admin powers the owner retains
  and what each can and cannot do to a holder.
- **Provenance and risk are separate verdicts.** A nine-day-old domain is a
  provenance fact; a hot backend signer is supply risk; neither is by itself a
  wallet-drain claim. State which is which and do not merge them into "scam" or
  "safe".
- **Unverified source is a finding, not a dead end.** Recover the interface from
  the frontend bundle first, then from bytecode, and label every claim with where
  it came from.
- Chat in the user's casual Indonesian, no em-dashes, and close with 2 or 3
  numbered next options.

## Procedure

1. **Date the domain.** `curl -s https://rdap.org/domain/<domain>` and read the
   `registration` event. Days-old domains are normal for a launch and are also
   the drainer profile, so the date is evidence, not a verdict.
2. **Fingerprint the project.** Read the launch/X account (join month, founder
   handles), the founder's other projects, and the sibling collection on a
   marketplace (live items, floor). A real pseudonymous builder with existing
   collections is a different risk class from a nameless clone.
3. **Read the SPA, not the render.** Fetch the HTML, take the hashed entry bundle
   (an `/assets/` chunk named `index-<hash>.js`), and grep it for `/api/` paths, `0x` addresses, JSON
   config, and human-readable ABI strings (`function claim(`, `error ...`).
   `scripts/` recipes: see `references/unverified-abi-recovery.md` step 0.
4. **Pull eligibility.** POST `{wallet: 0x...}` to the checker endpoint. A GET
   usually answers `{"error":"Route not found."}`. Save the response beside the
   address so a later re-check diffs cleanly.
5. **Publish the criteria table.** Translate the cutoff timestamp to a date and
   show each have/need pair. Bonus paths (holding a genesis NFT, a snapshot) are
   separate rows, not footnotes.
6. **Resolve the contract.** `/api/config` carries `<collection>.address`,
   `totalMinted`, `maxSupply`, `mintStart`/`mintEnd`, `walletCap`. The address
   stays `null` until deploy and can appear mid-conversation: re-poll instead of
   concluding "no contract". Confirm the checker returns the same address in its
   `contract` field.
7. **Recover the interface.** Bundle ABI first (fastest, and it names the custom
   errors that enumerate the contract's invariants), bytecode sweep second:
   `scripts/evm_selector_map.py <address> --rpc <url>`. Look for
   `DELEGATECALL`, `CALLCODE`, `SELFDESTRUCT`, `CREATE2`, and any proxy marker.
   An immutable contract with none of those cannot swap logic later.
8. **Audit the claim path.** Check for approval/permit calls in the frontend
   write path, whether the claim is server-signed (voucher struct plus signature),
   and who the signer and owner are (EOA versus multisig). Read the roles with
   `cast call`: `owner()`, `claimSigner()`, `isMintOpen()`, `totalMinted()`,
   `MAX_PER_WALLET()`, `royaltyInfo()`, `getTransferValidator()`.
9. **Deliver.** Table of contract facts, then the interface with the one selector
   the user will sign, then findings split into "cannot hurt you" and "can hurt
   supply or resale". Close with numbered options (monitor at open, check another
   wallet, save the audit).

## Eligibility response map

Typical checker JSON (names vary by project):

| Field | Meaning |
|---|---|
| `age.old` | boolean, does the address beat the snapshot cutoff |
| `age.firstOutgoingAt` + `cutoff` | the two timestamps that decide age, compare them yourself |
| `age.historyCounts` | `{activeDays, secondaryBuys, erc20Swaps}` each with `have`/`need` |
| `age.history` | `failed` when any threshold is unmet, even if `old` is true |
| `riggle` / `poda` | bonus-credit objects, each `earned` / `used` / `usable` |
| `earned` / `remaining` / `walletCap` | how many mints this address can still take |
| `mintOpen`, `supplyLeft` | live gate and remaining supply |
| `contract` | the mint contract, `null` before deploy |

Wallet age is measured from the **first OUTGOING** transaction, not the first
incoming one. A wallet funded months ago but spending only its first tx
recently reads as new; say which timestamp the rule uses. `history: passed`
withholds `historyCounts` entirely, so a dash means not reported and never zero.
An address that has never sent a transaction returns no `firstOutgoingAt` at all
and reads `old: false` however old its funding is.

## Several addresses at once

When the user pastes a list, loop the checker over every address (0.3 to 0.5 s
apart), keep the raw JSON keyed by address, and answer with one table: wallet,
first outgoing date, age pass, active days, NFT buys, swaps, verdict. Name the
eligible address and its `remaining`, then say which near-misses are
arithmetically out of reach before the window closes; active days cannot be
farmed in an hour, so the user should not chase them. Close with the winner's
balance, the live gas price, and the expected claim cost in ETH: one ERC721A
token is roughly 0.0001 ETH at 1 gwei.

## Watching the open

When the phase is `checker` and the window is tens of minutes away, do not block
the turn polling and do not promise a check later. Arm a background process
(`persist_on_release`, notify on exit) that polls `/api/config` until the gate
flips, records the flip, then polls `totalMinted()` on chain until it grows,
then reads the `Claimed` logs for the first mint tx (sender, gas used, status),
the gas price at that moment, and the explorer verification state a couple of
minutes after open. Append each step to a JSON state file so a resumed session
can reconstruct the timeline without rerunning anything.

## Pitfalls

- **A checker that takes a bare address needs no signature.** If the site shows a
  Connect button, that is UI, not a requirement of the verdict. Prove it by
  POSTing an arbitrary address (a burn address is a clean probe) and reading the
  response.
- **Download SPA bundles with `urllib`, not `curl`.** In this environment curl can
  stop at a partial size while the pipeline still exits 0. Use
  `urllib.request` with `Accept-Encoding: identity` and assert the byte count
  before grepping, or the missing half looks like "feature not present".
- **`mintOpen: false` does not mean "not deployed".** The config hides the
  address until the phase flips while the contract is already live; poll
  `/api/config` and confirm with `eth_getCode` before telling the user there is
  nothing to audit.
- **Custom error names are the feature list.** A bundle ABI whose errors include
  `AgeCreditAlreadyUsed`, `ClaimExpired`, `WrongWallet`, `SupplyExceeded`,
  `Reentrancy` has already told you the replay, expiry, binding and guard design
  without decompiling a line.
- **Fingerprint the base stack from the selector set.** `0x8f4eb604`
  `BalanceQueryForZeroAddress`, `0xceea21b6` `TokenDoesNotExist` and `0xd1a57ed6`
  `TransferToNonERC721ReceiverImplementer` mean ERC721A; `0x25692962`
  `requestOwnershipHandover`, `0x54d1f13d` `cancelOwnershipHandover`,
  `0xfee81cf4` `ownershipHandoverExpiresAt` with `0x82b42900` `Unauthorized`
  mean Solady Ownable. Naming the base tells the user the ERC721 plumbing is a
  battle-tested library and shrinks the audit to the custom claim layer.
- **Prove the recovered ABI is live with `eth_call` before mint opens.** Simulating
  `claim` should revert with the contract's own error (`MintClosed`), which
  confirms address, ABI and phase gate in one call. After open, a junk signature
  should revert `InvalidSignature`; any other error means wrong ABI or wrong
  contract.
- **Admin powers are not drain powers.** Owner-settable signer, airdrop, royalty
  and renderer affect supply, metadata and fees; they cannot move a holder's
  tokens. Say that explicitly, then state the one real supply risk: a backend
  signer that is a hot EOA can mint the whole supply if the key leaks.
- **ERC721-C / transfer-validator collections: check the policy before promising
  resale.** `getCollectionSecurityPolicy(address)` returning zeros means no
  restriction today, but the owner can enable royalty-enforced transfers later,
  so "bisa dijual di mana saja" is not a durable claim.
- **Do not price the mint at zero because it is free.** The user still pays gas,
  and a claim of 3 ERC721A tokens is a real transaction; quote a buffer in ETH.
- **Do not connect a wallet that failed the check.** The verdict is address-only,
  so connecting a failed wallet to a days-old site adds exposure and returns
  nothing. Mint from the eligible address and leave the rest disconnected.
- **Phase transitions re-key `/api/config`.** A field that existed during the
  checker phase can be gone once the phase becomes `mint` (`phase` disappears,
  `isMintOpen` appears), so read the object with `.get()` and re-read it whole
  instead of indexing keys remembered from an earlier poll. A `KeyError` in a
  watcher kills the monitor exactly when the gate opens.

## Support files

- `references/unverified-abi-recovery.md` — bundle ABI extraction, bytecode
  selector sweep, free explorer APIs with no key, role reads, ERC721-C probe.
- `scripts/evm_selector_map.py` — sweeps PUSH4 selectors from runtime bytecode
  and annotates them via 4byte.directory.
