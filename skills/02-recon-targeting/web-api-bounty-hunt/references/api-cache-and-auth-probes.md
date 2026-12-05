# Cache-key and auth differentials for hosted APIs

Use for a read-only hosted API program where the candidate is a cache-key gap
or a path-normalization auth bypass. One host per run. Use staging only when
the program marks intrusive tests there.

## Auth differential

- Baseline: an in-scope protected path with no key. Expect 401/403/404.
- Variants: a fixed list of path normalizations, never a fuzzer. Start with
  double slash, trailing slash, inner double slash, percent-encoded character,
  encoded trailing slash, semicolon, dot-dot suffix, case change, query string,
  and null byte.
- A variant is a candidate only when the baseline is a denial and the variant
  returns 200/206 with a different body hash. Stop at the first candidate.
- Run `scripts/scope_gated_diff.py` with `--scope-confirm IN_SCOPE`,
  `--allow-host <host>`, and `--header-env X-Bug-Bounty:SHERLOCK_HEADER`.
- The script tests unauthenticated bypass only. A valid-key path variant is a
  separate run.

## Cache-key differential

- Get the asset list, pick one pair, and read the source decimals.
- Quote A (amount A, wallet W1, slippage S1), quote B (amount B, W1, S1), then
  quote A again. The third response must carry A in `quote.inputAmount.raw` and
  `refreshContext.amount`.
- Quote A with W2. The response must carry W2 in
  `refreshContext.walletAddress` and in the execution sender.
- Quote A with S2. The response must carry S2 in `quote.slippage.bps`.
- A response that carries the earlier value is a cache-key gap. Stop at the
  first cross-contaminated response.
- Keep the run to one asset request plus five quote requests, with at least
  seven seconds between requests.

## Rate limit and SSRF

- Record `RateLimit-*`, `Retry-After`, and `X-RateLimit-*` from a normal 200.
  Do not burst to find a 429; the request cap is a program rule, not a target.
- SSRF is `na` when the quote, asset, and status schemas have no URL field. Do
  not probe third-party providers.

## Windows note

Native curl does not resolve MSYS `/tmp` paths. Write headers to a temp file,
convert the path with `cygpath -w`, and pass `--config`. Keep the key out of the
process arguments.
