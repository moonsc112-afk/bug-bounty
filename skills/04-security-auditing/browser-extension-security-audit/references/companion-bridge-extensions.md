# Companion and integration extensions

Use when a first-party browser extension exists to bridge a SaaS page (CCaaS,
CRM, meeting bot, help desk) to a desktop app over a local bridge. This is not a
wallet extension: the valuable state is the user's call, agent identity, and
client-app list, not a signing summary.

## Surface map

1. Manifest: `host_permissions` (`<all_urls>` or broad HTTPS), `web_accessible_resources` (injection scripts exposed to every origin), content scripts with `all_frames`, and the service-worker entry.
2. URL-to-handler matching: the extension maps a tab or iframe URL to a vendor handler. Read the matcher before testing; a URL regex is not a host allowlist.
3. Injected page script: it runs in the page's MAIN world, so the page can forge every `window.postMessage` it sends.
4. Content-script listener: check `event.source`, `event.origin`, and the message schema. A static GUID shared in a web-accessible injection script is a routing tag, not authentication.
5. Local bridge: the content script forwards to the desktop app over a localhost socket or native messaging. The impact is whatever the bridge accepts: call state, agent identity, client-app list, or commands.

## Tests that separate a real chain from a string match

- Regex anchoring: patterns such as `five9.com/clients/agent`, `.my.connect.aws/ccp-v2`, or `apps.*pure.cloud` are often tested with `new RegExp(pattern.replace(/\./g, "\\.").replace(/\*/g, ".*")).test(url)` without `^` or `$`. A page at `https://attacker.example/?five9.com/clients/agent` then matches. Prove injection with a page you control on a non-vendor origin, and capture the `chrome.scripting.executeScript` call or an injected marker.
- Query and path confusion: try the vendor string in the query, the fragment, a path segment, and a subdomain label. A match in the query is the cheapest proof that the matcher is unanchored.
- postMessage spoof: from the page, send the exact object the content script expects (`GUID`, event type, payload). If the listener forwards it without `event.source === window` and an origin allowlist, the page can spoof agent or call state. Record the desktop-side effect, not only the message.
- Bridge effect: use a mock local bridge or the real app in a copied profile; capture the state the desktop app accepts. A log line alone is not a finding.
- Scope: a first-party extension absent from the structured scope often falls under a secondary "verified resource" clause. Ask the program with the store ID, version, publisher, and impact class before submitting; keep the PoC out of the scope question.

## Pitfalls

- Do not call `<all_urls>` host permission a finding by itself; broad host access is the normal pattern for an integration extension. The finding is what the injected script can do on a page the attacker controls.
- Do not treat a static GUID as a secret; it ships in `web_accessible_resources` and is readable by any page.
- Do not report a URL-regex match without showing the injection or the bridge effect. A matching regex is a hypothesis.
- Do not extend the finding to the desktop app's main-scope bridge unless the desktop side acts on the forged message; otherwise it is an extension hardening note.
- The PoC origin is not the asset. Mapping a matched SaaS host to localhost and serving a page proves the extension's handling given script execution on that origin; it does not prove the production SaaS domain has XSS or an open redirect. State that precondition explicitly and never present the SaaS domain as the in-scope asset. The scope candidate is the first-party extension.
- Cite the Chrome Web Store ID and publisher in the report and the scope question. The unpacked extension's `chrome-extension://<id>` is a test ID and differs from the store ID; a program cannot verify the test ID against its listing.
- Keep the third-party origin out of the initial scope email. Describe it as a domain already matched by the content script, and share the exact origin only after the program confirms the extension is in scope.
