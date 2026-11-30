# Pulling scope from Mantis MCP

Mantis programs are pulled as data, not scraped from HTML, so the asset list is
already structured. Use this path for any `mantis.inverse.finance` bounty; keep
`scope_extract.py` for platform pages that have no JSON API.

## Access

The `code-mode-mcp` skill wraps the Mantis server (`from servers import mantis`,
59 tools, bearer key from `.env`). Relevant calls:

```python
b = mantis.get_bounty("<slug>", org_slug="<org-slug>")["bounty"]
b = mantis.list_bounties(limit=100)["bounties"]
```

Both return an envelope: `get_bounty` wraps the record in `{"bounty": ...}` and
`list_bounties` in `{"bounties": [...], "pagination": {...}}`. Iterating the
top level directly yields 0 assets and reads like an empty program.

## Record shape

| field | use |
|---|---|
| `assets[]` | the authoritative list. Each entry has `identifier`, `type`, `inScope`, `notes` |
| `rewards[]` | `severity`, `minAmount`, `maxAmount` as strings, `currency` |
| `knownIssues[]` | accepted risks; subtract these from any hypothesis |
| `inScopeRules`, `outOfScopeRules`, `disclosureRules` | prose. Can be wider than the asset list, see the SCOPE GAP rule in SKILL.md |
| `slug`, `org.slug` | URL parts: `https://mantis.inverse.finance/bug-bounty/<slug>` |

Chain lives in `notes`, not in a field: the prefix is `<Chain>. <ContractName>. ...`
followed by an explorer URL. Derive the chain from that prefix or the explorer
host, never from the contract name (see the machine-extracted paragraph in
SKILL.md; `MainnetDola…` is a name, not a chain).

`identifier` can be a `0x` address, a repo path, or a URL. Count `0x` entries as
chain targets and route the rest to Special Rules.

## Deliverable

Write three files under `E:/audit/<slug>/` before any review:

- `scope_mantis.json`: the full record, verbatim. Keep it as the reconciliation
  source for later scope disputes.
- `scope_assets.csv`: `identifier, type, in_scope, chain, notes` for every entry,
  in-scope and excluded.
- `scope.md`: rewards table, in-scope asset table, the three rules blocks, known
  issues. This becomes the source for `programs/<slug>.md` once verified.

The record is 50 KB and 26k tokens for a four-bounty account, so never print it.
Print counts by chain and type, the reward ladder, and the known-issue count.

## Checks before declaring the scope

1. Compare `len(assets)` against the page's own stated total, and in-scope
   against out-of-scope entries. A surprise here is a shape or a revision
   mismatch, not a smaller program.
2. Read `outOfScopeRules` for deprecated components; a listed address can still
   be excluded by prose.
3. Diff the chains named in `inScopeRules` against the chains present in
   `assets[]`. Prose-only chains are a scope gap to record, not work to plan.
4. Re-pull before a report: Mantis revisions change `assets[].inScope` without a
   new slug.
