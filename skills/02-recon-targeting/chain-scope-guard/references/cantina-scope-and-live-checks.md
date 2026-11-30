# Cantina program scope and live-instance checks

Use when a Cantina program defines scope by repo path, release label, or a deployment table. The program page can be JS-heavy; the API is the reliable source.

## Program API

```bash
curl -sS 'https://cantina.xyz/api/v0/opportunities?status=live&limit=100' -o cantina_live.json
```

Each item carries `id`, `company` (an object, not a string), `status`, `totalRewardPot`, `submissionFee`, `kycRequired`, `totalFindings`, `allowedSeverities`, `timeframe`, and `assetGroups`. Find the target by `id` and save the raw JSON.

`assetGroups` is a list. Each group has `description`, `outOfScope`, `assets`, and `subGroups`. Address entries may sit in `subGroups`, so count `assets` and `subGroups[].assets` before concluding the list is empty. A description such as `All contracts under /src, excluding anything explicitly marked deprecated or in-development. Latest main at time of submission.` is the actual scope wording; quote it rather than paraphrasing.

Read `allowedSeverities` before investing. A program can pay only `critical` and `high` while the page headline suggests more; a Medium finding is not payable there, and the submission fee or deposit is a real cost. Read the platform's deposit/refund policy separately.

## Release-labeled scope

- A repo can have no tags and no releases even when the scope says `release v1.7.0 or higher`; the version may live only in `CHANGELOG.md` and `package.json`. Do not assume a tag exists.
- Call the version getter on every listed deployment, not just one: `cast call <addr> "version()(uint256)" --rpc-url <rpc>`, `cast call <addr> "ID()(uint256)"`, `cast call <factory> "isRegisteredVault(address)(bool)" <vault>`, `cast codesize <addr>`, `cast codehash <addr>`.
- If no listed address reports the labeled release, the class is empty at that moment. A repo-level finding in undeployed code is not a live loss of funds; mark it source-only and name the missing deployment as the unblock.
- A docs-canonical address can be a dev build. Compare its bytecode with the paid commit's artifact before calling it in scope; a length or codehash mismatch means the docs address is provenance, not the paid deployment.

## Proxy and implementation

```bash
# EIP-1967 implementation slot
cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url <rpc>
# live bytes vs local artifact
cast codehash <addr> --rpc-url <rpc>
cat runtime.hex | tr -d '\n\r' | cast keccak
```

The listed proxy is the report target. An implementation reached through the slot is provenance unless the program lists it. Byte-identity transfers to the proxies whose own slots resolve to that implementation, never to the implementation address itself.

## Cross-program mapping

The same codebase can be covered by two programs while only one lists the live instance. A codebase-level program does not automatically cover a differently deployed vault, and a vault-level program can cover an instance that the codebase program excludes by version. Map every live instance to the program that explicitly names its address before any fork, PoC, or report; run `--explain` on that proxy.
