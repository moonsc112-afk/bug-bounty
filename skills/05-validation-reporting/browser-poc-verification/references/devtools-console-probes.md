# Authenticated same-origin probes from a GUI DevTools Console

Use this when the accepted session lives only in the operator's real Chrome tab, cookies are httpOnly, and the matrix or fuzz batch must be replayed from that exact session. Same-origin `fetch()` inside the page carries the session without exporting cookies. Good for IDOR, verb tampering and mass-assignment probes on endpoints discovered in the JS bundle.

## Submit an expression reliably

1. Call `computer_use list_windows` and confirm the target Chrome window title before *every* submission. A foreground click can land on a different tab if the operator switches mid-batch, and the batch then produces no output at all.
2. Clear the Console first (`key ctrl+l` with `delivery_mode='foreground'`). This collapses history and returns the prompt to a low, stable index.
3. Capture again with `mode='ax'` and locate the element whose role is `Edit` and label is `Console prompt`. Do not assume its numeric index: after a long expression the echoed command splits into many `Text` nodes and the tree caps around 170 elements, so the prompt drifts out of range. An uncleared console can put a `Console settings` button at the index the prompt had last time.
4. `set_value` on that exact element, then `click` it with `delivery_mode='foreground'`, then `key return` with `delivery_mode='foreground'`. `set_value` alone neither focuses nor submits. Background clicks and keys can be silently dropped.
5. Treat every input verdict of `unverifiable` as unconfirmed. Wait briefly, then read state with `list_windows` or another capture before sending the next input.

## Read results without parsing console text

Do not reconstruct results from console message AX labels. Console output is tokenised into separate `Text` nodes, and the tree is capped before the result of a long command appears.

Instead assign the result to `document.title` with a short, unique prefix and read it from `list_windows`:

```javascript
r=await fetch('/api/cloud/projects/<id>',{method:'GET'});document.title='FZ1:'+r.status
```

For a batch, use top-level await, collect compact `label:status:body-slice` strings, join them into one title, and keep slices short (about 40 chars). Restore the original title when finished.

```javascript
u='/api/object/<id>';a=[];for(m of ['PATCH','PUT','OPTIONS','HEAD']){r=await fetch(u,{method:m});a.push(m+':'+r.status)}document.title='FZB|'+a.join('|')
```

## Interpret mutating probes

- Send harmless marker fields whose value equals the current value when testing mass assignment, so a confirmed write does not change real data. Example: `{title:'Untitled', markerA:'x', isAdmin:true}` against an object whose title is already `Untitled`.
- A 200 plus `{"status":"ok"}` is only the write response. Read the object back with GET and compare marker strings with `.includes('markerA')` before claiming mass assignment or prototype pollution. Absence in the read-back means no observable persistence, even when the server accepted the body.
- If you do make a visible change to prove the write primitive, restore the original value and verify the restore status in the same batch.
- `X-HTTP-Method-Override: PATCH` on POST returning 405 means the override is not honoured. Record it as a negative verb-tampering result, not as a finding.
- Never place cookies, bearer tokens or passwords in the expression. The page's own same-origin fetch supplies them.
