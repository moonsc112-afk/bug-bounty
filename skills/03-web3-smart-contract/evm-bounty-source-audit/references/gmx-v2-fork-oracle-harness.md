# GMX v2 fork harness: live addresses, static oracle, real prices

Use when a GMX-synthetics-style protocol needs a real deposit/withdraw round trip on a fork, or when its preview calls panic under synthetic prices.

## 1. Resolve live addresses yourself; do not trust the docs page

A docs address set can be entirely stale while the protocol is live. Derive it on chain:

1. Read the role hash as `keccak256(abi.encode("CONTROLLER"))`. The raw `keccak256("CONTROLLER")` returns an empty member set and kills the route.
2. Enumerate members with `RoleStore.getRoleMembers(bytes32,uint256,uint256)` from a known deployment artifact or a handler constructor arg.
3. For each member, probe `depositHandler()`, `withdrawalHandler()`, `depositVault()`, `withdrawalVault()`, `dataStore()`, `roleStore()`, `oracle()`. Collect the set that points at a consistent dataStore.
4. Identify the real router by pulling Sourcify `fields=sources` for each candidate and checking for `contracts/router/ExchangeRouter.sol`. Follow router -> handler -> dataStore/roleStore/oracle rather than using published addresses.
5. The handler must be a CONTROLLER in the live RoleStore; a handler that is not can neither write DataStore nor record transfer-ins, and `createDeposit` reverts `Unauthorized(handler, "CONTROLLER")`.

## 2. Wire a static oracle provider (harness only)

The live provider interface can differ from the repo's `IOracleProvider`. Implement exactly what the deployed contract calls:

- `getOraclePrice(address token, bytes data) returns (ValidatedPrice)` with the LIVE struct shape. A 7-field struct `(token, min, max, rawMin, rawMax, timestamp, provider)` is common; returning the older 5-field shape yields an empty revert when the oracle decodes it.
- `shouldAdjustTimestamp()`, `isChainlinkOnChainProvider()`, `shouldCheckRefPrice()` returning false. A missing `shouldCheckRefPrice()` causes an unrecognized-selector revert.
- Decode the price pair from `data` and return `block.timestamp` as the timestamp.

Then, from an impersonated CONTROLLER member, set two DataStore keys:

- enabled: `keccak256(abi.encode(keccak256(abi.encode("IS_ORACLE_PROVIDER_ENABLED")), provider))` = true
- per token: `keccak256(abi.encode(keccak256(abi.encode("ORACLE_PROVIDER_FOR_TOKEN")), oracle, token))` = provider

Set the mapping for EVERY token the action prices (index, long, short), not just one. Check the existing value first: a nonzero value is the real provider, not an unset key.

This changes the trust model. Label the artifact as a harness, never as a permissionless exploit.

## 3. Fund the action without ROUTER_PLUGIN

Vaults commonly use a balance-delta `recordTransferIn`. A plain ERC20 transfer to the vault is enough. The router's `sendTokens` path requires the caller to hold ROUTER_PLUGIN, which the router usually does not, and fails with `Unauthorized(router, "ROUTER_PLUGIN")`. Skip it.

## 4. Execute the lifecycle

- Deposit: `ExchangeRouter.createDeposit(params)` from the user, then `DepositHandler.executeDeposit(key, SetPricesParams(tokens, providers, data))` from an ORDER_KEEPER member.
- Withdrawal: transfer GM to the withdrawal vault, `createWithdrawal(params)`, then `executeWithdrawal(key, oracleParams)` from the keeper.
- `SetPricesParams` is `{address[] tokens, address[] providers, bytes[] data}`; each `data[i]` is `abi.encode(minPrice, maxPrice)` for that token.

### Orders, liquidation and ADL

Pull `createOrder`'s tuple from the deployed ABI, not from the repo interface. A live `CreateOrderParams.numbers` can carry an extra `initialCollateralDeltaAmount` as its second field; hand-writing the older shape produces an empty revert at `createOrder` because the selector never matches, which reads like a protocol gate.

Set `acceptablePrice` by side: an increase long accepts `type(uint256).max`, a decrease long accepts `0`. Reversing it raises `OrderNotFulfillableAtAcceptablePrice`. Critically, `executeOrder` CATCHES that error and cancels the order while returning success, so a "successful" close that returns no collateral is a cancelled order. Prove the position changed with a balance delta or the position event, never with the absence of a revert.

Liquidation orders cannot be created through the router (`OrderTypeCannotBeCreated`). Call `LiquidationHandler.executeLiquidation(account, market, collateralToken, isLong, oracleParams)` from a LIQUIDATION_KEEPER member. Resolve the handler by scanning CONTROLLER members for `decreaseOrderExecutor()`. ADL's `executeAdl` reverts `Unauthorized(handler, "CONTROLLER")` from an EOA keeper, so it cannot be driven directly from a fork test without a controller contract; record that as a coverage gate, not as a closed protocol path.

## 5. Get real prices from the oracle event

Synthetic prices are the most common false blocker. `Oracle.getPrimaryPrice` reverts outside execution because prices are set and cleared per transaction, and the production provider rejects callers other than the Oracle. The authoritative source is the generic event:

1. Find `OraclePriceUpdate` logs on the EventEmitter and get the authoritative event signature with `cast 4byte-event <topic0>`; do not hand-build the nested `EventLog1` tuple.
2. Decode with `cast decode-event --sig '<signature with indexed markers>' --topics <t0,t1,t2> <data>`. The sig must include `indexed` on the indexed fields or cast rejects the topic count.
3. Read `minPrice`/`maxPrice` per token. Scale is `1e(30 - tokenDecimals)`, so `usd = amount * price / 1e30`. Wrong scale either panics with 0x11 inside the protocol math or cancels the action for minting zero.

## 6. Measure the invariant correctly

Record token balances immediately before the action. After the action, compute per-token deltas and include every output token. Convert each with `amount * price / 1e30` and assert `usdOut <= usdIn`. Log the relevant accounting key (for example the lent impact amount) and assert it stayed at its expected value.

A clean result showing fees lost and the accounting key unchanged is a PASS of the invariant, not a finding. Record it in the coverage ledger and move to a different hypothesis.

Repeat the round trip at least three times inside one test before writing the negative. Fees and impact must stay linear per cycle (a fixed loss each pass); a cycle that returns more than it put in, or a per-cycle loss that shrinks as supply grows, is the finding. Running the cycles on the same vault and the same keeper also proves the accounting keys reset correctly between actions, which a single round trip cannot show.

Stack-too-deep in a large Foundry test is fixed by moving arithmetic into a helper with three arguments and storing pre-action balances as contract state instead of locals; `via_ir` alone does not always resolve it.
