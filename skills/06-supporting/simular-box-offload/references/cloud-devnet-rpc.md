# Exposing a node devnet RPC from a cloud sandbox

Use when a PoC needs a live chain endpoint and the node runs inside a cloud sandbox (Docker Agentic Platform, Simular Box, a remote VM) rather than on the host. This is a bring-up and connectivity recipe; it is not a substitute for reading the competition's stated PoC environment.

## Choose the exposure path

1. **Console port-forward first.** If the platform offers "Connect via a Port", publish the node's RPC port from the sandbox UI. It needs no local CLI install and no SSH key setup.
2. **SSH tunnel as fallback.** Install and log in to the platform CLI on the operator's machine, run its SSH setup command, then forward the port with `ssh -N -L <port>:127.0.0.1:<port> <sandbox-id>@<platform-host>` from the Hermes host.
3. **MCP Gateway is not a substitute.** An OAuth connection to a platform's MCP gateway gives access to the servers connected in that platform's own UI. It does not publish a sandbox port, and a successful OAuth flow that yields only unrelated productivity tools provides no devnet control. Inventory the discovered tools before assuming otherwise.

## Bring-up order: prove each layer before debugging the next

1. **Prove the sandbox is actually running the node.** From the sandbox shell: `ss -ltnp`, `curl` a JSON-RPC `eth_chainId` to `127.0.0.1:<port>`, and `docker ps --format '{{.Names}}\t{{.Ports}}'`. If all three are empty, there is no listener and no container, so a port-forward cannot work yet. Note that `ss` with stderr discarded can also be empty because the binary is missing; use the other two probes as the deciding evidence.
2. **Check the toolchain.** `for x in git curl docker just cargo rustc forge; do printf '%-8s ' "$x"; command -v "$x" || echo MISSING; done`, plus `docker info` to confirm the daemon, and `df -h /` / `free -h` before starting a build.
3. **Install what is missing inside the sandbox**: rustup, `just` from its official installer, foundry via `foundryup`. Export one PATH covering `~/.local/bin`, `~/.cargo/bin`, `~/.foundry/bin` before any build step.
4. **Clone the pinned source.** Fetch the exact SHA explicitly (`git fetch --depth 1 origin <sha>` then `git checkout --detach FETCH_HEAD`); a depth-1 clone of the branch tip will not contain a non-tip pinned commit.
5. **Apply the scope's devnet setup patches in their mandated order** with `curl -fsSL` and `git apply --3way`, printing each return code. Some patches do not apply standalone, so treat order as part of the recipe. Never skip a failed patch silently.
6. **Apply the scope's test-environment rules before starting**, e.g. removing a resource-metering flag from the compose file when the scope disables it.
7. **Start the node** with the repository's documented devnet recipe, then re-probe locally: `docker ps` must show the port mapping and the local `eth_chainId` must return a hex value.
8. **Open the Console port-forward** and copy the generated HTTPS URL. Probe that URL with `eth_chainId`. A body of `Port unavailable` means nothing is listening behind the proxy or the forward was closed, not that the URL is malformed.
9. **Register the stdio MCP bridge** with `EVM_RPC_URL` set to that URL. Verify the MCP handshake and the RPC reachability as two separate checks: a connected MCP server only proves the bridge runs. New servers need `/reload-mcp` or a new session before tools are callable in chat.

## Pitfalls

- A public forwarded port is unauthenticated. Use devnet keys only; never send a funded mainnet key or a real credential through it.
- Check `web3_clientVersion` and the block number before testing feature-gated behavior. A live endpoint is not necessarily past the activation height the finding depends on.
- Empty shells are not proof of a broken platform. Build the chain of evidence from toolchain presence, local RPC, docker state, then forwarded URL, and stop at the first failing layer.
- Keep the printed return codes and the final client version in the handoff note so a later session can tell whether the endpoint is still the same build.
