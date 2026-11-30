# Operator collateral lifecycle

Use when reviewing Clementine operator collateral, not the withdrawal sighash path.

## What to verify

`Operator::new` (`operator.rs`):

- With an existing DB operator row, a config reimbursement address or collateral outpoint that differs from the stored row must be rejected; signed deposits commit to the stored values.
- With no DB row and a config outpoint, fetch the funding tx and require the exact vout, the operator P2TR script with no scripts, and exactly `collateral_funding_amount`.
- With no config outpoint, the wallet sends exactly `collateral_funding_amount` to the operator address.
- Mainnet refuses to auto-generate collateral when the reimbursement address or outpoint is missing.

The initial config check does not require confirmation. That is acceptable only because the verifier's collateral check later requires on-chain funding on mainnet.

`collateral_check` (`extended_bitcoin_rpc.rs`):

- Funding output exists, has the exact amount, and pays the operator P2TR script.
- On mainnet the funding tx must be on chain; test networks may accept mempool collateral for speed.
- Reconstruct each round and ready-to-reimburse tx from the operator's Winternitz keys and follow the collateral outpoint through the chain.
- A passed round must have every kickoff UTXO spent by a finalized canonical spend, with protocol-kickoff finalizers spent too (`passed_round_kickoffs_are_safe`).
- The final collateral outpoint in the chain must be unspent. Fail closed on missing txhandlers, outputs, amount/script mismatch, pre-start-height round spends, live passed-round kickoffs, or a spent final collateral.

## Residual observations

- Funding height itself is not checked against `start_height`; the first round tx height is. A pre-start funding UTXO that is otherwise correct and unspent can pass if no round exists. Treat as a protocol-start assumption unless the program explicitly requires funding after start.
- A non-mainnet mempool collateral is accepted by design; do not turn that into a mainnet finding.
- Do not call the absence of a confirmation check a bug without following `collateral_check`; mainnet is covered there.
- The DB row is trusted for the stored outpoint/address after the config mismatch check; `collateral_check` revalidates the on-chain output and script.

## Reporting

State the layer checked (initialization, verifier collateral check, round traversal) and whether the network was mainnet or test. No finding unless an unprivileged actor can make a correct-looking collateral pass while it is unusable for the protocol.
