# Colab / Kaggle access and notebook scaffold

Use when Simular Box free/paid cannot hold a build and the operator asks about Colab or Kaggle.

## Access rule

Do not infer "no programmatic access" from an empty tool search or connector list. Both platforms have official automation paths; pick the API path first and use the browser only when it is not yet authorized.

**Colab API / MCP (preferred for agent-driven execution).** The official API is `colaboratory.googleapis.com`; the MCP endpoint is `https://colaboratory.googleapis.com/mcp` with tools `create_runtime`, `list_runtime_specs`, `create_session`, `execute_code`, `list_sessions`, `delete_session`, `get_runtime`, `list_runtimes`, `delete_runtime`, `get_subscription`. Register it with:

    hermes mcp add colab --url https://colaboratory.googleapis.com/mcp --auth oauth

Run that add in a PTY: in a piped non-interactive shell the "Continue without authentication?" answer writes `auth: none`, and `hermes mcp login colab` then refuses to start OAuth. The server does not support dynamic client registration, so login fails until the operator creates an OAuth client in their own Google Cloud project (enable Colaboratory API, configure the consent screen with their account as test user, add the `https://www.googleapis.com/auth/colaboratory` scope, create a Desktop-app OAuth client) and puts `client_id` / `client_secret` under `mcp_servers.colab.oauth` in config.yaml. Then `hermes mcp login colab` once; after consent, `execute_code` works with no browser. A Gemini API key from AI Studio is NOT a credential for this API. Never request or echo the client secret in chat.

**Kaggle API token (closest to a plain API key).** The operator creates an API token in account settings and places `kaggle.json` in their home `~/.kaggle/`; the `kaggle` CLI can then push and run notebooks (`kaggle kernels push`). Do not ask them to paste the token in chat; read it from disk only.

**Fallback browser path.** Check `browser_vault action=list` first, then open the site and read the visible state. A `Sign in` / `Login` page means stop and give the operator numbered steps; never guess credentials or ask for them in chat. Account creation, login, phone verification and GPU/Internet toggles are the operator's steps. Only drive the notebook after their session is active.

## Hand-off steps

Kaggle (preferred for unattended builds):
0. If the operator has a Kaggle API token, have them place `kaggle.json` in `~/.kaggle/`; push and run the notebook with the CLI instead of the browser steps below.
1. Open the site and sign in with the operator's Google account.
2. Complete phone verification in the account settings if Internet/GPU is gated.
3. Create a Python 3 notebook, then import the prepared `.ipynb`.
4. Turn Internet On in notebook settings, otherwise every `git clone` fails.
5. Use Save & Run All and leave it running.

If the attached notebook shows only the platform starter cell listing `/kaggle/input`, the prepared `.ipynb` was uploaded as a **dataset**, not opened as a notebook: re-running that starter cell can never execute it. Have the operator open it as a notebook, or paste a runner cell that `nbformat.read`s the dataset path and calls `get_ipython().run_cell` on each code cell in order, printing a marker per cell so silent non-execution is visible.

Colab (short checks only):
1. Sign in with the operator's Google account.
2. Upload the `.ipynb` via File > Upload notebook.
3. Select a higher-RAM runtime if available.
4. Run cells in order; keep the tab open for the whole build.

## Notebook scaffold

Build the notebook as small, independently re-runnable cells so a failed build can be retried without re-cloning:

1. Resource probe: CPU count, memory, free disk.
2. Clone step: a dict of `{name: (url, pinned_sha)}`; shallow-fetch the exact SHA and `checkout --detach FETCH_HEAD` into a platform-appropriate working directory (`/content` on Colab, `/kaggle/working` on Kaggle). Print each resolved SHA.
3. Patch step: download each required patch with `curl -fsSL` and apply in the mandated order with `git apply --3way`, printing each return code.
4. Test step: install the toolchain if absent, then invoke the crate's own test command (e.g. `cargo test -p <crate>`) or the repo's Foundry suite with an explicit fuzz-run count. For a Foundry repo with a gitignored `lib/`, insert its pinned `forge install --no-git` recipe from the justfile before the test, or the first test dies on a missing import and the log looks like a source bug. Capture stdout/stderr and print the tail rather than dumping raw megabytes.
5. Optional heavy step: the full devnet build, clearly marked as Kaggle/high-RAM only.

Use Python `subprocess` with an explicit `env` for toolchain PATH; do not rely on IPython `$VAR` interpolation inside `!` shell lines, since it expands Python names rather than shell variables and silently produces wrong paths.

## Verification before handing off

Validate `sha256sum -c` on the package, confirm the notebook parses as JSON, and state honestly which steps were actually executed versus only prepared. Do not present an unrun notebook as a successful build.
