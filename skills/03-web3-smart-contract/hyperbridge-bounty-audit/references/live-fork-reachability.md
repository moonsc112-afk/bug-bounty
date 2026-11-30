# Live-fork reachability for Hyperbridge EVM findings

Use this when a finding needs a config state that no live host currently has, such as a second state machine, a removed state machine, or a newly installed handler. A fork test proves the deployed contracts execute the path without deploying a fresh mock. It does not prove the current live config is exploitable.

## Recipe

1. Fork the live chain in Foundry:

   ```solidity
   vm.createSelectFork(vm.envString("ETH_RPC_URL"));
   ```

   Run with `ETH_RPC_URL=<rpc> forge test --match-contract <PoC> -vv`.

2. Read `hostParams()` from the live host and resolve every address from it. Do not reuse an address from a config file or an old deployment. A host that migrated to `OwnableHandler` rejects the old `HandlerV2` address on `storeStateMachineCommitment` with `UnauthorizedAction`.

3. Simulate the governance config change by pranking the live hostManager and calling `updateHostParams` with the new state-machine array. Appending an id initializes `latestStateMachineHeight[id]` to 1, which is what `handleConsensus` requires before it stores an intermediate. For removal, replace the array with a non-empty set that excludes the target id; `updateHostParams` rejects an empty array. Then assert `latestStateMachineHeight[id]` is still non-zero and that `handleConsensus` still accepts the removed id. This proves stale trust without needing a second real state machine.

4. Simulate a valid consensus result for the new id. For a single-leaf MMR, build the request, use `overlayRoot = request.hash()`, empty multiproof, `leafCount = 1`, then prank the live handler and call `storeStateMachineCommitment`.

5. If `challengePeriod() != 0`, warp past it after storing the commitment. Keep the request timeout in the future.

6. Call the live `HandlerV2.handlePostRequests` and assert the live token balance or other state change. Use the live fee token and live app address; this catches bytecode, interface, and storage assumptions that a mock hides.

## Pitfalls

- `EvmHost` has a payable fallback, so cast with `EvmHost(payable(HOST))`; a plain `EvmHost(HOST)` does not compile.
- Solidity address literals must be checksummed, or the compiler rejects them before the test runs.
- `request.dest` is the chain identifier string, not the host address: use `bytes(host.host())`.
- The fork proves deployed bytecode and storage. The governance update is simulated. Do not describe the result as a live exploit; label it latent and state which step was simulated.
- A live fork test can be slow because the repo has a large via-ir test tree. Run it detached with a log and done marker; a timed-out cell does not kill the child `forge`.
