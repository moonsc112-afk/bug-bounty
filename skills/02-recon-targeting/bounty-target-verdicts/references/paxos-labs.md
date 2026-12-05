# Paxos Labs (Immunefi) — full verdict detail

Not the same target as Paxos on Cantina: for that program (token contracts PYUSD/PAXG/USDG/USDP,
OFT, Solana minter, vetted 2 Dec 2026) read `references/paxos-cantina.md`.

## Paxos Labs (Immunefi) — WORKED 25 Nov 2026, F-01 closed at byte-match

Reclassified from the stale 'shortlisted, recon only' list: the artifact inventory found
`E:/audit/paxos-labs/` with scope, known issues, 15-address map, Sourcify responses,
four fork harnesses, audit PDFs, and `findings/F-01/` with spec, validation, decisions
and a failed byte-match check. Do NOT treat Paxos as untouched and do not re-clone it.

Program: Immunefi, 15 Ethereum addresses, PoC and KYC required, no rep gate. Critical is
10 percent of funds directly affected (USD 10,000 floor, USD 500,000 cap), High USD
5,000-10,000, Medium USD 1,000. External/three-party-only failures and admin-set values
not deployed are excluded.

Closed with evidence: role concentration and residual approval hypotheses were refuted
by fork tests (`E:/audit/paxos-labs/recon/fork-role-concentration.md`,
`residual-and-withdrawqueue.md`, `withdrawqueue-two-candidates.md`). F-01 (post-audit
decoder) was closed at P4: deployed `0xF34942E8...` byte-matches the Sky 4 Sep commit
`d3292f0398`, NOT HEAD `a6d22e0f12` with Fluid/PATH imports, so a PoC against HEAD is
out of scope (`findings/F-01/checks/byte-match.txt`, `validation.md`). No submission.

F-02 was opened and CLOSED 26 Nov 2026 with no payable finding. The deployed Sky decoder
commit `d3292f0398` binds every address found in calldata (`sellGem`/`buyGem` emit exactly
20 bytes from `usr`; `swapExactIn` emits 92 bytes and cannot match a 20-byte leaf digest).
Six fork tests passed at pinned blocks 25,950,000 and 26,496,981, including a negative
control by `vm.etch`. `isCapabilityPublic(manager, 0x244b0f6a)` is false and `manage`
reverts for non-privileged callers; role 1 is held by only two EOAs. Gate Q4 (privileged
role required) kills every loss-of-funds chain. Evidence:
`E:/audit/paxos-labs/findings/F-02/` (spec, trace, validation, result.json,
checks/test-output.txt, poc/test/SkyDecoderFork.t.sol). Treat Paxos as fully parked unless
a new deployment or committed source change lands on an in-scope address.

TransitStation multi-batch and three-role concentration were also closed 26 Nov 2026:
`offerReceiver == wantAssetSource == protocolFeeRecipient == 0x91FE06C6...` is live, but
8/8 fork tests at block 25,950,000 found no payable path. Protocol fee is a pure donation
to the vault and the submitter always loses exactly the fee; a vault receiver is a pure
donation; splitting same-asset fills across batches reverts atomically on
`ResidualApproval` or allowance exhaustion; `executePendingOrders` is not a public
capability; and a bearer quote cannot redirect the fixed receiver. Evidence:
`E:/audit/paxos-labs/findings/transit-multibatch/` (README, run.log,
test/TransitMultiBatchFork.t.sol). Remaining angles are liveness/DoS, excluded by policy.

The BoringVault/Teller donation-capture hypothesis was refuted 26 Nov 2026. Transit Vault
`0x91FE06C6...` is `Transit Vault`/TRANSIT with totalSupply 0, no hook, and no teller or
accountant wired to it; `0x41AB5d83...` and `0x397e3835...` both point at PAXGy vault
`0x6C6494Fd...`. `enter`/`exit`/`manage` are not granted to any role, public capabilities
are false, and a 50k USDC donation leaves supply at 0. Live exposure is about USD 3,428
(3,377 USDC + 38.5 PYUSD + 12.3 USDT), below the USD 100k materiality gate. Ten fork tests
pass (`E:/audit/paxos-labs/findings/vault-teller/`, README, result.json, run.log). Counterfactual
models show capture only if a minter were installed, which is not the deployment.

