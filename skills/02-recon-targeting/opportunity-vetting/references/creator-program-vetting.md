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
