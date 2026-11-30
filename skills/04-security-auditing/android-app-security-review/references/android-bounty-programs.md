# Android APK bounty programs

Policy pages change; re-read the live page before submitting. This is a selection shortlist for a solo hunter starting mobile work, not a fixed reward table.

## Comparison

| Program | Platform | Android scope | Max | Competition | Fit |
|---|---|---|---|---|---|
| Meesho | HackerOne | Meesho, Valmo | $2,500 | 256 reports/90 days | First workflow, static-only |
| Grab | HackerOne | 6 Android apps | $15,000 | 339 reports/90 days | First real payout, regional SEA |
| PayPal | HackerOne | PayPal, Venmo, Xoom | $30,000 | 763 reports/90 days | Higher average, mature program |
| Google Mobile VRP | Google Bug Hunters | First-party Google apps | $300,000 | Very high | Stretch goal |

## Meesho

- In-scope mobile packages: `com.meesho.supply` (the consumer shopping app, despite the "supply" name) and `com.valmo.valmo` (Valmo Partner). Do not substitute a similarly named third-party app.
- Mobile scope accepts static-analysis findings only. A dynamic finding is ineligible for the mobile bounty.
- The program provides test credentials for consumer and mobile apps, which removes the account-creation gate.
- Payout is low, roughly $100-$2,500, with critical around $1,700-$2,500.
- Use it to build the report workflow, not as the main income target.

## Grab

- Six Android apps in scope, including the driver app. Check `policy_scopes` for the current package list.
- Maximum critical bounty is $15,000; the program has paid over $1M lifetime.
- Runtime hacking with Frida/Appmon is out of scope. Crashes from malformed intents are out of scope unless they demonstrate data leakage.
- Lack of certificate pinning, unencrypted external storage, and lack of obfuscation are out of scope.
- Good first real target: it is regional, the app is familiar, and the exported-component/data-leak path is in scope.

## PayPal

- Android scope includes PayPal, Venmo, Xoom, merchant, and several regional packages.
- Reward table: Low $50-$1,000, Medium $1,000-$10,000, High $10,000-$20,000, Critical $20,000-$30,000.
- Recent averages put critical around $15,350 and high around $8,377.
- Rooted, jailbroken, or otherwise modified devices are out of scope. MITM and physical access are in scope.
- High competition: around 763 reports per 90 days. Use it after the workflow is proven.

## Google Mobile VRP

- First-party Google apps: Google, Fitbit, Nest, Waymo, Waze.
- Tier 1 maximums: RCE remote $300,000, RCE via link $150,000, sensitive data $75,000, other $24,000.
- Attacks that require a rooted device, hardcoded API keys, StrandHogg/tapjacking variants, and bugs that do not work on the latest OS are out of scope.
- This is a stretch goal, not a first target. It needs mobile exploit depth and a clean non-root reproduction.

## Not first targets

- Spotify: around 1,099 reports per 90 days, median payout around $700, max around $8,000. Too crowded for the payout.
- Telegram: email submission, protocol-level scope, wide range but less transparent payout mechanics.
- Meta: mobile RCE up to $300,000, but very high difficulty and competition.
- Samsung: up to $1,000,000, but requires Samsung devices and hardware scope.

## Order

1. Meesho: one complete report, static-only, learn the workflow.
2. Grab: one exported-component or deep-link finding with real impact.
3. PayPal: data leakage or auth flow on a non-root device.
4. Google Mobile VRP: only after two or three valid mobile findings and native-library skill.

## Gates to read before installing the APK

- Root or Frida allowed?
- Static-only or dynamic accepted?
- Test accounts provided, or must you create your own?
- KYC at submission or payout?
- Does the finding have to work on the latest OS?
- Duplicate policy and disclosure history.
