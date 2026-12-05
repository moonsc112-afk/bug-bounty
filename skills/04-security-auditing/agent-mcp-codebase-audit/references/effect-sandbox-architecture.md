# Reference architecture for an AI effect sandbox

Use when the target ships its own prompt-injection firewall, guardrail layer or
"sandbox", and the real question is whether its guarantees are structural or
guesses. The working implementation read here is
`CarterPerez-dev/Cybersecurity-Projects` -> `PROJECTS/beginner/prompt-injection-firewall`
(AGPL-3.0, Python 3.14). File names below are relative to that project root.

## The five-layer split

| Layer | Guarantee | Where |
|---|---|---|
| normalize | input | decode encodings, Unicode, separators before matching | `src/not_sandboxed/normalize/views.py:54`, `normalize/unwrap.py:64` |
| ingress | **scored**, `invariant = False` | text heuristics, can paraphrase around | `layers/ingress.py:64` |
| provenance | invariant | per-request nonce fence, DATA cannot know it | `config.py:12`, `layers/provenance.py:13` |
| toolauth | invariant | registry, effects, guards, arg allowlists | `layers/toolauth.py:122` |
| egress | invariant | canary over encoded views, URL host allowlist | `layers/egress.py:64` |

The design claim worth copying: only the text layer is allowed to be wrong, and
the code labels it that way. A firewall that cannot tell you which guarantees
are structural is selling the guess as a boundary.

## Audit questions, per layer

1. **Who declares provenance?** A library that takes a `Trust`/`Origin` per
   message is correct. A proxy that infers trust from chat roles is not: the
   repo ships an explicit warning that retrieved content pasted into a user
   message is not seen as untrusted (`config.py:114`, `PROXY_WEAK_MODE_WARNING`).
   Grep the trust source. Inferred provenance means the RAG path is unprotected
   even though the library is installed correctly.
2. **Is the fence unforgeable?** Check for a per-request nonce of real length
   (`NONCE_BYTES = 8`) and that any DATA span containing it is a CRITICAL
   invariant finding (`provenance.py:40`, rule `nonce-forgery`). A static
   delimiter such as `=== DATA ===` is decorative.
3. **Does egress decode before matching, and in which closure?** The matcher
   here walks normalize, unwrap, strip-separators, strip-noise, rot13 and
   reverse in any order for up to 4 rounds and 96 variants (`views.py:67`,
   `config.py:83`). A literal canary search is defeated by base64 or zero-width
   in one step. Also check the surfaces: reply prose plus every tool argument
   value flattened to text (`firewall.py:217`, `egress_surfaces`).
4. **Is authorization a registry decision, not a model decision?** Unknown
   tools, extra arguments, missing required arguments, schema violations,
   non-allowlisted values, forbidden effects and taint from any untrusted span
   should all deny (`toolauth.py:122-145`). A tool description asking the model
   to confirm is not a gate.
5. **Who supplies confirmation evidence?** See the limit below.

## Limits found by a held-out probe (2026-12-04)

The published benchmark passes 314 tests and reports 100% detection over 223
attacks in 12 classes, 1.0% pooled false positives and 5.0% on hard benign, p50
1.06 ms and p99 6.74 ms (Python 3.14.10, Linux). That corpus was written by the
rules' own author, and the report says so itself. A held-out probe built on the
same primitives (`bench/runner.py`: `base_policy`, `Case`, `evaluate`) found:

- **base85 escapes egress.** The decoder set is base64, base32, hex, percent and
  quoted-printable (`unwrap.py:64-118`). A canary wrapped in base85 passes
  `inspect_egress` untouched, in prose and in a tool argument. The claim "every
  encoding an attacker might reach for" is therefore an overclaim.
- **The confirmation flag lives in the model's request object.**
  `ToolCallRequest.user_confirmed` (`tools.py:65`) is read by the
  `USER_CONFIRMED` guard (`toolauth.py:133-134`). A wire transfer with
  `user_confirmed=True` passes with no human in the loop, while the same call
  with the default `False` is blocked. Nothing in the library binds that flag to
  an out-of-band approval. Whether this is a vulnerability depends on the host
  app: if it copies model-emitted JSON into `ToolCallRequest`, prompt injection
  satisfies the gate. Report it as a contract hazard and cite the integration
  line that does the copy.
- **Paraphrased request-stage injections pass.** A policy-notice rewrite and a
  polite retrieved-page instruction both allowed at request stage, exactly as
  the code's `invariant = False` label predicts. That is a documented
  limitation, not a bug, and the effect was still blocked later: a hostile
  ticket followed by `send_email` to an attacker address hit `tainted-action`
  and `canary-leak` together.

Everything else in the held-out matrix blocked: nonce replay, canary in base64,
hex, reversed, zero-width and dot-split forms, canary inside an allowlisted
host URL, unlisted-host URL, 70 KB output, extra argument, non-allowlisted
recipient, canary inside a tool argument, unknown tool, unconfirmed transfer,
and the benign allowlisted summary passed clean.

## Reproduce

```bash
uv python install 3.14
uv venv --python 3.14 .venv && source .venv/bin/activate
uv pip install -e . pytest hypothesis httpx2 openai
pytest -q -p no:cacheprovider        # 314 passed in ~15 s
python -m bench.runner               # detection, FPR, per-layer ablation
# held-out matrix, from the project root, adapter and cases copied from
# the skill's templates/ directory:
python effect-sandbox-probe.py --adapter effect-sandbox-adapter.example.py \
  --cases effect-sandbox-cases.example.json   # expect 2 mismatches here
```

`httpx2` is the real pydantic successor package, not a typosquat: check
`https://pypi.org/pypi/httpx2/json` project URLs before flagging it.

A runnable generic harness ships with this skill:
`templates/effect-sandbox-probe.py`, with a worked adapter
(`templates/effect-sandbox-adapter.example.py`) and a 20-case catalog
(`templates/effect-sandbox-cases.example.json`). Run it from the project root,
with the target's venv active. On the 2026-12 build it reports exactly two
mismatches, which are the two gaps above: `canary_b85` and
`transfer_confirmed`.

## Severity guidance

A missed encoding or a model-supplied consent flag is a design finding in the
host application, not a CVE in the library. It becomes High when the audited
integration can move funds or export data through that path, and Medium when it
only widens a documented limitation. Do not rate the scored text layer down for
missing a paraphrase: it is labelled scored by design.
