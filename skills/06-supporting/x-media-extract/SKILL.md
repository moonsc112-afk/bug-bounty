---
name: x-media-extract
description: "Use when an X post's payload is in media, not text."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [X, Twitter, Media, OCR, Video, Evidence]
    related_skills: [blocked-page-recovery, writeup-intel-digest]
---

# X media extraction

## When to Use

Use this when a shared X post has little or no text but carries images or a
video that holds the actual payload. Examples: a promo video whose terms appear
only on screen, an image-only prize table, a numbered list narrated in a clip.
A short tweet body is a signal to inspect the media, not proof that the post
is empty.

## Procedure

1. Fetch the mirror JSON:
   `curl -sL https://api.fxtwitter.com/status/<id>` (strip `?s=` and `?a=`
   share junk from the URL first). Cross-check with
   `curl -sL https://r.jina.ai/https://x.com/<handle>/status/<id>` for the
   Conversation section. x.com itself is a 403 wall, do not debug a browser.
2. Verify the mirror returned the requested `tweet.id`. A 200 response can
   still be a different post.
3. Inventory `tweet.media.all[]` for photos, `tweet.media.videos[]` for
   `video.twimg.com` mp4 URLs, and `tweet.card.image` for link-card images.
   Null `facets` is normal on media posts.
4. Download to an explicit native path on a large drive. On this host never
   pass a bare `/tmp` path to native curl.
5. Images: request `?name=orig` for full size. Call `vision_analyze` first.
   For a full-page chart or infographic (roughly 3000px or more on a side),
   also OCR the original in the same pass: one `windows_ocr.ps1` run returns
   the labels and prices, and you need that text for the axis anyway.
   Three consecutive HTTP 503 `upstream_timeout` answers on different crops
   are a service fault, not a bad image.
6. Video: sample frames with ffmpeg. For a 15s clip listing 10 numbered items,
   `fps=2/3,scale=360:-1` yields one item per frame. For a 60s promo, start at
   `fps=1/3`. Make a contact sheet for vision when it works.
7. OCR fallback (Windows): upscale frames to at least 1080px wide with ffmpeg
   `scale=1080:-1` or PIL/LANCZOS plus a contrast boost, then run
   `scripts/windows_ocr.ps1 -Path <frame.png>`. Pass a native backslash path
   (`C:\Users\...\frame.png`), not a forward-slash `C:/...` path. It prints one
   line per detected text line. Prefer line output over a single blob;
   two-column numbered lists come back scrambled as plain text. For a vertical
   axis title, crop the left strip and rotate it with
   `.rotate(-90, expand=True)` before OCR, otherwise the axis meaning is a
   guess. Render the original at full size for dense charts: downscaling a 4K
   infographic to 1600px still times out `vision_analyze` and loses label text. On a static
   chart, OCR the original at full resolution instead of upscaling a frame:
   the native image already carries every label, and its printed values are
   what you reconcile against the vendors' live pages. Pick the OCR input by
   image class: a chart or a photo is OCR'd at native resolution (upscaling
   adds blur, not glyphs), while a small synthetic card, screenshot or stamped
   graphic under about 900px wide is OCR'd at 3x LANCZOS, because its body text
   is ~10px and the native pass confuses `l/I/1` and mangles accents.
8. Reconcile: dedupe lines across frames, rebuild numbered lists, mark guessed
   words `[OCR]`. Compare against `tweet.text`. If the on-screen text repeats
   the body verbatim, report "no extra payload" instead of inventing hidden
   terms. Check every printed date against the current date and call expired
   deadlines expired.
9. Provenance: cite media text as OCR from a live mirror render, keep `[OCR]`
   markers, and attribute numbers and deadlines to the poster as claims.

## Scripts

- `scripts/extract_x_media.py --out DIR <url-or-id>` fetches the mirror, saves
  `post.json` and `post.txt`, downloads photos and the first video, and samples
  frames with ffmpeg. Flags: `--fps`, `--scale`, `--max-frames`, `--ocr`,
  `--no-video`. Use `--scale 1080 --ocr` for direct OCR on Windows.
- `scripts/windows_ocr.ps1 -Path <image>` is the offline OCR fallback using
  Windows.Media.Ocr. It needs no tesseract or Python package.

## Pitfalls

- An empty `text` plus a populated `media` object is a media-only post, not a
  failed fetch.
- `facets` pointing at `pic.x.com/...` is the attached photo, not a campaign
  link. The real link can live in the author's self-reply, which Jina exposes
  in Conversation.
- fxtwitter `media.videos` and vxtwitter `media_extended` are the two mirror
  shapes. Do not assume `media_extended` on fxtwitter.
- A quote card can be the entire payload. Transcribe the quotation verbatim, label it as advice or method intel, and state plainly that no technical payload exists; do not mine it for hidden exploit steps. Why: a branded quote card from a researcher reads like a technical clue, but its text is often career or process advice.
- A thread whose images are only labelled flow diagrams restates the text as boxes. After transcribing them, report "no extra payload" instead of mining the box labels for hidden commands. Why: the diagram adds framing, not a procedure, and invented steps from labels overstate the source.
- An attachment that OCRs to site chrome (navigation labels, a sidebar tool
  menu, breadcrumbs) plus the linked page's own section headings is a
  screenshot of that page, not a second payload: transcribe it, report "no
  extra payload", and use it at most as corroboration that the page rendered.
  WHY: a screenshot of the destination reproduces its nav and sidebar, so
  treating those labels as extra intelligence invents content the post does
  not carry.
- `vision_analyze` can time out on a contact sheet and on single frames. Do
  not keep resizing and retrying past three tries; switch to local OCR. A dense
  4K chart (20+ labels, log axes) timed out at full size and again at 1600px,
  while `windows_ocr.ps1` read the original in one pass. It also times out on
  a small text-heavy card, where the fix is an OCR pass on a 3x upscale rather
  than another resize of the original.
- Design furniture OCRs as garbage. On a styled card, crop the top ~150px and
  the bottom ~120px, upscale 4x with PIL/LANCZOS and OCR those strips
  separately; the title, series label and footer rule sit outside the body text
  block and come back as noise in a full-image pass.
- A card advertising a "prompt" is usually a restatement of the article it
  promotes. Transcribe it section by section, keep `{PLACEHOLDER}` names
  verbatim, fetch the named primary article, and separate the post's own lines
  from the source's. WHY: these cards recycle the article's bullet points, so
  the practical blocker (sandbox, tooling, operational cost) lives in the
  article, not in the card; presenting the card alone overstates its payload.
- `windows_ocr.ps1` sometimes fails with `Exception calling "Wait"` and a null
  stream on a file that exists. Re-save the crop under a new explicit filename
  and rerun; do not debug the engine, the failure is in the file-resolution
  step and a fresh file resolves it.
- A chart's vertical axis title is rotated, and line OCR drops it. Crop the
  left strip (about 400px), rotate -90 with PIL `expand=True`, save a PNG, and
  OCR that file; the title carries the axis unit every point is read against.
- OCR returns chart labels in reading order, not in their plotted positions.
  Do not assign an item to an axis band from line order: sort by the printed
  values and mark any position you did not measure in pixels as approximate.
  WHY: a 26-point scatter comes back as a flat list, and guessing the bands
  invents structure the chart may not have.
- A price chart's rows are arithmetic, not offers. Recompute them from live
  vendor rates before quoting one as a monthly price; the method is in
  `ai-model-tooling-vetting`.
- Give `windows_ocr.ps1 -Path` a backslash path, never `C:/...`. Why:
  `StorageFile.GetFileFromPathAsync` rejects the forward-slash form and every
  later `Await` in the script fails on a null stream, which reads like a broken
  OCR engine instead of a path bug.

## Verification

Assert the number of recovered items equals the number the post claims (for
example 10 names from a "10 attacks" video). If the count is short, say which
items were unreadable instead of filling them in from general knowledge. For a
chart, state both axis units and the basis of the plotted values; if an axis
title is unreadable, say so instead of guessing it.
