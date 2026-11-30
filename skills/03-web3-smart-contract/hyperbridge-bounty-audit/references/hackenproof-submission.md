# HackenProof submission form, current package

Current active package: Report 3 and Report 4 only. Report 1 and Report 2 are excluded.

## Form values

- Target: `https://github.com/polytope-labs/hyperbridge`, labeled `Bridge`. Do not choose `solidity-merkle-trees` unless the bug is inside that separate library.
- Category: `Business Logic Errors` for both Report 3 and Report 4.
- Severity: `Medium` for both.
- PoC required: yes. The report form will not accept an unverified claim without a runnable PoC.
- Submission fee: `$5` per report. Deducted from the HackenProof balance. Top up at Dashboard > Payments. The fee is refunded to the account balance when the report is valid or duplicate.
- KYC flags in the live program API were false at the time of review, but the operator handles account, KYC, deposit, and final submission steps personally.
- Report within 24 hours of discovery and only through HackenProof. Keep all details private until the program marks the report public.

## Titles

Report 3:
`Pending HyperFungibleToken refunds become impossible after a governance token or chain configuration change`

Report 4:
`HandlerV2 does not bind a post request's source to the proof height, allowing a spoofed Hyperbridge request to drain BandwidthManager`

## PoC files to upload

Report 3:
- `E:/audit/hyperbridge/evidence/pallet_hyper_fungible_token.rs`
- `E:/audit/hyperbridge/evidence/hft-official-test.log`
- `E:/audit/hft-poc/Cargo.toml`
- `E:/audit/hft-poc/src/lib.rs`
- `E:/audit/hft-poc/test.log`

Report 4:
- `E:/audit/hyperbridge/evidence/SourceBindingBandwidthDrainPoC.t.sol`
- `E:/audit/hyperbridge/evidence/SourceBindingLiveForkPoC.t.sol`
- `E:/audit/hyperbridge/evidence/SourceBindingGetResponsePoC.t.sol`
- `E:/audit/hyperbridge/evidence/source-binding-poc.log`
- `E:/audit/hyperbridge/evidence/source-binding-fork.log`
- `E:/audit/hyperbridge/evidence/source-binding-get.log`

## Copy-paste form text

`C:/Users/TUF-GAMING/Documents/hackenproof-form-fields-3-4.md` holds the full Vulnerability details, Validation steps, and Supporting files blocks for both reports.

## Duplicate and chain notes

- Report 3 and Report 4 are separate root causes. Do not merge them.
- Report 4 vs public issue `#1187`: not duplicate. `#1187` covers timeout `request.dest` binding and routed-fee double payout. Report 4 covers request `source` binding and a direct `BandwidthManager` drain.
- Report 4 local GET variant is supporting evidence only, not a second report.
- Program rule: chain vulnerabilities pay only the highest severity. If triage groups two reports, only one can be paid.
