# Skill-pack installer audit

Use when a shared security post or README points at an installer command such as
`npx skills add <owner>/<repo>`. The artifact is Markdown, so runtime smoke
testing proves little; the question is what the installer writes into the agent
environment and what network calls it makes.

## Procedure

1. Identify and pin the installer. Query the package registry for name,
   version, license, repository and provenance attestation. Recommend an exact
   version, not a floating `latest` tag, when the operator will run it.
2. Read the CLI reference and supported-agent table. Record the project-scope
   and global-scope directories for the relevant agent, plus the lock-file name
   and location.
3. Grep the installer source for:
   - home-path variables it honors (`HOME`, `USERPROFILE`, vendor variables
     such as `HERMES_HOME`, `CODEX_HOME`, `CLAUDE_CONFIG_DIR`);
   - telemetry or audit endpoints and their disable flags (`DISABLE_TELEMETRY`,
     `DO_NOT_TRACK`);
   - fetch, clone and download paths with their file or size limits.
   Quote the default and the flag that changes it.
4. Determine the write set from a sandboxed install of ONE small skill. Prefer a
   local clone of the source repo as the install source so a network failure
   cannot be mistaken for installer behavior. Inspect the resulting tree,
   symlinks or copies, and the lock file, then report exact paths.
5. Check the source repo's instructions independently: frontmatter, companion
   docs referenced by the master skill, encoded blobs and URLs.
6. Deliver separate verdicts: artifact clean versus authority excessive, plus
   telemetry default, exact write paths, and whether a manual copy of the one
   or two wanted skill folders is the lighter option.

## Vendor home resolution: prove the target before writing

Before running any installer that writes agent config, print the vendor home it
will honor and confirm it equals the live profile. `HERMES_HOME` is set inside a
running Hermes session but absent in a plain Windows shell, so an installer that
falls back to `$HOME/.hermes` creates an unused tree on a host whose live home is
`AppData/Local/hermes`. Verified on RTK 1.3.0: `rtk init --agent hermes` writes
`plugins/rtk-rewrite/` plus a `plugins.enabled` entry in `config.yaml`, honors
`--dry-run`, and its `--uninstall` removed only its own plugin and config entry
when run against a staged `HERMES_HOME`.

Sequence: `echo "$HERMES_HOME"`, run `--dry-run`, check the printed plugin and
config paths against the real profile, install, restart the agent, then run
`--uninstall` against a staging copy to prove the write set. WHY: the installer
can succeed, print a friendly success line, and land in a directory the agent
never loads, which reads as a working install in the transcript.

## Sandbox isolation

- Override `HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA` AND every vendor
  home variable found in step 3 before running the test.
- After the test, stat the real profile skill directory and the real global
  lock file to confirm neither changed. If a test artifact landed there, remove
  exactly that directory and verify removal.
- Do not describe the test as clean until this read-back is done.

## Windows troubleshooting

- If a Node-based installer fails with `spawn EPERM` on `git`, test the runner
  directly with `node -e "const{spawnSync}=require('child_process');const r=spawnSync('git',['--version'],{encoding:'utf8'});console.log(r.status,r.error&&r.error.message)"`. A `null` status with `EPERM` means the resolved `git` is not
  spawnable by native Node. Prepend the native Git installation's `cmd`
  directory to `PATH`, for example `export PATH="/c/Program Files/Git/cmd:$PATH"`,
  and rerun a read-only `--list` to confirm discovery before recommending the
  install.
- When clone still fails, install from a local clone path; that exercises the
  same copy, link and lock logic without the network step.

## Pitfalls

- Do not treat the README's single install command as the whole surface. The
  CLI often supports project and global scope plus several agents, and the
  default scope may not be the operator's active profile.
- Do not call the installer safe merely because it skips dependency
  installation. With skill packs the persisted effect is instruction context,
  and the installer's own warning that skills run with full agent permissions
  is the relevant authority change.
