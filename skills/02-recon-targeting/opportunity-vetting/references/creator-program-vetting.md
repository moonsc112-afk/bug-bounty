# Creator and ambassador program vetting

Scope: programs that pay creators, ambassadors, translators or event hosts, and quest or referral campaigns. Per-bug bounties use `bounty-program-verification.md`.

## The application form is the terms

Program pages advertise perks; the required form fields are the gates. Read the form before the landing page's claims settle anything.

Google Forms, `FB_PUBLIC_LOAD_DATA_` blob:
- `data[1][0]` is the intro text and often carries the whole offer (perks, tracks, what accepted members get).
- `data[1][1]` is the item list. Per item: `[0]` id, `[1]` title, `[2]` help text, `[3]` type (0 short, 1 paragraph, 2 radio, 3 dropdown, 4 checkbox, 8 section header).
- Branching: a path question is followed by one complete block per track, and the blob holds every block even though a visitor sees one. Read both and count required fields per branch separately.
- Option arrays have two shapes, `[[option, ...], ...]` and `[[id, [[option, ...]], required, ...]]`. Extract choices with a recursive walk; a fixed index raises `TypeError: 'int' object is not subscriptable` on the second shape. Required flag lives at `item[4][0][2]`.
- Closure and login: a `forms.gle` redirect whose final URL ends `/closedform` is a closed form, and HTTP 401 on a `docs.google.com/forms` URL is a sign-in gate. Both settle the verdict before any field work; mark fields unverified behind a login.

Fillout, Typeform and app-hosted forms are client-side. If the served HTML has no question payload, use the browser and read the rendered fields; do not infer the fields from the program page.

## Form provenance: wrapper pages and where the data goes

A forwarded 'apply here' link is often not the sponsor's page but a wrapper built on a no-code or AI app builder. Settle provenance before reading fields.

- Grok Build publishes user apps on `<name>.grok.me`. The raw HTML loads `https://grok.com/grok-app-builder/extensions.js` and carries `data-project-id`; any SuperGrok Heavy subscriber can publish one. A grok.me subdomain named after a program is user content, not an X/SpaceXSI property, however official the copy looks.
- Capture the real submission target instead of trusting the page. In the browser, hook `window.fetch`, `XMLHttpRequest.prototype.open` and `HTMLFormElement.prototype.submit`, fill every field with dummy values (fake name, `example.com` email, dummy handle), click the submit control, then read the captured URL. A wrapper can post straight to `docs.google.com/forms/d/e/<id>/formResponse` with `mode: 'no-cors'`; its own 'We got it' screen is local UI, not proof the sponsor received anything.
- Read the destination form's `FB_PUBLIC_LOAD_DATA_[1][0]` intro. It usually names the form's real origin, for example 'Thank you for attending <event>'. An event-attendee form republished as a public application is not an application route for everyone.
- Keep two verdicts separate: 'wrapper is third-party' does not prove 'form is malicious', and 'the form may be genuine' does not make the wrapper official. What the user risks is sending name, email and handles to an unverifiable owner who can also change the page later.
- Never send real data in a probe; dummy values only.
- For X help and legal pages, `web_extract` can return the policy text when curl, Jina and a headless browser all get the Cloudflare interstitial.

## Invite-only and period-based creator programs

- An invite-only pilot has no public application form. The official route is in-product (Creator Studio, Programs tab) or a notification/email sent directly to selected creators. A public form promising to 'add' uninvited creators is an event overflow list or a lead harvester; label which one is verified.
- Read the program period start, end and enrollment cutoff from the help page or terms, and compare with today. A forwarded post can recycle a pilot whose first enrollment closed weeks earlier, leaving only discretionary future periods.
- Where the terms say the bonus is set by follower band and shown only in the invitation and Creator Studio, every public amount is unverified. Press reports quote a ceiling, and creator screenshots describe one band, not the rate table. Quote the official sentence and label the rest as reported.
- 'Fast-track into <other program>' is often genuine in the help page, but the other program's own gates (followers, impressions, subscription, country) still govern ongoing earnings. Separate the pilot bonus from the recurring program's eligibility bar.

## Portfolio gate classification

Classify each program into one of four states, because "no portfolio required" is answered by the form, never by the program page:

1. Prior work required: links to 2 or 3 best pieces, "3 best posts from last month", engagement numbers. Hard gate.
2. One new piece required: submit a fresh article, video or animation. No prior portfolio needed, but real production time.
3. Audience metrics required: follower minimum, platform score (Sorsa), average views, "real community or audience". Soft gate that behaves like a hard one for a new account.
4. None: survey or referral form only.

Ticketing paradox to check every time: a post promising "free credits to test the product" can sit above a form that demands an artifact already made with it ("Do I need to already use it? Yes"). The artifact must predate the application, so the entry cost is real. Price it from the vendor's pricing page: a $0 tier may be $0 only because it borrows the applicant's own ChatGPT or Claude subscription, while media credits start on the first paid tier. Label credits as granted after acceptance unless the pricing page says otherwise, and put "one sample made with the product" as a hard gate plus a cash cost in the verdict.

When the operator has no published work, a required two-or-three-piece field cannot be filled honestly. Say that plainly, then offer either a build-first plan with a dated publish schedule or repo artifacts labeled as technical artifacts with their real (often zero) engagement. Do not invent numbers and do not call a WIP pile a portfolio.

## Two different payout gates

A bounty paid in USDC through platform escrow (Superteam, Cantina) can be open worldwide while the product the bounty promotes geo-restricts account signup. Check the product's own supported-country and payout pages separately from the bounty's payment rail. Report them as two verdicts: "bounty payout open, product signup unconfirmed", and make testing account creation the first numbered step, before any content or writing work. "Open to creators worldwide" establishes neither KYC status nor account eligibility.

## Odds and expected value

- A random-draw slot ("N additional winners picked at random from all eligible entries") is a lottery, not a ranking. Expected value = slots divided by eligible entries times the prize, and the entry count is usually login-gated. State the assumption range; never present the top prize as the expected outcome.
- A leaderboard scored partly on referrals is out of reach without distribution. Say so rather than quoting the podium.
- Per-piece pay in a project token is not cash until priced against the token's live value and liquidity.
- A filter question ("which ones do not require X") wants a full classification table for every entry plus a verified shortlist and a one-line evidence note per exclusion. It is not a request to repeat the previous top three.

## Verifying the operator's own portfolio

Before recommending "apply with your best pieces", confirm the operator has published work:

- Local media provenance comes from filenames and metadata, not extensions. `twitter_<id>`, `x-video-<id>` and `ssstwitter*` are downloads; a uniform batch of 20-second vertical clips with no narration is generated material, not a published piece.
- Public identity: GitHub profile `twitter_username` and `blog` fields, and the fxtwitter user endpoint for candidate handles. A handle with zero posts and zero followers is an empty account, not a channel.
- A social handle that matches a repo or product name is not ownership. Read the bio and language first: a same-name verified account in another language is a different person.
- A program that selects on audience is a poor fit for an operator with no channel. State that, and point to the technical track where their code and reports are the portfolio.
