# Relay Protocol verdict and coverage

Target: Relay cross-chain intent settlement. Program page: `docs.relay.link/security/bounties`.
Scope is broad ("protocol and services") with only Relay Vaults excluded. Follow the program's
privileged-role clause: owner, operator, solver, and oracle paths are ineligible, and admin-only
bugs cap at the lowest tier. The payout matrix is severity x likelihood with multiplicative
modifiers; see `bugbounty-payout-negotiation` for the stacking rule.

## Live surface (Relay Chain, chain id 537713)

RPC `https://rpc.chain.relay.link`, explorer `explorer.chain.relay.link`.

- RelayHub `0xDDD361727C22A01EB137880678A20b0BEaE69318`
- RelayAllocator (current) `0xa68dcB6ca9A7bC8cAC147688F1Cbfe68524b38C8`
- RelayExecutor `0x946773048565893b6b6051a485c52e32e43cc2fe`
- RelayInbox/oracle `0x30e6cd00d0f6553884b151c1b1b74fd59369ff41`
- LighterVmPayloadBuilder `0x995fF44D9C7263913cB23A0f8c8aa44CA8767eE5`
- RelayChain USDC perp token id `0x4ac9ac7d2760236210fd64d4c57e97c14b9ef669e0ca437d78f036781f247ee1`, depository account index 731033

Origin chains: RelayRouter 3.2 `0x0729e2a4716d9f7dd17858d5d504426d228697f7`, RelayApprovalProxy 3.1
`0x5567954cd026cebfe486062cb75848e0f1c12e58` (same CREATE2 address on the EVM chains in the deployment record).
EVM depository mainnet `0x4cd00e387622c35bddb9b4c962c136462338bc31` (Sourcify full match, four-field `Call`, hashes `keccak256(supplied data)`).

## Public audits and what they do not cover

Spearbit (Depository EVM), Certora (Depository including Solana relay-depository and relay-forwarder),
Zellic (Depository EVM/SVM/Sui/TON, Allocator, MultisigSigner, and only the Bitcoin/EVM/Solana/Sui/Hyperliquid
payload builders), Zellic (oracle service TypeScript, repository private).

Not in any published scope: RelayHub, RelayInbox and idempotency store, RelayExecutor, FundingPool and
PoolDrawResolver, resolver sandbox, rate limiters, pricing oracles, ERC20View, deposit-address manager,
and every newer builder (Hedera, TON, XRP, Tron, Lighter, Atlas, Gateway). Audit the delta, not the audited core.

## Submit-ready finding

S2/L3, bounded fee drain. `LighterVmPayloadBuilder.buildPayload` never assigns its named return
`withdrawFee`, so the allocator collects nothing, while the signed Transfer carries a caller-supplied
`usdcFee` that Lighter debits from Relay's shared depository account. The builder also accepts
`amount = 0`, so a zero-balance EOA with no signature can submit a zero-principal withdrawal and make
the depository pay. Reproduced on a live fork at a pinned block: submit succeeds, payload decodes to
`amount = 0`, `usdcFee = 1000000`, `fromAccountIndex = 731033`, reported fee 0. A one-base-unit variant
covers a signer policy that rejects zero amounts. Residual doubt is off-chain only (Lit signer and
Lighter sequencer); label it. Fix pattern: return `WithdrawFee(currency, usdcFee)` as the XRP builder
does, and reject zero or dust principal.

## Verified-negative (do not re-audit without new code)

- All 11 EVM payload builders: amount, recipient, currency, chain id, depository, nonce, and fee are
  bound in the payload digest or the EIP-712 domain. The Bitcoin caller-supplied-UTXO-value class does
  not reproduce; input value is committed and change is pinned to the allocator script.
- Bitcoin BIP143, TON cell hash, Hedera bodyBytes, XRP signing bytes, Tron EIP-712: byte-identical to
  `bitcoinjs`-equivalent Python, `@ton/core`, `@hashgraph/sdk`, `ripple-binary-codec`, `ethers`.
- Hub and ERC20View: ERC20View is the only allowance gate when it calls the Hub, and it holds under a
  256-run invariant campaign with mutation controls on both the wrapper check and the Hub skip.
  `setOperatorFor` is role-gated and no role-holding contract forwards caller input into it.
- Packed `generateTokenId` ambiguity is real at the primitive level, but no live chain pair has a
  prefix delta that matches its currency-length difference. Re-check when a new chain is added.
- FundingPool/PoolDrawResolver: credit is a measured transfer-in clamped to the leg's outstanding draw,
  legs cannot be drawn twice, the cap aggregates across attestations, and executor balances are snapshotted.
- SVM gateway/router: 11-test LiteSVM harness; cross-kind reuse of one `transfer_spec_hash` is blocked
  only by Circle's replay PDA (both legs still need allocator signatures), owner-only setters and sweep
  hold, bundle field mutation fails address binding, double release/settle reverts.

## Non-payable or known

- ApprovalProxy nested-call sweep: real primitive, but a fix is open in the tree and the program treats
  an open fix PR as a dated internal record. Zero.
- RelayExecutor permissionless execution with caller-chosen resolver: documented design, bounded to the
  solver's signed minimum. Not a fresh root cause.
- BasicCallResolver permissionless execute: reference resolver holds no Hub roles and leftovers are the
  solver's value; documented.
- Solana multi-orderId memo double credit: off-chain oracle surface, already public.
- Atlas decimals: builder only in dev/test, `payloadBuilderCounts("atlas") = 0` in prod, no Atlas chain.
- Builder/consumer `dataHash` skew: newer builder emits a five-field Call against the four-field
  deployed depository, so routed withdrawals revert with a digest mismatch. Liveness, not arbitrary
  calldata execution, and DoS without fund loss is out of scope.
- relay-forwarder shared PDA: code comments state the PDA must be funded and forwarded in one
  transaction and anyone may credit a leftover balance to any depositor. Documented design.

## Artifacts

`E:/audit/relay`: verdict, deep-pass reports, lane findings, live-fork PoC, LiteSVM harness, submission draft.
