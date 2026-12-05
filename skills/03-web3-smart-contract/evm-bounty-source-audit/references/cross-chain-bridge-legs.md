# Cross-chain bridge / intents legs: audit checklist

Use when the target is a bridge, omnichain token, or intents/settlement protocol with
one leg per chain. Legs are usually written by different hands in different languages,
so the bugs live in the DIFFERENCES between legs, not in any one leg.

## The invariant set every money path must satisfy

Check each leg's inbound (finalize/mint/release) and outbound (init/lock/burn) path
against all of these; a leg that satisfies four of five is where the bug is:

1. **The signed payload binds the destination chain id.** If the hash omits it, a
   signature minted for chain A replays on chain B. Some legs encode the chain id twice
   (once for the token's chain, once for the recipient's): both must be the local id.
2. **The signed payload binds the accounts actually used**, not just payload fields.
   The strongest pattern passes the on-chain account keys as serialization parameters
   (Solana: `serialize_for_near((mint.key(), recipient.key()))`), so substituting an
   account invalidates the signature. A leg that signs only struct fields is weaker.
3. **Replay is guarded by an atomic nonce marker**, checked-and-set before any value
   moves. Marking the nonce before verifying the signature is safe ONLY because a
   failed verification reverts the whole transaction: confirm that, do not assume it.
4. **Privileged bypass paths are role-gated.** A "finalize without proof" recovery
   entry point is legitimate if it is DAO/admin-only AND reuses the same callback as
   the proven path. Check the role macro, not the function name.
5. **Amount width conversions are checked.** u128 payload → u64 chain amount must
   assert/cast-checked, and a SafeCast that reverts is what keeps the moved amount and
   the committed amount identical.

Signature verification: prefer legs that reject high-`s` (malleability). Where a leg
omits it, that is NOT a finding if the nonce, not the signature hash, is the replay
guard; say so explicitly instead of reporting it.

## Stuck-message and refund liveness

Encoding bugs are only half the class. For every outbound message, map the state machine and ask what happens when the message never arrives:

- Entry point and value effect: lock, burn, or transfer before the message is sent.
- Message identity: id, nonce, txid, and the nullifier that prevents replay.
- Relay actor: sequencer, relayer, guardian, oracle, keeper, or admin. Note whether the actor is on-chain or off-chain.
- Destination validation: handler allowlist, signature threshold, proof verifier, chain id.
- Status and callback: Pending, Success, Failed, Refunded, who can transition each, and whether a failed callback actually returns the same token and amount.
- Escape hatch: public deadline, cancel, refund, retry, or force-inclusion path.

Then test the stuck cases: relay stops, gas spikes, destination callback reverts, handler is removed from the allowlist while the message is in flight, and a retry is replayed. A message that stays Pending forever with value already burned is the reportable shape; a delay with a public refund is not.

Reporting gate: loss of funds or permanent lock without a public recovery path. Relay or operator downtime is a liveness assumption, not a paid finding, unless an unprivileged actor can force the stuck state. A no-refund root cause often attracts a large duplicate cluster, so compare your trigger and root cause against the primary finding before drafting.

## Per-leg encoding gotchas (these are correct, not bugs)

- **Starknet/Cairo**: the keccak digest must be byte-reversed before `verify_eth_signature`
  (felt endianness), and a nonce bitmap uses **251 bits per word** (`nonce / 251`,
  `pow2(nonce % 251)`) because a felt is 251 bits. A deploy salt truncated to the hash's
  low 128 bits is fine: a collision needs ~2^64 work and differing constructor calldata
  still yields a different address.
- **Aptos/Move**: FA amounts are u64, so amounts are capped and decimals clamped (to 8);
  the event carries both normalized and origin decimals so the counterparty can rescale.
  Bitmap width 128 matches the u128 word. Bridge-token status may have a single source of
  truth (a ref on the object) rather than a reverse mapping: do not report the missing table.
- **Solana/Anchor**: `Option<vault>` selects the model: vault present = lock/release of a
  real token, vault absent = mint/burn of a bridged token whose `mint_authority` is the
  bridge PDA. A fake mint can set the bridge as authority; that is acknowledged and
  harmless because the counterparty chain ignores unregistered tokens.
- **EVM**: payout branch order (native → ERC1155 via a derived-address mapping → custom
  minter → bridge mint → plain ERC20) is keyed on distinct mappings. A permissionless
  first-writer-wins metadata registration is safe when the key is a hash preimage of
  (token, tokenId): an existing mapping cannot be hijacked.
- **NEAR/Rust**: `signer_account_id == predecessor_account_id` is the guard that stops a
  vote/governance call being forwarded through another contract the participant signs for.
  `#[private]` restricts to self-calls; `#[init]` cannot be re-invoked to flip a config flag.

## Two-step commit/submit (system-transaction legs)

On chains where a system/core callback's logs are absent from the block's logsBloom,
guardians never attest a message published inline. The leg therefore splits into
`preInitTransfer` (commit a hash, callable only by the token) and a permissionless
`triggerPendingInitTransfer` (match the commitment exactly, delete it, then burn/submit).
Audit points: the commitment must use `abi.encode` not `encodePacked` (adjacent dynamic
strings collide), the fee/pause checks may legitimately live in step two, and a
`fee >= amount` commitment strands only the initiator's own tokens.

## Light-client / SPV legs

A deprecated inclusion-proof API that does not bind the coinbase proof lets an attacker
present an INTERNAL merkle node as a transaction id. Before reporting it, grep the
consumer for which version it actually calls: bridges usually call the v2/`with_heights`
variant that requires equal proof lengths (which pins leaf depth) and enforces
confirmations. A vulnerable-but-uncalled public method is a third-party integrator
footgun, not an in-scope loss-of-funds path.

## Proof-bound inbound handlers: source vs proof height

An inclusion proof authenticates that a leaf existed under a commitment at a height. It does not authenticate which state machine produced the leaf. For every inbound handler that carries `source`, `origin`, `srcChainId`, or `stateMachineId`, assert that it equals the state machine id encoded in the verified proof height. A proof at height H from machine M must not authorize a message claiming machine N.

Procedure:

1. Read the canonical verifier in the other implementation or the spec. If the Rust, Go, or off-chain handler rejects a source mismatch and the Solidity handler does not, you have a candidate. Do not stop at proof validity.
2. Enumerate every `IApp.onAccept` and `onGetResponse` consumer. Build a gate matrix: which app checks `request.source`, which checks the relayer, which checks both, and which checks neither. A mock app proves the primitive; only an app with real balance and no relayer gate proves loss.
3. Prove with the smallest valid proof: set the commitment to the request hash, use an empty multiproof and leaf count one, then store it at the chosen height. This isolates source binding from tree-shape errors.
4. For a config-gated path, read live `stateMachines`, `latestStateMachineHeight`, handler and hostManager from the host, then fork and add a second machine through the live owner path. Repeat with removal and prove whether a removed id still has a non-zero latest height. If the host allows only one machine, the finding is latent, not live.
5. Decode governance proposals before claiming reachability. A handler or consensus-client update is not a state-machine allowlist change. Fetch the preimage and inspect the exact calls.
6. Search public issues, pull requests and audit PDFs for the exact proof and source symbols. A program that explicitly excludes missing `message.origin` checks has closed the class even when the code looks vulnerable.
7. Report the root causes separately: failure to revoke trust after removal is not failure to bind source. A combined PoC can show the chain, but one report should not carry two root causes unless the program accepts chained findings.

Do not port this class to signature bridges. If the signed hash already includes the origin chain, or the source chain is fixed by a lane or by the local chain id, the path is closed. Check the payload encoding before choosing a target.

## Accounting state that looks like a bug

`locked_tokens`-style counters legitimately behave differently per token class:
bound token → counted; deployed token (address mapped, no counter entry) → skipped,
because it uses mint/burn; not-yet-bound → counted from zero so pre-registration
transfers are not lost. Verify all three states before calling an undercount.

## LayerZero OFT v2 custom wrappers (stablecoin bridges)

When the scope names a destination OFT, a source OFTAdapter, and the underlying token, audit all three as one system. The standard OFTCore consumes the custom `_debit`/`_credit`; do not stop at the core.

1. **Value path.** Source adapter `_debit` must lock exactly `amountSentLD`; destination `_debit` must burn exactly the same amount and `_credit` must mint exactly `amountReceivedLD`. Read the concrete contract. A destination that pulls the token to itself and then calls `token.burn` still needs the bridge to hold the token's minter role; a destination that calls `crosschainBurn` needs the token's authorized-OFT pointer set to the bridge proxy, not the implementation.
2. **Token authorization.** For a FiatToken-style token, read `isMinter(bridge)` and `paused()`; for an ERC7802/USDT0-style token, read `oftContract()` and confirm the gate is `onlyAuthorizedSender`. `approvalRequired() == false` is expected when `_debit` burns directly from the sender, not a missing approval bug.
3. **Fee adapter accounting.** `feeBalance += amountSentLD - amountReceivedLD`; owner-only `withdrawFees` must send only that bucket. The intended invariant is `token.balanceOf(adapter) == lockedPrincipal + feeBalance + donations`. `_credit` does not decrement `feeBalance` because the fee never backed the remote claim. Check `feeBps <= 10_000`, no underflow in `amount - fee`, and that the underlying token is lossless; a fee-on-transfer token breaks the lock accounting.
4. **Proxy initialization.** Implementation constructors should call `_disableInitializers`; proxy `owner()` non-zero and an initialized implementation mean no front-run. An uninitialized proxy plus a user-callable `initialize` is the critical case.
5. **Peer and endpoint.** Read reciprocal `peers(eid)`, the canonical endpoint, and confirm `lzReceive` gates both `msg.sender == endpoint` and the peer. A one-way or zero peer does not by itself prove fund loss: call `quoteSend` for that `dstEid`; an unset peer reverts `NoPeer(eid)` inside `_getPeerOrRevert` before `_debit`, so no tokens move. Check the official bridge/docs route table before calling an inactive peer a missing configuration, because in-scope deployments can be intentionally not connected. LayerZero core findings are routed to the LayerZero program, not the app program; custom wrappers and token roles remain app-scope.
6. **Fallback vaults.** A permissionless `withdraw()` that always sends the whole balance to a fixed owner-controlled recipient is a design pattern, not a theft. It becomes reportable only when an unprivileged actor can force another user's value into the vault. A failed-deposit path with no per-user claim mapping is an observation unless the program explicitly pays permanent freezing and the live balance is non-zero.
7. **Live reads before rating.** `owner()`, `token()`, `endpoint()`, `approvalRequired()`, `sharedDecimals()`, token `isMinter`/`oftContract`, vault `balance()`, and `peers(eid)`. Then byte-match the implementation source against the explorer-verified source.

## CCTP v1/v2 and xReserve pass-through

- **Two balances, one contract.** xReserve's reserve is its own token balance. GatewayWallet's `availableBalance(token, remoteDomainDepositor)` is the users' collateral and is not withdrawable by xReserve. Read both before calling a drain protocol-wide: the reachable balance is the former, and a whole reserve drain can be a Medium in the current deployment even when the contract's code flaw is complete.
- **Unlimited allowances are part of the surface.** `TokenSupport` approves gatewayWallet, tokenMessenger and tokenMessengerV2 for `type(uint256).max`. The forwarding branch requires `destinationRecipient == xReserve` and then calls the allowlisted messenger with attacker calldata. Audit the selector and every argument, not only the forwarding address.
- **v1 and v2 are not interchangeable.** CCTP v2 has no `replaceDepositForBurn`; only v1 does. An in-flight v1 replacement is code-path-only until the live v1 TokenMinter supports the burn token at the current block. A deprecated v1 messenger often reverts `Burn token not supported`, leaving no pending v1 burn to replace. Probe `depositForBurn` or `burn` before rating the variant.
- **Two different sender checks.** `replaceDepositForBurn` checks the BurnMessage body's `messageSender`, while the MessageTransmitter checks the CCTP header's sender and the original attestation. xReserve forwarding runs as xReserve, so it can pass the TokenMessenger body check; the transmitter check still has to be exercised.
- **Off-chain policy is a separate gate.** `xReserve.withdraw` is permissionless and needs only a Gateway attestation. The Gateway API may reject `destinationRecipient == xReserve` or a forwarded amount that does not match the minted value; the repo's own stuck-funds test says Circle's off-chain services are expected to reject those cases. It does not prove a `replaceDepositForBurn` selector is rejected. State the policy as unverified, never as open or blocked without a live attestation test.

## Settlement / intents engines

The core property is global token conservation: per-account deltas are applied, then a
finalize step matches deposits against withdrawals per token and fails the WHOLE
execution on any unmatched remainder. Read the matcher (usually a greedy two-pointer
over sorted lists) and confirm per-account totals are preserved and each
(sender, receiver, token) pair is emitted once: that is what justifies an
`unreachable!()` on overflow. Also confirm the per-intent gate chain: signature →
domain/verifying-contract → deadline → signer holds the recovered key → nonce verified
AND committed.

## Flow EVM local PoC without a gateway signer

When a local Flow EVM bridge PoC needs a standard ERC20 but the EVM gateway signer
cannot be paired with the COA, submit the pre-signed raw EVM transaction through
Cadence `EVM.batchRun` instead of routing it through the gateway. Verify deployment
with `eth_getCode` and a nonce increment before trusting it.

- Build the raw transaction as LEGACY with gas price 0 and gas limit about 3,000,000.
  EIP-1559 typed transactions are rejected by `batchRun`, and a nonzero gas price can
  exhaust the batch gas budget.
- Onboard an EVM-native token with `batch_onboard_by_evm_address.cdc` before
  `bridge_tokens_from_evm.cdc`; otherwise the vault type does not exist.
- Use a separate Flow account with its own COA as the order owner. If the signing
  account's COA is also the bridge COA, owner and escrow are the same address and the
  bridge's post-transfer balance assertions fail for the wrong reason.
- Grant ERC20 allowance from the owner COA to the bridge COA with a Cadence COA
  `call` transaction; a raw transaction signed by an unrelated EVM key cannot approve
  on behalf of the COA.
- For conversion tests, record the exact UInt256 and UFix64 values on both directions.
  The bridge rounds EVM amounts DOWN to Cadence precision BEFORE escrow, so dust from
  an 18-decimal token stays with the owner rather than becoming stranded escrow.
  Treat that as a verified negative, not a finding, unless a separate path moves the
  truncated amount into escrow.

## Arbitrum Nitro bridge configuration read

For a program whose code is Arbitrum-authored but whose configuration is in scope, audit the live parameters, not the bytecode. Read the docs address table, then call both sides.

- `Rollup.owner()` and `CoreProxyAdmin.owner()` should be the same upgrade executor or timelock, not an EOA. Read `bridge()`, `inbox()`, `outbox()`, `sequencerInbox()` and compare with the published table.
- `Bridge.allowedOutboxes(Outbox)` and `Bridge.allowedDelayedInboxes(Inbox)` must both be true. `Bridge.activeOutbox()` returning zero is normal outside an execution; `AbsBridge` stores `EMPTY_ACTIVEOUTBOX` and returns zero, while `executeCall` checks `allowedOutboxes(msg.sender)` and sets `_activeOutbox` only around the call. Do not report the zero getter as a frozen bridge.
- `Inbox.allowListEnabled()`, `SequencerInbox.maxDataSize()`, `Rollup.confirmPeriodBlocks()`, `baseStake()`, `stakeToken()`, and `validatorWhitelistDisabled()` are configuration choices. An enabled validator whitelist is centralization, not a code defect.
- For every gateway, read `router()` and `counterpartGateway()` on both chains and assert the pairs are reciprocal. On the router, `getGateway(token)` must return the specialist gateway (for example WETH must map to the WETH gateway, not the default ERC20 gateway). A mismatch is the reportable configuration class; a correct pair is a verified negative.
- `Outbox.OUTBOX_VERSION()` and `l2ToL1Sender()` are read-only context. A zero `l2ToL1Sender()` outside an execution is expected.
