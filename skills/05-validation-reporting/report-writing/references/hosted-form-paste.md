# Hosted submit forms: getting the report and its PoC in intact

The report body is typed into the platform's form, and the form validates it. The PoC must be a fenced code block inside that body.

## Platform rules

- **Sherlock**: a warning sits above the form stating the PoC must be added as a code block inside the report and not as a gist or a file. The form shows a badge reading "No code block yet" until it detects a fenced block, so a fence-less paste is visible before submit. `Title` and `Report` are the only fields; `Review submission` stays disabled while either is empty.
- **Cantina**: the Finding Description is long-form markdown and takes the runnable command plus exact output inline; the six-heading template and field caps live in `cantina-submission-form.md`.
- When the form forbids attachments, the local `.md` is a clipboard source only. Do not upload it, and do not link a gist as a workaround.

Reproducing a long report in chat is a preview, never a delivery channel. Treat any chat copy as untrusted for the form.

## Why a chat copy fails

- The markdown renderer consumes the fence lines, so the pasted text has no ` ``` ` and the form reports no code block.
- Long lines get elided mid-identifier with an ellipsis, which silently breaks the PoC source.
- Secret-shaped assignments are masked: `apiKey: 'osero_test-key',` arrives as `apiKey: ***`, which is both wrong and non-compiling.

Copy from the file every time.

## Put the exact bytes on the clipboard

```powershell
Get-Content -Raw "C:\path\report.md" | Set-Clipboard
```

Or generate a copy page and let the operator click once:

```bash
python <skill>/scripts/make_copy_widget.py C:/path/report.md
```

It writes an HTML page whose textarea holds the file verbatim, with a Copy button and a Select all fallback, prints the character count and a fence report, and is embedded in the Hermes chat with `::preview{file="..."}`. Use the fallback path when the preview sandbox blocks `navigator.clipboard`.

## Regenerate after every edit

The copy page and the submission copy are derived artifacts. Editing a number or appending an appendix leaves both stale, and the operator pastes the pre-edit body without noticing.

- Keep one canonical paste file named for the purpose (`<report>-submission.md`), written LF-normalized from the working draft after the last edit.
- Re-run the widget builder after that write, then parse the `<textarea>` payload back out and compare it to the current file. A mismatch means a stale page.
- Put what changed in the widget hint (`v2: census numbers updated, appendix added`) so two open tabs are distinguishable.

## Verify before the handoff

Count fences programmatically instead of eyeballing:

```python
import pathlib
s = pathlib.Path(p).read_text(encoding="utf-8")
lines = s.splitlines()
f = [(i + 1, l) for i, l in enumerate(lines) if l.lstrip().startswith("```")]
print(len(lines), len(s), f, all(l == l.lstrip() for _, l in f), len(f) % 2 == 0)
```

A report with one PoC block and one output block has exactly four fence lines, all at column 0, openers paired with closers. A fence indented by one space is not a fence to the form's parser.

## Verify after the paste

- The "No code block yet" badge is gone and the block renders with its language tag.
- The line most likely to be masked (an `apiKey` or similar assignment) is intact, not `***`.
- The longest line, usually the signed raw transaction or a hash, is complete rather than cut at an ellipsis.
- `Title` holds the report title; keep the full formula title and offer one compact alternate for the narrow field. Severity lives in the form's selector, so the body header carries it as text.
