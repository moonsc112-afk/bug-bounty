# <Title: the boundary that fails, not the bug class>

## Summary

<What accepts what, where it leads, and the one sentence a triager can repeat.>

## Affected

- Component and file(s), release range or commit.
- Platform or build type, only if it changes reachability.

## Severity

CVSS 3.1: `AV:N/AC:L/PR:N/UI:R/S:U/C:L/I:N/A:N` = X.X (Low/Medium/High)

<One sentence naming the precondition behind each metric that is not obvious.>

## Preconditions

- What the attacker must control (a catalog entry, a project archive, a game page).
- What the user must do (open the item, click the button).

## Steps to reproduce

1. <Setup: build, account state, local server.>
2. <Exact call or request.>
3. <Observed effect, including what proves it (log line, target list).>

```js
// Exact payload, not a paraphrase.
```

## Root cause

`path/to/file.ts:NN-NN`

```ts
// Smallest excerpt that shows the missing check.
```

## Impact

<What the attacker gains. Name the limit: no token, sandboxed window, path prefix.>

## Suggested fix

<The invariant to enforce, not a patch. One or two sentences.>

## Evidence status

<Static analysis only | Reproduced on build X with server log and target list.>
<What was not tested, plainly.>

## Related hardening

<Same-class Low issues that should ride in this report instead of becoming their own.>
