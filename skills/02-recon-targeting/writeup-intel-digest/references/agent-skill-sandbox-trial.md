# Agent skill or CLI sandbox trial

Use when the user picks a follow-up to actually try a vetted third-party agent
skill or CLI. The audit verdict already exists; this procedure decides whether
the artifact really runs here and what it produced. Keep the live profile
untouched.

## Procedure

1. **Stage a pinned artifact outside the live skills tree.** Download the
   release tarball named by the docs, verify its checksum, and extract into a
   lab directory. For an npm package, read the exact version, `engines`, `bin`
   and `dist.integrity` from `https://registry.npmjs.org/<pkg>` (URL-encode the
   scope), download the `dist.tarball`, convert the base64 integrity to hex with
   `echo -n "<base64>" | base64 -d | od -An -tx1 | tr -d ' \n'`, and compare it
   with `sha512sum <file>`; a Node tarball uses its `SHASUMS256.txt` entry with
   `sha256sum -c -`. Do not install from the default branch merely because it
   is newer than the pinned release.
2. **Build an isolated runtime.** Set `HOME` to a lab directory so the
   installer cannot touch the real agent config or shell rc. If the tool
   declares a Node engine and the system Node is older, install the matching
   Linux Node tarball from `nodejs.org/dist/latest-vXX.x/`: parse
   `SHASUMS256.txt`, download, verify, extract into the lab, and prepend its
   `bin` to `PATH`. Use a native Linux Node for shebang scripts rather than a
   Windows `node.exe` path inherited through WSL.
3. **Dry run, then install.** Capture the installer's mutation list, compare it
   with what the audit promised, then run the real installer. Verify with the
   tool's own `doctor` and `validate` commands. Report warnings that affect the
   trial, such as a missing reviewer model, instead of silently accepting them.
4. **Smoke test the smallest documented mode** against a throwaway project,
   with every artifact inside the lab. Drive the tool's own completion gate
   (`finish` or equivalent) and clear blockers through its CLI setters rather
   than hand-editing its state files; a commit and tag may be required before
   the gate accepts a run.
5. **Inspect the output yourself.** A mechanical screenshot matrix reporting
   zero defects does not prove the intended interaction happened. Open the
   produced screenshot and confirm the expected state is visible. If it is
   missing, fix the interaction selector, favouring a stable CSS id over visible
   text, and re-shoot before claiming success.
6. **Report what was actually run.** Name the installed version, the commands,
   checks passed, remaining warnings, and artifact paths. Promo metrics stay
   attributed to their author; the trial proves only what you executed.

## Pitfalls

- Long installs and native-dependency downloads can outlast one tool-call
  timeout. Run the install from a script that writes a status marker and an
  exit code, launch it as a background process, then poll the marker in short
  separate calls until it exits. A foreground timeout sends SIGHUP and leaves
  an empty `node_modules`. Never start a second install while one is still
  running. WHY: an interrupted package manager leaves a half-built tree that
  reads as a broken package rather than an interrupted install.
- When npm dies during peer resolution with an arborist `edgesOut` error, retry
  the same pinned version with `--legacy-peer-deps` before changing Node or
  suspecting the artifact. WHY: the failure is in npm's ideal-tree builder, so
  swapping versions destroys the pin the audit was based on.
- Drive WSL commands from a script file with an explicit `PATH`, not an inline
  `export PATH=...:$PATH` through `wsl -- bash -lc`. WHY: inherited Windows PATH
  entries contain spaces and get word-split into invalid `export` arguments, so
  the setup looks successful while nothing after the export runs.
- Run the documented smoke test with the tool's default auth; do not set an
  explicit-credential or hardened mode before the baseline. WHY: those modes
  strip automatically resolved loopback secrets, so a working tool returns 401
  and the trial reports a false defect.
- Recommend a cloud sandbox for heavy browser or model downloads when the
  laptop should stay lean, before repeating the download locally.
- A release tarball can omit the repository's test directory even when the
  package manifest defines a test script. A zero-test run is not a passed suite.
- Keep the lab on the same disk as the other large tools where practical and
  record its absolute path so a later session can reuse it rather than
  reinstalling.
