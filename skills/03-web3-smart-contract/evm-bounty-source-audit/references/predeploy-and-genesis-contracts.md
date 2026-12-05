# Auditing predeploys and genesis system contracts

Use when the target is a chain-level predeploy (native token, system contract,
proxy admin) that has no repository source and whose state ships in the node's
`genesis.json` alloc. The workflow is: locate the deployed state, identify the
proxy slots, recover the ABI, check the initializer, then prove or refute the
safety properties the design relies on.

## Locate the deployed state

1. Find the address constant in the node crate, for example
   `grep -rn "NATIVE_.*_ADDRESS" crates/ | head`.
2. Load the alloc entry for every network:

```python
import json
d = json.load(open('assets/mainnet/genesis.json'))
a = {k.lower(): v for k, v in d['alloc'].items()}[addr]
# a['code'], a['storage'], a['nonce'], a['balance']
```

3. The alloc is the deployed truth. A repo artifact for the same contract can be
   unlinked: Hardhat writes `__$<hash>$__` library placeholders that break
   `bytes.fromhex`. Use the alloc code for any disassembly, or link the artifact
   first.

## Identify a proxy and its slots

Walk the runtime and record every `PUSH32` constant, then find the one followed
by `SLOAD` and a `DELEGATECALL` whose target comes from that load:

```
PUSH32 <slot A>; SLOAD; ... DELEGATECALL   -> slot A is the implementation slot
PUSH32 <slot B>; SLOAD; ...                -> slot B is the admin slot
```

Cross-check rather than assuming the standard EIP-1967 constant. FiatTokenProxy
uses `0x7050...` for the implementation and `0x10d6...` for the admin (keccak of
`org.zeppelinos.proxy.*`), and the proxy itself exposes
`admin()/implementation()/changeAdmin/upgradeTo/upgradeToAndCall`.

Read both slots from every genesis file. An admin that has zero-byte code in all
of them is an EOA: the upgrade authority of the token behind every native balance
is a single key. That is a centralization property of the deployment, not an
attacker-reachable defect, so report it as informational at most.

## Recover the ABI without source

Extract every `PUSH4` and match `keccak256(signature)[:4]` against a candidate
table for the expected protocol (ERC20, FiatToken, OZ ProxyAdmin, Timelock,
Safe). The matched set identifies the implementation. FiatTokenV2 answers with
`mint`, `burn`, `blacklist`, `configureMinter`, `masterMinter`, `permit`,
`pause` and `initialize(string,string,string,uint8,address,address,address,address)`.
That identification is what tells you which slot is the implementation when the
constants are not the standard ones.

Unmatched `PUSH4` values are usually string or padding fragments; do not treat
them as selectors.

## Check initializer state from the genesis builder

The storage is written by the genesis builder script (`scripts/genesis/*.ts`).
Read it instead of guessing the layout:

- A packed slot written as `concat([toHex(1n, { size: 12 }), address])` puts the
  bool at storage offset 20 of that slot (`initialized = true` for FiatToken).
- `_initializedVersion` written to `3` means V1 `initialize` and every
  `initializeV2*` already ran, so a re-initialization report is dead on arrival.
- Confirm against the alloc: non-empty name/symbol/currency shows the proxy was
  initialized rather than shipped blank.

A blank proxy with `_data` empty in the constructor is the real critical case:
anyone can call `initialize`. Check the deployment path, not only the final
state.

## Prove require-on-external-call atomicity from bytecode

When a patched implementation calls back into a precompile (native mint/burn),
the two ledgers can only diverge if the call result is ignored. Find the error
string, then dump around it:

```
MLOAD; PUSH2 <continuation>; JUMPI; PUSH1 0; DUP1; REVERT
```

That is `require(ok, "...")`: a failed external call reverts the whole frame, so
the ERC20 update and the native transfer are atomic. A result that is only
logged, or a `JUMPI` that continues on failure, is the finding.

## Caller-gate reachability: who can become X

When a precompile gates on `caller == <contract>`, enumerate every mechanism
that can set the caller before calling the gate sound.

- A subcall precompile that rebuilds a child frame with `caller = sender` is safe
  only if the EVM layer enforces `child.caller == caller || child.caller == tx.origin`.
  Verify that check in the frame init (`grep -n "sender spoofing" crates/evm/src/`),
  not in the precompile; the precompile itself does no check.
- Read the allowlist of contracts allowed to invoke the spoofing precompile. A
  user-facing wrapper that forwards `msg.sender` is fine: the EOA is `tx.origin`.
  A contract in the middle is rejected because its address is neither the
  allowlisted caller nor `tx.origin`.
- Consequence to state in the verdict: a user can only impersonate themselves,
  so `sender = <token address>` is unreachable from an EOA transaction.

## Verdict shape

Separate three outcomes: unreachable by an unprivileged actor, reachable but
informational (centralization, deployed-config), and reachable with loss of
funds. A predeploy pass that ends in the first two is a coverage artifact, not a
payout, and the write-up should say so with the exact guards quoted.
