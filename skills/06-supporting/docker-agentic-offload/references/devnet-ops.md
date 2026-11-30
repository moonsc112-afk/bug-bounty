# Operating a devnet inside a Docker Agentic Platform sandbox

Use with `docker-agentic-offload` when the sandbox holds a running rollup/devnet and the agent must inspect or PoC it.

## Reach the sandbox

- `sbx --cloud exec <id> bash -lc '<cmd>'` — Docker lives on the login shell's PATH, not the bare exec PATH.
- `sbx --cloud cp <local-path> <id>:/absolute/path` — transfer probe scripts instead of hand-typing long code through exec.
- `sbx --cloud port publish <id> <port> --json` — publish each endpoint the PoC needs (L2 and L1 are different ports). Probe the returned URL with a JSON-RPC call before trusting it.

## Locate services

- Deployment addresses are written by the devnet setup into files such as `.devnet/l2/configs/l1-addresses.json` under the repo root; find them from the sandbox shell instead of guessing well-known addresses.
- Container DNS names do not resolve from the sandbox host and the docker bridge often has no route from it. Do not try to reach a container by its bridge IP; use the published URL.
- Get a container's networks with `docker inspect --format '{{json .NetworkSettings.Networks}}' <name>` when confirming which process owns a port.

## Liveness and recovery

- `Port unavailable` from a published URL means the backing container is stopped or unhealthy, not that MCP or the URL is wrong. Check `docker ps`, then `docker start <name>` or `docker restart <name>` and re-probe `eth_chainId`. A client stuck at `health: starting` may need an explicit restart.
- Container exits are not automatically a vulnerability: check `OOMKilled` and the exit code, read the log tail, and look for a panic before attributing a crash to a submitted transaction. Report a time correlation as a correlation, not a finding.
- Lifecycle changes reset TTL and can drop port forwarding; extend TTL and re-publish if a probe fails.

## Probe patterns

- Batch JSON-RPC: send an array of `eth_getBlockByNumber` requests with `true` for full transactions, in chunks of roughly 250-400 ids. Larger batches get gateway 502s. Sort responses by id before use, and retry missing ids individually.
- For Base devnets, read the sub-second clock from `transactions[1]` of each block: selector `0x86bdf394` on predeploy `0x4200000000000000000000000000000000000030`, with the trailing 32-byte word holding the millisecond part. The expected Denim cycle is 0/200/400/600/800.
- L1 portal deposits encode `abi.encodePacked(msg.value, value, gasLimit, isCreation, data)` in the event's `opaqueData`; decode the gas limit from that layout before claiming an oversized deposit.
- Derivation lags the L1 head by many blocks. Do not conclude that a deposit was dropped until the derivation pipeline's `l1_origin` has passed the L1 block containing the event, and recheck after container restarts.
- A transaction accepted into the pool but never included is not a block-limit violation. Confirm with a receipt lookup and the header's `gasUsed`/`gasLimit` before asserting over-limit execution.
