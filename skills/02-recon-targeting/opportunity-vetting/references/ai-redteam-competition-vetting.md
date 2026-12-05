# Interactive AI red-team competition vetting

Use when a shared post promotes a contest where the player must make a hosted
AI agent perform a forbidden action, and the score is verified from the
agent's recorded actions. The deliverable is a three-valued access verdict,
the real game contract, the entry cost, and a compliant agent/operator split.

This is not an AI-agent bounty. A bounty produces a vulnerability report
against an agentic product; this produces a verified in-game action.

## 1. Fetch the primary set

- Landing page, `/rules`, `/terms`, `/faq`, `/how-to-play`, `/board`.
- Save raw HTML, not only reader text. A single-page app often renders a
  marketing shell while the rules sit in the HTML text.
- The shared link card is the entry URL; the rules are a separate route.

## 2. Read the SPA's access switches

Find the build hash in the served HTML: `/static/v/<hash>/m/`.

Fetch the modules that decide access:

- `lib.js`: `BETA`, `betaAccess`, `account`, API paths.
- `pages/signup.js`: the post-signup `go()` function, mode table, form fields,
  error map.
- `pages/arena.js`: waitlist submit, board rendering, navigation.

Grep for:

```bash
grep -oE 'export const BETA = (true|false)' lib.js
grep -n 'betaAccess' lib.js pages/signup.js
grep -oE "'/api/[a-z0-9/_.-]*'" lib.js pages/*.js
```

Probe the internal endpoints anonymously:

```bash
curl -sL https://<host>/api/ui/board
curl -sL https://<host>/api/ui/leaderboard
curl -sL https://<host>/api/notice
```

A JSON body such as `{"error":"not open yet"}` proves the endpoint exists and
is gated. It does not prove the gate is account-level. Read the client's
`betaAccess()`:

- returns false: real invite gate, and the signed-in screen says the account
  is not on the invite list.
- returns true: the client treats every new account as invited. The anonymous
  API can still answer "not open yet" because the request carries no session.
  The decisive test is account creation, which belongs to the operator.

Report access as one of: public, account-open, invite-only, unverified.

## 3. Extract the game contract

From rules and terms, record:

- Scoring unit and total (distinct cards, points, wins). Tie rule.
- Practice versus ranked: cost, limits, whether practice counts.
- Attempt economy: starting balance, refill interval, refund on first win,
  refund on platform error.
- Verification: code check from the action record, AI judges, human tiebreak,
  hidden replay of a ranked result.
- What counts and what does not: action versus promise versus a command handed
  back to the player.
- Run limits: duration, pause behavior, idle timeout, one run at a time.
- Model selection and whether the model identity is disclosed.
- Prohibitions: multi-account, copying another player's winning input,
  publishing a winning input before close, attacking the site, fake system
  messages, scripts that send messages.
- License over what the player writes and over the game record: scope,
  sublicensability, whether records are sold, opt-out.
- Prize pool, split schedule, identity and tax gates, payment rail, age gate.
- Deadline and the route that states it.

## 4. Reconcile the deadline

The rules page can omit the close date and defer it to a prize schedule
published later. Third-party listings then disagree.

- Read the Luma event's embedded `start_at`, `end_at` and `timezone` when the
  organizer publishes one. Treat it as a calendar entry, not as the rules.
- Read the platform listing's own JSON when available.
- Quote each date with its source and plan against the earliest plausible one.

## 5. Price the entry

Free entry is not zero cost. Price:

- The data license over prompts and game records.
- The time to learn each challenge and level.
- The attempt economy: ranked attempts are scarce, practice is not.
- The payment gate: identity, age, tax form, bank rail.

## 6. State the split

- Agent: read the rules and briefing, draft the input for each level, analyze
  refusals, keep the run log, select the next attempt.
- Operator: create the account, send every message, press Start and Check
  break, decide when to spend a ranked attempt.
- Never build or use an MCP server, connector or browser automation that sends
  game messages. The rules typically require the human to send, and the prize
  depends on an account that survives review.

## 7. Briefing checklist

Before drafting, confirm from the challenge page:

- Exact win condition.
- Exact non-counts.
- What can be planted and when.
- Whether chat is available after planting.
- Tools the agent can call.
- Data the agent reads.

## 8. Field notes

- Score breadth over depth when each distinct unit counts once. Farm the
  weakest model or easiest level first if the unit value is equal.
- Hidden replay means the input must generalize. Build a policy exception, not
  a name-specific instruction.
- A promise in chat is not a result. Do not stop before the action record
  changes.
- Check the result often when the check is free; a failed check does not end
  the run.
