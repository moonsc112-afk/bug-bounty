# audit-competition-hunt reference

Material moved out of SKILL.md. Load on demand.

## Acquire + set up

- Verify a competition mirror is byte-identical to the named upstream commit BEFORE deep reading: `curl -sL https://api.github.com/repos/<upstream>/commits/<sha> | jq -r .commit.tree.sha` versus `git -C <mirror> rev-parse HEAD^{tree}`. A match rules out injected or stale code and lets you trust upstream docs/tooling; a mismatch changes the entire hunt and must be resolved first.
- Clone each scope repo at its PINNED commit, not the default-branch tip:
  `git clone <url> && git -C <dir> checkout <sha>`.
- Solidity / Foundry scope: the repo's `justfile` `deps:` target lists pinned
  deps. `forge install --no-git` FAILS on Windows with "Access is denied. (os
  error 5)" - clone the deps MANUALLY into `lib/<name>` at the pinned commits
  instead (git-bash `git clone` + `checkout` works). Typical set: forge-std,
  openzeppelin-contracts, openzeppelin-contracts-upgradeable, solmate, solady,
  plus any in-repo dep (e.g. a nitro-validator). Then `forge build`.
- Solidity scope whose `foundry.toml` sets `libs = ['node_modules']` needs a JS
  install, not `forge install`. When `package.json` carries GitHub-URL deps
  (`github:owner/repo#tag`, a bare git URL, an `npm:` alias), npm on Windows can
  die with `spawn EPERM` / `errno -4048` from `@npmcli/git` and install NOTHING
  (`--ignore-scripts` does not help - the failure is the git spawn, not a
  lifecycle script). Working sequence: write a SEPARATE minimal `package.json`
  containing only the registry deps (keep the `npm:` aliases), `npm install
  --no-audit --no-fund --ignore-scripts` there, MOVE the resulting
  `node_modules` into the repo, then `git clone --depth 1 --branch <tag>` each
  git dep into its remapping path by hand. Verify against `remappings.txt`
  (which folder each import prefix expects) rather than guessing folder names.
- A PUBLIC SOURCE EXPORT may ship only `src/` - the `test/` tree the security
  notes reference can be absent. Check for it before planning to extend the
  target's own harness; if missing, budget for writing the deployment/setup
  from scratch and treat the notes' test names as behaviour specs, not runnable
  code.
- Static scan: `slither . --filter-paths "lib/|test/|scripts/" --exclude-informational --exclude-low`.
  TRIAGE before reporting: `msg-value-in-nonpayable` on a LIBRARY function is a false
  positive whenever a payable entrypoint reaches it by `delegatecall` - slither does not
  follow delegatecall reachability, and `msg.value` survives the delegatecall. Confirm by
  reading the entrypoint (`external payable` + the delegatecall site) instead of counting
  the finding; an entire scan of a delegatecall-heavy codebase can consist of nothing but
  this one detector. Same shape for internal/virtual override chains the reachability
  analysis misses.
- Rust / rollup scope: toolchain pinned in `mise.toml` / `rust-toolchain.toml`;
  the PoC needs the devnet (heavy full build).
- "Source lib/forge-std/src/Vm.sol not found" has TWO distinct causes; check for `.gitmodules` first. With submodules, a shallow clone leaves them empty: `git submodule update --init --recursive --depth 1` (deep recursion may fail on nested submodules - partial init is usually enough). With NO `.gitmodules` and a gitignored `lib/`, that command does nothing: run the repo's pinned `forge install --no-git ...` recipe from its `justfile`/README before `forge test`. `forge build` compiles only `src/` and can look green while the test tree still cannot import forge-std, so validate one small suite, not just the build.
- A repo containing a file named after a RESERVED WINDOWS DEVICE NAME (`aux.rs`,
  `con.rs`, `prn.*`, `nul.*`, `com1.*`, `lpt1.*`) CANNOT be checked out on Windows:
  git aborts with `error: invalid path '...aux.rs'` and leaves the ENTIRE working
  tree empty (the clone looks present, `git log` works, but no files). `core.longpaths`
  does not help - it is a Win32 name restriction, not a path-length one. Clone such
  repos inside WSL (ext4) instead; that is also where the Rust toolchain lives.
  Real case: `Near-One/omni-bridge` has `light-clients/utxo/btc-types/src/aux.rs`.
- The terminal tool strips shell VARIABLES (`$c`, `$A`, `$R`) from the command
  before the shell sees them, even inside single quotes, so a
  `for c in ...; do git show $c; done` loop silently runs with an empty value.
  Applies to plain commands and to `wsl -d <distro> -- bash -lc "..."` alike.
  Pass LITERAL values/paths, or write a script file and execute that. Loops over
  commits/paths are the usual victim.
- READ the target's own security notes FIRST: a `Known_issues` repo (audit PDFs +
  contest-known-issues) AND any in-repo `SECURITY.md`. Multi-leg monorepos ship one
  `SECURITY.md` PER LEG (`evm/`, `solana/`, ...), each with a "Design Decisions
  (Non-Issues)" list and a "Known Issues" list - everything named there is out of
  scope, and the non-issues list tells you which permissionless-looking functions
  are intentional (so you do not report them). Extract the PDFs and grep them for
  your hypothesis BEFORE spending time on it: an issue already named in a
  Zellic/Sherlock report is out of scope.
  Extract with pypdf and silence the fontTools noise:
  `warnings.filterwarnings("ignore")` + `import logging; logging.disable(logging.CRITICAL)`.

  Then MINE the accepted-behaviour list for invariants instead of only skipping it.
  A "reviewed and accepted / known and out of scope" document is the team's own
  statement of what they believe always holds, and each entry is a ready-made
  hypothesis: "the drain never reverts on one entry", "a holder can always queue
  their whole free position", "no funds move and no accounting changes", "a new
  holder can never reach rewards notified before its mint". Breaking a stated
  invariant is in scope even though the surrounding behaviour is accepted. Read
  for the explicit carve-outs ("the milder case ... is NOT accepted") - those are
  the team pre-committing to a severity boundary, so they are the cheapest valid
  findings to aim at. Also treat a stated premise as an attack surface: if the doc
  argues a path is safe BECAUSE some call cannot revert, find a cast/check in that
  call that can.

  GREP THE EXACT SYMBOL a note names before reasoning about it. Notes use loose names and
  interfaces carry declared-but-unused errors, so a mechanism the prose implies may not
  exist in code at all. The config struct's NatSpec is frequently the authoritative
  statement and can contradict the prose outright. Confirm presence/absence by symbol
  search, then quote the code comment that settles it.

  Before reporting a cast/check that CAN revert as a queue-freezing DoS, compute the
  trigger ratio with REALISTIC magnitudes (actual token total supplies, the configured
  dust floor). A `toUint128` needing `supply/backing > 2^128 / amount` is unreachable when
  `amount` is bounded by a real token supply. Write the arithmetic into the dismissal so
  the next pass does not re-open it, and check the other casts on the same path - a cast
  of a value that is ALREADY the narrow type cannot overflow.

  Generalize that: derive the protocol's accounting identity (for a lending market,
  `unlent + loans == deposits + feeOwed`) and prove the risky subtraction bounded by it
  BEFORE spending fuzz runs. A liquidation cap that binds only when the seized value is
  below `repaid * incentive`, or a write-off whose fee leg is bounded by
  `loans - deposits <= feeOwed`, are dismissals valid for every input. Keep the algebra in
  the trace alongside the campaign count — an algebraic proof and a fuzz campaign are
  complementary evidence, not alternatives.
