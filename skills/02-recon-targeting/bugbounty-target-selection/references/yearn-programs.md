# Yearn programs: Immunefi and Sherlock

Use when routing a finding to Yearn, or when picking Yearn as the next target. Two live programs cover different code and pay different severities. Read the live page before relying on any line here.

## Immunefi: Yearn Finance
- URL: https://immunefi.com/bug-bounty/yearnfinance/scope/
- Maximum 200,000 USD. Rewards: Critical 20,000-200,000; High 5,000-20,000; Medium 1,000-5,000. PoC required. Paid in USDC, DAI or YFI on Ethereum. Final amount at Yearn's discretion.
- 47 assets, including Vault V3 3.0.4 and 3.1.0, Tokenized Strategy 3.0.4 and 3.1.0, Vault factories, Accountant, Auction Factory, Splitter Factory, yvUSD, yCRV Boosted Staker, and the stYFI suite.
- Base contracts `Vault.vy`, `TokenizedStrategy.sol` and `BaseStrategy.sol` are covered here and have prior audits. Duplicates are not new.
- Impacts: Critical direct theft, permanent freeze, insolvency, governance manipulation. High temporary freeze >= 7 days, theft/permanent freeze of unclaimed yield. Medium temporary freeze >= 2 days, MEV with external factors.
- Out of scope: best practice, unsupported contracts, incorrect third-party oracle data (oracle manipulation is still in scope), economic/governance attacks, lack of liquidity, sybil, centralization, leaked keys, privileged addresses without added capability, external stablecoin depeg without a code bug, secrets, test/config files, phishing.

## Sherlock: Yearn
- URL: https://audits.sherlock.xyz/bug-bounties/30
- Maximum 200,000 USDC. Critical only: definite significant loss of funds, or freezing of funds for more than 1 year. A High or Medium candidate cannot route here at all, so the Tokenized Strategy supply-floor finding belongs on Immunefi.
- Payout cannot exceed 10% of funds at risk at submission. If the protocol can pause or upgrade, the damage window is assumed to be 1 hour. A coded PoC with run instructions is required.
- Deposit: 250 USDC in native USDC on Polygon per report, refunded when Sherlock closes the report unless it is spam, AI-generated or clearly out of scope. Externally judged reports pay the triager from the deposit, with a credit for a valid finding. KYC is not needed to submit, but the protocol may require it before payout.
- Base contracts are covered on Immunefi; do not submit them here as new. Duplicates are not new.
- Scope: all contracts listed on https://yearn.fi/v3, plus yRoboTreasury (`https://github.com/yearn/yRoboTreasury/blob/master/deployment.json`). The actual in-scope contracts have not been audited by external firms.
- Trusted: all governance roles, external protocol pauses/upgrades/admins, some strategy slippage and low-liquidity reward sales.

### yRoboTreasury: live, but not a Sherlock target
Checked against the deployed system, not the repo alone:
- **The live conversion path is not in the scope address book.** Robo `0x05f035...` reports `factory()` = version 2 at `0x3a005a25...` and its live auction is `0xBa21b084...`; `deployment.json` lists only the v1 factory `0x8E6A...`, whose `auctions()` mapping is empty. A bug in the contract that actually moves funds risks an out-of-scope ruling, so read `factory()`, `ingress()` and `buckets()` on the deployed Robo before trusting the file.
- **Money flow.** The ingress is the legacy `TreasuryVault` with `onesplit` pointed at Robo, whose `swap()` is a stub returning 0, so `convert()` leaves the tokens in place and grants Robo the allowance. `Robo.pull` is operator-only (ychad multisig), the single bucket is a `BuybackBucket` for yvUSDC whose `above_floor()` is always false, and conversions leave through the auction. No permissionless value-moving entry exists outside the auction.
- **Funds at risk are the ingress, not the treasury.** The ingress holds roughly 373k USD across ~279 tokens; the Treasury `0xEf77...` holds about 1.52M USD in yvUSDC, USDT and WETH at the last check, but only management can withdraw it (`to_management`), and Robo has no authority there. A Robo or bucket bug therefore ceilings at 10% of the ingress, tens of thousands, against a 250 USDC deposit.
- **The 30 Sherlock scope addresses are strategies, not vaults.** Summing `totalAssets()` over the published address book gives roughly 37k USD total, with the largest strategy around 15.5k. A 10% cap therefore pays about 1.5k to 3.7k per strategy, so the 30-address list is not a funded target even though the program headline is 200k. The yvUSD strategy route below is separate; confirm its address appears in the live scope before auditing.
- **Auction economics fail the Critical bar.** The live auction is 1.0.3: startingPrice 100000 for the whole lot, 50 bp per 60 s decay, no minimum price. A lot nobody takes sells near expiry for about 0.07% of the starting price, but that loss depends on the keeper being absent, which is exactly the external-condition limitation the definition excludes.
- **Auction source and scope.** The live auction `0xBa21...` is an EIP-1167 proxy to implementation `0x1233b5f8...`; its factory `0xbC58...` is `AuctionFactory` 1.0.3 and the auction exposes 28 enabled sell tokens. None of those addresses appears in the 30-address Sherlock scope book, and Auction/AuctionFactory already had cleared negatives in prior review. A Foundry fork test can exercise `kick` and `take` through `vm.startPrank(treasury)`, but that proves behavior, not a payable finding.
- **Consequence.** The only route to the 200k cap at Sherlock is a Critical in a yvUSD strategy listed on yearn.fi/v3 with no dedicated external audit (Pawn Broker Looper, the two PT Maxi strategies, Grove, KatanaStrategy, CCTPStrategy). That is where the funds are, not in yRoboTreasury.

## Which program to choose
- Prefer Immunefi when the candidate is High or Medium. Sherlock pays only Critical and caps at 10% of funds at risk, so a market with less than about 2M USD at risk cannot reach the 200k maximum there.
- Use Sherlock for a definite Critical in a funded strategy on yearn.fi/v3 that the external audits did not cover. yRoboTreasury is live but its reachable funds are too small and its live conversion path sits outside the listed address book. Compute 10% of funds at risk before investing; a small treasury is a small payout.
- A duplicate or a known audit issue is out of scope on both. A bug whose root cause is in a third-party oracle, a Curve pool, or a chain bridge is not a Yearn finding unless the paid Yearn adapter adds the defect.

## Fresh surface to review first
- Vault V3 3.1.0 adds a reversible `paused` flag and replaces deposit/withdraw limit modules with `deposit_hook`/`withdraw_hook` plus `post_deposit`/`post_withdraw` callbacks. The ERC4626 entrypoints are `@nonreentrant("lock")`, so a hook cannot reenter them; hooks are role-gated, so a malicious hook is an admin risk. Review ordering, paused bypasses and share accounting around the callbacks.
- `_assess_share_of_unrealised_losses` adds a `users_share_of_loss < assets_needed` guard before the round-up. Audit the loss allocation around that change rather than the whole withdraw loop again.
- Accountant: management fee is charged on loss, and a nonzero `maxFee` caps total fees at `gain * maxFee / MAX_BPS`, which zeroes the management fee when gain is zero. Check whether a real vault config makes that undercharge or overcharge material; do not report it from the formula alone.
- Auction 1.0.3: `take` sends the sold token before pulling `want`, but is `nonReentrant`; governance can `sweep` any token, and governance is trusted. A CoW order path uses `isValidSignature`; check partial fills and `sellAmount` against the live balance.
- Tokenized Strategy 3.1.0: the supply-floor dead-share mint rounds up. Test whether a small effective supply plus a large reported profit can freeze holders' yield or principal for a 1 wei trigger. The generic checklist is in `evm-bounty-source-audit` at `references/share-token-lst-audit.md` section 2b.
- The yvUSD vault is 3.0.4 with an Accountant and about 14M USD at the time of review; the 3.1.0 vault at `0xdD3F...7824` was empty. Confirm TVL and `apiVersion()` before choosing a live fork target.

## Local sources
- `E:/audit/yearn-vaults-v3.1.0` (tag v3.1.0), `E:/audit/yearn-vaults-v3.0.4` (tag v3.0.4), `E:/audit/yearn-vaults-v3` (master 3.1.1).
- `E:/audit/tokenized-strategy` (3.1.0).
- `E:/audit/vault-periphery` (Accountant, Splitter).
- `E:/audit/tokenized-strategy-periphery` (Auction, AuctionFactory).
- `E:/audit/targets/yearn/harness` (Foundry fork harness: live Robo/bucket wiring plus auction kick/take; 6 tests).
- Download a tag or branch tarball with `https://codeload.github.com/<org>/<repo>/tar.gz/refs/tags/<tag>` when `git clone` resets on a flaky connection.
