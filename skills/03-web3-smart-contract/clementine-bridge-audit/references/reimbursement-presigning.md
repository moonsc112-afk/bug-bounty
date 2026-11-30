# Reimbursement and presigning surface

Use when deciding whether an operator-payment failure is a High (honest operator cannot get reimbursed) or merely the documented operator-liveness assumption.

## Lifecycle

1. `PayoutCheckerTask` finds an unhandled payout and calls `Operator::handle_finalized_payout`.
2. The operator reserves an unused, already-signed kickoff connector, builds the kickoff context, and calls `create_and_sign_txs`.
3. `create_and_sign_txs` assembles handlers for the deposit and signs them with signatures saved during the deposit and setup phases.
4. `create_reimburse_txhandler` spends:
   - `MoveToVault` output `DepositInMove`
   - `Kickoff` output `ReimburseInKickoff`
   - `Round` output `ReimburseInRound`
   and pays `operator_data.reimburse_addr`.
5. The no-automation path uses `get_reimbursement_txs`, which returns only the next safe transaction in order: Round, Kickoff, ChallengeTimeout, BurnUnusedKickoffConnectors, ReadyToReimburse, next Round, Reimburse.

## Severity gate

- Operator offline or dishonest is Low or out of scope under the program's centralization and privileged-address exclusions.
- High requires an honest operator to fail reimbursement because of a presigning, signature, or state-machine bug.
- Critical requires permanent freezing that cannot be recovered inside the documented model, not just a burned UTXO in the contract.

## Code paths worth inspecting

- `builder/transaction/sign.rs` swallows `tx_sign_and_fill_sigs` errors with `let _ =`. A missing required signature can leave the handler unpromoted, so the transaction disappears from the returned set instead of producing a clear error.
- `get_unused_and_signed_kickoff_connector` treats the existence of a `deposit_signatures` row as proof of a complete signature set. A row with `Reimburse1` but no `Reimburse2` is still handed out as an unused signed connector, and `insert_deposit_signatures_if_not_exist` does not validate completeness. A DB-level test can prove the query accepts the partial row; the writer is the verifier, so trace an unprivileged or verifier-side path to that row before calling it a finding.
- `operator.rs` then reports only "Reimburse tx not found", which hides which signature or transaction type was missing.
- `operator_data.reimburse_addr` is fixed at operator registration. A wrong network or script type makes Reimburse construction fail.
- Round exhaustion: if every signed kickoff connector is reserved or burned, the operator waits for a later round. Check whether round advancement is reachable, not just whether the current query returns `None`.

## Known fixed classes

Prior audits fixed the watchtower-count deadlock, the zero move-txid LCP lookup, premature disprove sending, and overly broad state-machine error handling. The current code reflects those fixes by using `get_num_watchtowers()` and the real `deposit_data.get_move_txid(...)` rather than a zero txid. Re-verify the current commit before re-reporting any of them.

## Endpoint and writer trace

A partial `deposit_signatures` row is a storage-layer robustness gap, not an externally reachable High. Trace the writer before escalating:

- `ClementineOperator.DepositSign` takes `DepositSignSession` and returns a stream of the operator's own Schnorr signatures. It has no signature-vector input.
- `ClementineVerifier.DepositFinalize` receives individual `VerifierDepositFinalizeParams` messages. Each operator signature is verified against the public key of the operator currently being processed, and the loop stops at `num_required_op_sigs`; a skewed stream fails verification. A total-count check follows.
- `insert_deposit_signatures_if_not_exist` has one production caller, the verifier's own DB write after those checks. No RPC writes the table directly.
- TCP servers wrap the service in `OnlyAggregatorAndSelf` when `client_verification` is on: non-internal methods require the aggregator or self leaf certificate, internal methods require self. The default is on and mainnet rejects `CLIENT_VERIFICATION=false` for operator and verifier. Unix sockets are local-only.

So a partial row needs a buggy or malicious verifier, a compromised aggregator, or DB corruption. Classify it as a robustness note unless the program explicitly pays privileged-role assumptions. Do not build a full PoC from the DB-level test alone.

## Proving a High

- Start from a valid deposit and a funded, honest operator.
- Make one required presignature absent or mismatched through a path reachable in normal operation, not by corrupting the database by hand; a DB-level test that inserts a partial row proves only that the query accepts it, so trace the verifier or RPC writer before treating the state as reachable.
- Show the honest operator cannot produce Reimburse, misses the deadline, and is slashed or never paid.
- Show the failure is not caused by an operator withholding data or by an owner/operator privileged action.
- A characterization test that only proves value leaves the user and the UTXO key is consumed does not meet this bar.
