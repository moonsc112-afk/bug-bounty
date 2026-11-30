# Selective mocks and dependency-setter gates

Use when a fork probe must fail ONE branch of a function that pays or validates several recipients through the same selector.

## Fail one recipient, keep the other

- `vm.mockCallRevert(token, abi.encodeWithSelector(IERC20.transfer.selector, recipient), data)` matches calldata by prefix. Use the selector plus only the leading argument that distinguishes the branch, not the full calldata; a full selector+amount mock will not match a different runtime amount. The selector-only form mocks every `transfer` call; adding the leading recipient word scopes the mock to that recipient while the other transfer executes normally.
- Seed each liability slot first (`forge inspect <Contract> storage`, then `vm.store`); assert per-recipient balance delta, the paid liability cleared, the failed liability restored, and the vault token balance unchanged when both fail.
- A token transfer to a contract does not execute the recipient's `receive` or `fallback`. A contract that rejects ETH still receives ERC20. To make a token transfer fail, use a token-level blocklist or pause, or a mocked token call. Do not model ERC20 failure with an ETH-rejecting receiver.
- When a claim pays several liabilities such as `curatorFees` and `protocolFees`, exercise four cases: both fail, only the first fails, only the second fails, both succeed. The partial-failure cases prove each branch restores only its own liability.

## Dependency-setter gates

For a setter that validates a dependency with `code.length`, a token getter, then a view call, test three dependency shapes:

1. Valid code and correct getter, but the view reverts: the view's custom error must propagate and the stored address must not change.
2. Valid code and correct getter, but the view is missing and there is no fallback: the call reverts with empty data and the stored address must not change.
3. EOA or no code: the contract's named not-a-processor error.

Assert the old stored value after each failed set, not only the revert selector. A valid dependency that rejects ETH still passes the gate; acceptance is about code and the view, not native receipt.

## Mock branch parity

A mock is evidence, so every branch it implements is a claim about the protocol. Before a mock result can support a finding, read the implementation of the mocked method and match its empty-array, sentinel and zero-value branches.

- Empty array does not always mean "all". In `CLGauge._claimPositions`, `claimEmissions(account, recipient, [])` claims only `deferredEmissions[account]` and skips the active-position loop. A mock that transfers the whole gauge balance for empty ids invents an active-reward sweep; the finding disappears once the mock matches source.
- If a mock has a convenience branch such as "sweep entire balance" that the real function does not have, treat the resulting test as a harness artifact, fix the mock and rerun the whole suite. A prior green run may depend on the wrong branch.
- Record the source branch name and the mock behavior in the evidence. If the live branch cannot be confirmed, downgrade the claim to an observation instead of reporting a finding.

## Evidence

- Label mock-forced failures as structural evidence, not live reachability.
- Keep the `forge test --match-path <file> -vv` log and state the exact mock prefix in the report.
