# Token-2022 transfer-hook reentrancy

A Token-2022 transfer hook cannot reenter the calling program mid-CPI. When the hook is invoked from the Token-2022 program inside an AMM instruction, the stack is program -> Token-2022 -> hook. The SVM rejects a CPI into a program already on the call stack when the immediate caller is not that same program (`InstructionError::ReentrancyNotAllowed`; `solana-program-runtime` 2.x/3.x/4.x `invoke_context`; LiteSVM 0.10 uses the same `InvokeContext`). No AMM handler performs a CPI to itself, so the hook's CPI back to the AMM is rejected before dispatch.

Consequences:

- A hook cannot double-apply a swap or write the AMM state.
- It receives the pool/vault PDA as a non-signer; the PDA is a signer only inside the `invoke_signed` frame of the token transfer.
- A hook can move only the user's tokens as the user's authority; this is inherent to the mint and gated by the allow-list/badge.
- A program calling itself (the immediate caller is the same program) is the only legal reentry.

Do not build a transfer-hook reentrancy theft PoC for a program that merely calls Token-2022. A source-level proof plus the runtime reference is enough; an end-to-end vitest can be blocked by a missing IDL and should not turn the runtime guarantee into a finding.
