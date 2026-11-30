# Deploy pinned Vyper bytecode in Foundry

Use when a Vyper repo's tests need ape (heavy install, plugin drift) or when an ape
suite exists but the PoC must be a Foundry test. The contract under test stays the real
compiled Vyper code; only the test driver is Solidity.

## 1. Compile with the pinned version

Vyper's `# pragma version 0.4.2` is an exact pin (`==0.4.2`). A host `vyper` 0.4.3
rejects it. Install the exact version in a throwaway venv and always invoke that binary:

```bash
uv venv .venv-vy --python 3.13
uv pip install --python .venv-vy/Scripts/python.exe "vyper==0.4.2"
.venv-vy/Scripts/vyper.exe --version          # 0.4.2+commit.c216787f
```

In 0.4.2 the format is `-f bytecode`, not `bytecode_hex`; output is already `0x`-prefixed
hex. Also dump `-f abi` for reference.

```bash
.venv-vy/Scripts/vyper.exe -f bytecode contracts/StakedYFI.vy > bytecode/StakedYFI.hex
```

Loop every contract into `bytecode/<Name>.hex` so the test tree never needs the compiler.

## 2. Deploy the creation code from Solidity

Vyper constructor args are appended to the initcode as standard ABI encoding, exactly like
Solidity. Fixed arrays, dynamic strings and structs all encode with `abi.encode`.

```solidity
function _deploy(string memory name, bytes memory args) internal returns (address addr) {
    bytes memory code = vm.parseBytes(vm.readFile(string.concat("./bytecode/", name, ".hex")));
    bytes memory init = abi.encodePacked(code, args);
    assembly { addr := create(0, add(init, 0x20), mload(init)) }
    require(addr != address(0), name);
}
// StakedYFI(asset):            _deploy("StakedYFI", abi.encode(address(asset)))
// LiquidLockerDepositor(asset, scale, name, symbol):
//   abi.encode(asset, scale, "LL", "LL")
// LiquidLockerRedemption(genesis, yfi, lock, tokens[3], scales[3]):
//   abi.encode(g, yfi, lock, tokensArray, scalesArray)
```

Set `fs_permissions = [{ access = "read", path = "./" }]` in `foundry.toml`.

## 3. forge-std pitfalls on a vendored copy

- A copied `lib/forge-std` can have an EMPTY `lib/forge-std/lib/ds-test` directory (the
  submodule was never initialized). Compilation then fails on `ds-test/test.sol`. Fix:
  `git clone --depth 1 https://github.com/dapphub/ds-test lib/forge-std/lib/ds-test`.
- Older vendored forge-std lacks `vm.trim`. Do not use it; `vm.parseBytes(vm.readFile(path))`
  works because the hex file has no trailing whitespace.
- Older `assertEq` has no uint overload for rational literals: write `uint256(10e16)`.

## 4. Reading Vyper getters with cast

`cast sig` takes the BARE signature, never the return types. `cast sig
"packed_components(address)(uint256)"` silently yields an empty selector and the call hits a
random function (usually returning 0), which looks like missing state.

```bash
cast sig 'packed_components(address)'                 # selector only
cast call $C 'packed_components(address)(uint256)' $A --rpc-url $RPC
```

Multi-word returns (Vyper struct/array getters) print as several values with `cast call`; if
you decode raw hex yourself, split into 32-byte words.

Public `HashMap`/array getters exist for every public storage var, so live config can be read
without source: `staking(uint256)`, `depositors(address)`, `normalized_weights(uint256)`.

## 5. Validate the harness against the repo's own numbers FIRST

If the repo ships ape tests, port one exact scenario (amounts, timestamps, expected pending)
into Foundry and require byte-equal numbers before fuzzing. This proves the bytecode deployed
is the code the authors tested and that your wiring of hooks/depositors matches. Only then add
invariant fuzzes; a mismatch at this stage is a harness wiring bug, not a finding.

## 6. Live mainnet-fork path

```solidity
vm.createSelectFork(vm.envOr("FORK_RPC", string("https://ethereum-rpc.publicnode.com")));
deal(YFI, alice, 100e18);         // StdCheats ERC20 deal, finds the balance slot
vm.prank(alice); token.approve(target, type(uint256).max);
```

`vm.warp` works on forks; the stYFI stack has no external oracle on the staking path, so
warping a full epoch is safe. Do not warp contracts that read Chainlink/Pyth unless the mocks
or the target tolerate stale feeds. Impersonating a contract (`vm.prank(vault)`) is test-only,
not an attack path; never present it as one.

## 7. Hook-caller maps: key by msg.sender, not by the token

A distributor that stores `depositors[msg.sender] = idx+1` is keyed by the contract that
CALLS the hook, which is the middleware, while `staking[idx]` is the depositor token. The
constructor may take one array and the deployer may remap with `set_depositor`; verify live:

```bash
cast call $LLRD 'depositors(address)(uint256)' $MIDDLEWARE   # 1/2/3 if wired
cast call $LLRD 'depositors(address)(uint256)' $DEPOSITOR    # 0
cast call $LLRD 'staking(uint256)(address)' 0                # depositor token
```

Wiring a test with `depositors[depositor]` makes every hook revert on `depositors[msg.sender]-1`
and reads as a protocol brick. Wire `dep.hooks = middleware`, `middleware.upstream = dep`,
`middleware.downstream = distributor`, then remap with `distributor.set_depositor(dep, middleware)`.

## 8. Report the real revert location

Long Vyper traces print the full initcode and blow the output window. Redirect to a file and
grep, or add `console.log` checkpoints:

```bash
forge test --match-test test_x -vvvv > trace.txt 2>&1
grep -nE 'Revert|::(deposit|unstake|claim|sync)' trace.txt | tail -20
```

A revert in a setup helper is usually a missing whitelist/claimer (`claimers[msg.sender]`),
an unset hooks address, or a component added at the wrong epoch, not a target bug.
