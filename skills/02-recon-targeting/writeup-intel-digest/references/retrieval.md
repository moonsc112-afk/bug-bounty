# writeup-intel-digest reference

Material moved out of SKILL.md. Load on demand.

### 1. Get the post itself

- Status id from the URL, strip `?s=` / `?a=` share junk.
- First call `curl -sL https://api.fxtwitter.com/<handle>/status/<id>`; the id-only
  route `/status/<id>` also works. It returns full text plus `facets` with every
  t.co expanded to its real URL. Verify the returned `tweet.id` matches the
  requested id (mirror cache can serve the wrong post).
- When `facets` is empty or null but `tweet.text` already holds the full http(s)
  URLs, use the text URLs directly. Some numbered link posts carry every
  expanded link in the text while `facets` stays empty. WHY: reading only facets
  reports "no links" for an ordinary link list and drops the whole payload.
- **The link card in the attached context can disagree with the tweet, and the
  mirror wins.** Take the URL from `tweet.text`, `facets` or `card.url` on the
  fxtwitter JSON, never from the card's alt text in the share context. A card
  image can be titled for a different part of a series than the tweet and its
  slug (URL ending `...-part-26-...` while the page H1 says `Part 27`), and a
  share sheet can hand over a truncated path that 404s. Report a numbering
  mismatch as one article with an inconsistent title, not as two articles, and
  say which surface carries which number. WHY: the card is OGP metadata rendered
  by the poster's site while the slug is what actually loads, so a mismatch read
  literally starts a hunt for a second article that does not exist.
- Cross-check with `curl -sL https://r.jina.ai/https://x.com/<handle>/status/<id>`.
  Jina adds the Conversation section, which is where a self-reply "link in
  comments" lives. x.com itself is a 403 login wall; do not debug a browser on it.
  A render that comes back as only the sign-in wall is not an empty post:
  `tweet.text` from the mirror already carries the body and its http(s) links
  survive null facets, so take a self-reply by its status id instead of
  re-rendering the same URL.
- **Trailing page chrome is not the operator's question.** A shared X page
  captured through a reader or a share sheet appends sidebar furniture:
  `What's happening`, `Relevant people`, `Log in or sign up for X`, `Show more`,
  `Scan to get the app`. Text like that at the tail of the attached context is
  page chrome, not a request. Treat the drop as the no-question case and deliver
  the digest plus numbered options. WHY: a sidebar heading is short enough to
  read as a terse question, and answering it literally wastes the turn and
  buries the payload.
- When the post quotes an earlier status, inspect `tweet.quote.article` in the
  fxtwitter JSON: a quoted "full breakdown" post can carry the entire
  long-form article inline. Join `block["text"]` over
  `tweet.quote.article.content.blocks` in order; the text is not in
  `block["data"]["text"]`, which is empty.
- A hype/promo parent post can have `facets: null` and no technical body while
  its entire payload sits in `tweet.quote.article`. Never conclude "no links"
  or "no substance" from null facets on the parent; inspect the quote first,
  then fall back to Jina. Separately attribute the parent's promotional claim
  from what the quoted article actually says.
- A quoted payload can be a regular STATUS quote rather than an article. Read
  `tweet.quote.text`, `quote.raw_text.facets` and `quote.media.all[].url`
  (append `?name=orig`); a short parent with `facets: null` can carry its whole
  announcement, including a poster image, in the quote object. Download that
  image and read it with vision_analyze instead of reporting "no details".
  WHY: the parent text alone omits the dates, pool and scope printed on the
  quoted poster.
- The Conversation section is not guaranteed to contain that self-reply. If it
  renders empty while the post says "link in replies", take the reply status id
  from the attached context or web-search the author's reply, then fxtwitter that
  id. Its `facets` carries the expanded article URL and `card.url` repeats it.
  Do not report "no writeup link" based on an empty Conversation section.
- A teaser can name no payload at all: one line promising a drop plus a link
  card for the author's existing product. When the post and Conversation name
  no project, resolve the GitHub login from the author's bio links or a web
  search of the author's name plus his known site before calling the API; an X
  handle is often not the GitHub login. Then enumerate the author's repos sorted
  by creation time
  (`https://api.github.com/users/<login>/repos?sort=created&direction=desc`)
  and look for a repo created just after the post. Cross-check with a mirror
  feed such as `r.jina.ai/https://nitter.gq/<handle>` or a web search of the
  caption phrase for the author's follow-up status. WHY: the actual drop can
  land hours later as a separate post, so stopping at the teaser's null facets
  reports "no project named" when the repo and its release notes are the payload.
- Full retrieval ladder and fake-success detection: `blocked-page-recovery`.
- **A post can carry its whole payload as video or image, with no article body.**
  When `tweet.media.all` or a `facets` entry of type `media` exists, Jina has
  nothing to fetch. Treat the media as the article: download the highest
  resolution `media.all[].url` (or the image), sample frames, and read them.
  A one-line tweet attached to a 15-second vertical video can hold a complete
  numbered list, so never conclude "no substance" from a short text body.
  Recipe: `references/video-and-image-payloads.md`; reusable reader:
  `scripts/windows_ocr.ps1`. Invoke it with `-Path "<native C:/... image>"`;
  the parameter is `-Path`, not `-ImagePath`.
  Read the graphic's footer and credit line as provenance too: when an
  infographic is signed by a different handle or site, the posting account is a
  reposter, so attribute the technique to the credited author and label the
  poster a distribution source. WHY: engagement-farm accounts repost other
  people's technical graphics under hype captions, and treating the repost as
  original work inflates the source's credibility.
  The same rule applies to text posts: when a post credits a different author
  and links his article plus a Telegram or course channel, attribute the
  technique to the named author and label the channel distribution, not
  evidence. Compare the article's `Published Time` header from Jina (or its
  byline date) with the X post date and state the gap; a writeup recirculated
  months later is still a usable pattern but not a fresh finding. WHY: a hype
  caption on an old article implies a new discovery, and a linked channel reads
  like a primary source when it is only the reposter's funnel.
  When the credit names a real expert rather than just another handle, verify
  authorship before presenting that person as the source: read the person's own
  X feed via Jina and a live nitter render, their Bluesky public `getAuthorFeed`,
  and their GitHub repos and gists; web-search a distinctive literal phrase from
  the graphic; check the image EXIF. If none carries the material, report that
  the attribution appears only inside the graphic, as a claim rather than a
  sourced quote. WHY: a reposter can put a real specialist's name on an
  anonymous prompt to borrow credibility, and a real person plus a technically
  plausible payload still does not prove they wrote it.
- **A JS-only slide player is a container, not the payload.** When a shared
  Beautiful.ai, Gamma, or Canva deck renders no text in a clean browser, resolve
  the underlying talk: web-search the exact deck title plus the speaker, fetch
  the conference CFP page for the abstract and date, and read the YouTube
  transcript mirror (`2outube.com/watch?v=<id>`) or the video description. Cite
  the talk and CFP, and say the slides themselves did not render. WHY: the deck
  player can fail while the talk transcript carries the full architecture and
  results, and claiming to have read slides that never loaded fabricates
  provenance.

### 2. Fetch every article, do not summarize from titles

**A member-only Medium story has no public full text, and that is a provenance fact, not a fetching bug.** The teaser plus the `Member-only story` label is all a reader gets. Run the ladder once, cheaply, then stop: Jina, `web_extract`, `?format=json`, the Wayback `id_` snapshot (decompress gzip; still only the preview), then the mirrors, which are mostly dead now: freedium.cfd resolves to `router.parklogic.com` (parked domain), scribe.rip returns 0 bytes, readmedium answers `Failed to render this page`, archive.ph serves a CAPTCHA. Confirm the wall by grepping the fetched HTML for the body's section words; if every copy stops at the same paragraph, the article is paywalled. Then stop fetching and pivot: verify the post's technical claim against the vendors' own docs (Anthropic, OpenAI, the project's security page), and treat any circulating summary of the article (LinkedIn reposts, quote posts) as a secondary source that quotes a version you cannot check. Say plainly in the deliverable that the body was unreadable and which claims came from docs instead. WHY: a 45-minute member story looks like the source of truth, and paraphrasing it from the teaser plus someone else's summary manufactures provenance the operator cannot audit. When the same summary quotes a benchmark, verify the numbers against the paper and check for a newer version: a v2 that doubles the sample (49 skills/565 tasks to 98 skills/3,920 evals) makes the circulating figures stale even when the direction of the finding holds.

```bash
SCRATCH="C:/Users/<user>/AppData/Local/hermes/cache/scratch/writeups"
mkdir -p "$SCRATCH"
curl -sL --max-time 90 "https://r.jina.ai/<ARTICLE_URL>" -H "User-Agent: Mozilla/5.0" -o "$SCRATCH/<n>.md"
```

Jina Reader returns clean markdown from Medium, including member-only previews.
Batch the loop with a one-second gap and print each file's byte count so a
truncated or empty fetch is visible immediately.

If Jina answers with a domain-level `AbuseAlleviationError`, a 403, or a
`Just a moment...` challenge on the first article, call `web_extract` on the
ORIGINAL article URL. Server-rendered posts (Medium in
particular) come back as complete live text through that route.
Confirm the body contains the article sections before using it, and cite it as `live`.
When Jina's block is domain-wide and `web_extract` also returns 403 or
`network_error`, fetch `<article url>?format=json` with plain curl and a browser
User-Agent. Medium returns the full article either as JSON behind a
`])}while(1);` prefix (parse from the first `{"success"`) or as a
server-rendered HTML page whose `<article>` element holds the full text. This route recovered all ten
Medium articles in one roundup when both earlier routes failed; check the extracted
body length and the article's own status label, since the HTML form has `<title>Medium</title>`.

When `web_extract` also fails on Medium (HTTP 403 or network_error), fetch
`curl -sL -A "<browser UA>" "<ARTICLE_URL>?format=json" -o <n>.json`; this
returns the whole article even while both readers are blocked. Two response
shapes occur: JSON with a `])}while(1);` prefix that often has NO `</x>`
suffix, so locate the first `{"success"` and call
`json.loads(s[i:], strict=False)` instead of splitting on `</x>` (body text is
at `payload.value.content.bodyModel.paragraphs[].text`), or plain
server-rendered HTML holding the full article. In the HTML form, slice
`<article>...</article>` and feed that segment to `html.parser.HTMLParser`;
stripping tags from the whole page floods the result with CSS declarations and
hides the body. If the full slug URL 403s, retry the post-id route
`https://medium.com/p/<hex id from the slug>?format=json`. Try the JSON parse
first and fall back to the article parser; record the mode per article so a
silent stub stays visible. WHY: a domain-level Jina block plus a 403 from the
extract tool still leaves a working public endpoint, and a wrong prefix split
or a whole-page tag strip turns a readable article into CSS garbage that looks
like a failed fetch. Jina answers
`AbuseAlleviationError` for github.com and the HTML page truncates. Fetch
`https://api.github.com/repos/<owner>/<repo>/releases/tags/<tag>` instead.
When the same domain-level `AbuseAlleviationError` comes from arxiv.org, fetch
`https://export.arxiv.org/abs/<id>` with `web_extract`; it returns the title,
abstract, submission history and full-text links. WHY: the export host serves
the same record when the reader mirror refuses it, so stopping at the mirror
silently drops a paper the roundup depends on.
Write API responses to a file with curl `-o` before parsing: terminal output is
truncated around 20 KB and release notes contain control characters that break
`json.loads`, while `json.load(open(path), strict=False)` reads them whole. Apply
the same file-first pattern to large `/contents` responses. WHY: parsing a
truncated shell buffer silently drops the release body and the file list, which
are the evidence the verdict rests on.

**Windows path trap:** in this host's bash, `$TMPDIR` is `/tmp`, but native curl
resolves `/tmp` to `C:\tmp`. Always pass an explicit native `C:/...` path to
`-o`, and use that same absolute path when reading the files back in the Python
kernel. A bare `$TMPDIR` silently writes somewhere the next command cannot read.

### 2a. Arsip publikasi, bukan cuma satu post

Kalau akun yang dibahas punya publikasi Medium, `medium.com/<pub>` bisa redirect ke domain kustom, misalnya `https://medium.com/bugbountywizard` menjadi `https://bugbountywizard.app`. Jangan berhenti di render halaman publikasi: halaman itu hanya menampilkan sebagian artikel. Ambil juga RSS feed `https://medium.com/feed/<pub>`, lalu gabungkan daftar slug dari keduanya dan deduplikasi sebelum menghitung jumlah artikel. Feed yang berhenti bulan-bulan lebih awal dari post X terbaru adalah feed basi, bukan arsip lengkap. Jadi source-of-truth untuk daftar adalah union halaman publikasi plus feed, bukan salah satunya.

Saat mengambil banyak artikel dalam satu batch, Jina bisa mulai mengembalikan `Just a moment...` pada item ke-5 atau ke-6 walaupun item pertama berhasil. Cek baris `Title:` tiap file, bukan hanya ukuran byte. Untuk yang kena challenge, ambil lagi lewat `web_extract` pada URL asli dan catat provenansinya sebagai live render, bukan snapshot. Simpan jumlah artikel yang berhasil diambil dan yang gagal supaya tidak ada item yang hilang diam-diam.
