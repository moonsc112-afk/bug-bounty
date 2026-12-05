# Engagement-farm audit

One account, a short window, one question: is this post a result or a recycled
headline? Use when the forwarded post makes a personal claim over a screenshot,
or when the operator asks whether an account is farming its own hits.

## 1. Inventory the standalone posts

- Pull `https://www.xitter.cf/<handle>` and follow its `?cursor=` Load more
  link until you have 10 to 15 standalone posts or 8 to 10 days of them.
- Save every page with `curl -sL -o page_N.html '<url>'` and parse the file.
  The terminal truncates output near 50KB, and a truncated HTML page still
  reads like a complete one at a glance.
- Per `timeline-item` block, take the status id from `/status/<id>`, the UTC
  timestamp from the `title="..."` attribute, the body from
  `tweet-content media-body`, attachment counts from `attachment image|video`,
  and the counters from `tweet-stat`.
- Dedupe by status id: the pinned post is repeated at the top of every page.
- Sort newest first and drop anything under 70 characters. Those are replies to
  other accounts, not posts, and they distort the family table.

## 2. Pin exact counters per post

`curl -sL https://api.fxtwitter.com/status/<id>` returns `likes`, `retweets`,
`replies`, `views` and the full text. Use one source for the whole table and
say which one; the mirror counters drift by a few percent and are sometimes
partial.

## 3. Group by headline shell

Normalise to the first sentence, strip the numbers, and group by shape rather
than topic:

- `<two entities moved>` plus a rhetorical question ("They left X to join Y. Is
  Z planning something big?")
- `never seen <group> use <list>` plus a punchline stack
- `non tech guy lands <figure> job` plus a Reddit screenshot

A shell used twice inside a week is the pattern. Table columns: date, shell,
views, likes.

## 4. Price the re-run

- `later_run_views / first_run_views` as a percentage. A collapse to roughly
  1 percent means the format did not re-hit; growth or a flat line means the
  account has a working machine.
- Quote `likes / views` beside it so a small reach is not read as bad content.
- Verify the claim itself separately: transcribe the attachment and check the
  caption facts against it (3b in the parent skill). A re-run usually pairs the
  old headline with a screenshot from an unrelated story.

## 5. Reply layer

- Share of the account's sampled items under 70 characters. Above 90 percent is
  visibility farming in other people's threads, not conversation.
- Cluster timestamps by hour. Thirty or more one-line replies in one hour is a
  burst, and the burst is what the reach depends on.
- `posts / (today - join_date).days` from the profile counters. Several hundred
  a day means automation or a team; report the arithmetic, not the label.

## 6. Screenshot provenance

When the attachment is a screenshot of a Reddit thread:

- Search the exact title in quotes with a search tool; the permalink normally
  surfaces on the first page of results.
- reddit.com's own JSON and RSS routes often answer with a login or security
  page from a server egress. Use pullpush instead of debugging it:
  - `curl -sL -o c.json 'https://api.pullpush.io/reddit/search/comment/?link_id=<id>&size=100'`
  - `curl -sL -o s.json 'https://api.pullpush.io/reddit/search/submission/?ids=<id>'`
- Parse the saved file with `json.loads(text, strict=False)`: the raw body
  carries control characters that strict mode rejects.
- A recent thread can be missing from submission search while its comments
  still resolve by `link_id`. Date it from the comment timestamps and read the
  top-scored comments as the third opinion; they often contest the method the
  screenshot recommends.
- Compare the screenshot's relative age ("1mo ago") with the original's
  `created_utc` and with the repost date. A month-old screenshot reposted a
  year later is a recycled image, not a fresh story.

## 7. Verdict

Name the shells, the recycle interval, which run hit, and where the forwarded
post sits in its family. Put the caption claim and what its own image shows
side by side. Close with short numbered next-step options; for this operator
write casually in Indonesian without em-dashes.
