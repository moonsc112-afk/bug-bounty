---
name: chart-claim-verification
description: "Use when checking a chart's numbers against live sources."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Verification, Charts, Pricing, Infographics, Evidence]
    related_skills: [x-media-extract, grounded-citations, opportunity-vetting]
---

# Chart claim verification

## When to Use

A shared post carries an infographic, market map, price table, or ranking with
numbers you are implicitly asked to trust. The task is to test the numbers and
say what survives, not to summarize the picture back.

## Procedure

1. Extract the media with `x-media-extract` and transcribe every axis label,
   unit, footnote, legend, and date before interpreting anything.
2. Reconstruct the chart's hidden basis. A headline like "$5/mo" is usually a
   modeled cost, not a list price. Write down the formula the author must have
   used, including the per-unit assumption they never printed.
3. Anchor on one entry you can verify from a primary source, solve for the
   unknown assumption, then test the same formula against three or more other
   entries. Several exact matches validate the basis; use the fitted formula to
   find entries that are stale, promotional, or built on a different unit.
4. Check units twice: per month vs per year, token cost vs subscription price,
   promo vs list, minimum top-up vs price of entry.
5. Check the date against today. Charts built on beta or Black Friday pricing go
   stale in weeks; re-fetch every pricing page you intend to quote.
6. Report the fit explicitly: how many entries were checked, how many
   reproduced exactly, which are stale or unverifiable, and what the chart does
   not measure (quality, latency, retention, refusal rate).

## Pitfalls

- A chart with a named author is still self-published. The footer credit is
  attribution, not peer review.
- The headline number is often the cheapest possible configuration. Always
  state the assumption that produces it (for example 10,000 requests at 2,000
  input and 500 output tokens each).
- Several exact matches is strong evidence the basis is right; one match and
  five misses means you solved for the wrong unknown, not that the source lied.
- OCR turns unfamiliar startup names into plausible words. Search every name
  you do not recognize before repeating it in a report.
- Log axes compress the expensive end. A gap from $5 to $12 reads as small on
  the page and is large at production volume.
- "Unlimited" plans hide capacity limits in fair-use terms. Quote the price and
  the constraint together or not at all.

## Verification

State the fit as "N of M entries reproduce the chart exactly." If fewer than two
independent entries reproduce, the correct verdict is that the basis is
unverified, not that the chart is wrong.
