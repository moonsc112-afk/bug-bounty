# Provider consent and browser automation notes

Use these when the OAuth surface is gated by a provider consent screen or a
third-party challenge iframe instead of by a broken protocol parameter.

## Discord consent screen without scrolling

When the consent button stays disabled until the user scrolls, and the account is
one you own:

1. Read `client_id`, `response_type`, `scope`, `state` and `redirect_uri` from the
   current `discord.com/oauth2/authorize?...` URL.
2. `POST /api/v9/oauth2/authorize?...` with `Authorization: <account token>` and
   JSON body `{"permissions":"0","authorize":true,"integration_type":0,"location":location.href}`.
3. The response contains a `location` with `code` and `state`; navigate to it.

This is a shortcut for accounts you control. Never apply it to a victim account.

## Cross-origin challenge iframes (hCaptcha and similar)

- `Target.getTargets` exposes iframe targets with a `parentId`. Match the iframe
  to the page target you control by `parentId` and by the `id=` value in its URL;
  widget ids are reused across tabs, so origin alone is ambiguous.
- `Target.attachToTarget(targetId, flatten=True)` yields a session id. Dispatch
  clicks with `Input.dispatchMouseEvent` using that `session_id` and coordinates
  local to the iframe.
- Capture from the page session with `Page.captureScreenshot(format="png",
  clip={x,y,width,height,scale:1.5}, session_id=<page session>)`. Convert image
  coordinates back to viewport coordinates, then subtract the iframe origin.
- Downscale challenge screenshots to roughly 400px before sending them to vision
  analysis; small crops gave readable legends and tile coordinates. Re-read the
  iframe bounding box immediately before clicking, since the widget can move
  offscreen between displays.
- Prefer CDP `DOMStorage.getDOMStorageItems` / `DOMStorage.setDOMStorageItem` on
  `securityOrigin=https://discord.com` over page-context localStorage for reading
  or restoring web tokens; it does not depend on page-context storage access.

## Multiple tabs and synthetic clicks

- Page-context evaluation runs in the browser's ACTIVE tab, not the tab you last
  opened. With several tabs live, list `Target.getTargets`, pick the page by URL,
  and pass its session id to every `Runtime.evaluate` and
  `Input.dispatchMouseEvent`; otherwise hooks land in the wrong page and the
  captured request list stays empty while the page looks correct.
- A React/Vue button can open its modal on a real pointer sequence but ignore
  `element.click()`. Read the button's `getBoundingClientRect()` centre and
  dispatch `mousePressed` then `mouseReleased` through CDP at those coordinates.
- A cookie-consent overlay intercepts header clicks even when it looks clear of
  the button. Check `document.elementFromPoint(x, y)` before clicking; when it
  returns the consent container, dismiss the banner first, then re-read the
  button's rectangle because the layout shifts.
