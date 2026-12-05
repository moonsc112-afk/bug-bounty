# solana-bounty-onchain-poc reference

Material moved out of SKILL.md. Load on demand.

## Deployed bytecode vs public source (check before claiming any path)

A repo copy can lag or lead the deployed program. Four cheap checks, all load-bearing on a claim:

1. **Instruction inventory from the .so, cross-checked against the SDK IDL.** Extract CamelCase runs and keep the `*Instruction` names; that is the deployed dispatch set without disassembly. The `.so` stores the log literals CHUNKED (`Instruction: InitFarm` then `sForReserve` in the next run), so a plain string pass under-reports badly — diff the official SDK IDL's `instructions[]` against the repo's `pub fn` list instead: identical sets mean no hidden handler exists to audit, and a source-only name (Kamino: `execute_obligation_order` in 67 source fns vs 66 IDL entries) is the real delta. A path whose instruction is absent from the deployed set does not exist on chain, whatever the source says (Kamino KLend: `SetObligationOrder` present, `ExecuteObligationOrder` absent — and the source-side `premium/(1-delta)` monetisation died with it).
2. **Call it with the repo's discriminator.** Anchor answers `Custom(101)` (`InstructionFallbackNotFound`)
   when the discriminator matches nothing — proof by execution, not by strings.
3. **Grep the .so for a phrase a code path logs.** A distinctive `xmsg!` fragment from the source is either
   in the deployed build or not: absence means that path does not exist on chain, presence means the
   surrounding message pool is a usable specification of the deployed build's validation ORDER and its
   bounds. "Invalid <field>, must be greater than 0" with no upper clamp tells you the field accepts any
   larger value — which decides whether a live config is an operator mistake or a permitted reading.
4. **Panic-path handler inventory.** Embedded source paths (`programs/<x>/src/handlers/handler_*.rs`) list
   the handler families the deployed build carries, which settles ambiguous dispatch-name lists.
5. **Let it list its own preconditions.** A refresh-gated program answers a rejection with the exact sequence
   it demands: KLend logs `Required ix <N> <Kind>` plus the `(pubkey, index)` pairs that instruction must
   carry — in one measured case `RefreshFarmsForObligationForReserve` (naming a `reserve_farm_state` the
   public `Reserve` does not declare), then `RefreshObligation`, then `RefreshReserve`. Build the named
   sequence instead of redesigning account lists, and read the reply as a specification of which layers the
   deployed build has that the public source lacks.

- **A missing discriminator constant is not a source mismatch.** Anchor 0.30.x can compile the 8-byte sighash compare without storing `sha256("global:<name>")[:8]` as a contiguous constant, so a raw search for those bytes in the `.so` finds nothing even when the build is from the same source. Build HEAD with `cargo-build-sbf` and confirm the local `.so` also lacks the constant before calling it drift; compare instead the instruction-name strings, embedded source paths, entrypoint size and the handler's log literal, and confirm live dispatch by base58-decoding a mined instruction and matching the recovered 8-byte prefix.
- **Audit scope commit is not the live commit.** Read the audit PDF's scope table for the exact commit, then `git diff <audit>..HEAD -- programs/`. `Anchor.toml` may list only devnet/localnet program ids, so read the mainnet program account instead. Fetch its ProgramData (4-byte type, 8-byte deploy slot, 1-byte authority tag, 32-byte authority, then ELF); tag 0 means no upgrade authority, so the deployed build is final. A live program newer than the audit commit is unaudited surface: review the diff, and claim hash equality only from a build with the repo's exact toolchain, not any source build.

Every rejection is a fact about the deployed build — the error codes form a reconnaissance loop, not noise:

| error | meaning | what to do |
|---|---|---|
| `Custom(101)` `InstructionFallbackNotFound` | discriminator matches nothing | the path is absent from the deployed dispatch |
| `Custom(102)` `InstructionDidNotDeserialize` | the NAME is dispatched, the argument payload is wrong | read the handler's `pub fn process(ctx, …)` signature and append exactly those args after the discriminator — KLend's `refresh_obligation_farms_for_reserve` takes `mode: u8` (`0` = collateral); a recognised name plus 102 is a client-side ABI gap, never a dead path |
| `Custom(6051)` `IncorrectInstructionInPosition` | the refresh-sequence contract was violated; the program reprints `Required ix <N> <Kind>` plus the `(pubkey, index)` pairs each must carry | the printed order is the REVERSE of the transaction order (the checker maps `Required[0]` to `current−1`) and any farms refresh must be appended a second time AFTER the gated instruction, since it lands in both the pre and the post contract; place the instructions that way, keep the asserted account positions, then check the GATED instruction's own variant: when a contract-conforming sequence at the demanded positions and accounts still rejects 6051, read the official SDK IDL for a `…V2` variant of that instruction and grep the ELF for its CamelCase name to confirm dispatch — KLend's redeem-withdraw V2 adds `farmsAccounts` (`[obligationFarmUserState, reserveFarmState]`, both writable) plus `farmsProgram` at the account-list tail, and taking that shape is what turned 6051 into an accepted withdrawal. A residual mismatch is a client-side ABI gap; keep reading the IDL, not the repo's handler |
| `Custom(6009)` `ReserveStale` | `refresh_obligation` wants a reserve whose `last_update.slot` equals the CURRENT slot, while the required order puts `RefreshReserve` after it | the program-test bank clock is fixed, so refresh the reserve in a transaction of its own first; the freshness carries into the main transaction |
| `"Padding fields must be zeroed"` | argument layout drift | rebuild the args from the official SDK's IDL, not the repo's struct |

Chain build and run so a failed compile CANNOT fall through to the previous binary: `cargo build … | grep -E 'error|Finished' && ./bin` exits with grep's status and silently reruns yesterday's artifact, whose output then reads like a fresh result of the new code. Use `cargo build --bin X || exit 1` (or assert on a line only the new build prints), and when a run contradicts the patch you just applied, suspect the stale binary before suspecting the program.

Measure the state gates too: read the flag bytes the handler checks (e.g. Kamino's
`obligation_order_creation_enabled` at `repr(C)` offset 3306 of the market account — 0 in all 52 markets)
and confirm the offset by letting the deployed program enforce it: patch the fork byte and watch the
`OrderCreationDisabled` gate open. Map the whole flag block from the SDK IDL's ACCOUNT layout rather than the
source's declaration order — the IDL lists fields in deployed order, so anchoring one verified flag offset on
its sequence reads the neighbours (with `obligationOrderCreationEnabled` pinned at 3306, the two live bytes at
3310/3311 resolve to `borrowOrderCreationEnabled`/`borrowOrderExecutionEnabled`, i.e. the reachable live
surface is the borrow-order book, while obligation-order creation stays 0 in every market).

### Kamino order args (deployed layout, differs from master)

`set_obligation_order(index u8, order)`, order = 128 B: `condition_threshold_sf u128`,
`opportunity_parameter_sf u128`, `min_execution_bonus_bps u16`, `max_execution_bonus_bps u16`,
`condition_type u8`, `opportunity_type u8`, `padding1 [u8;10]`, `padding2 [u128;5]` — both paddings zeroed,
no trailing `min_expected` argument. Master declares named mint fields plus that trailing argument; sending
that shape is rejected with "Padding fields must be zeroed". Re-derive such layouts from the official SDK
tarball's IDL (`npm pack @kamino-finance/klend-sdk`, then `src/idl/*.json`) instead of guessing.

### Remaining-accounts counts are per-call, not static

`refresh_obligation` wants exactly `deposit_count + borrow_count` **at that moment** (`utils/accounts.rs`
parse). One reserve works before a borrow and fails after it with `Custom(6006)` plus an explicit
`expected_remaining_accounts=…, actual_remaining_accounts=…` xmsg — read that xmsg from the logs before
redesigning account layouts.

When 6006 instead names a specific collateral index whose stored slot is zeroed/default, feed EVERY slot
from zero through the highest populated one with its literal stored pubkey before redesigning anything. If
that faithful per-slot list still rejects, the mismatch is the deployed build's own view of the obligation,
not the client ABI: classify the candidate as blocked-by-deployed-view and stop tuning account order.

When a successful withdrawal's account list OMITS the debt reserve because the build counted no borrow, the
stranded liability is proven structurally: a transfer that never receives an account cannot decrement its
borrow aggregate, and if the program closes the obligation in the same transaction the debtor identity is
gone too. Prefer that argument over hunting for the aggregate's byte offset, and quote the dollar figure as
"recorded on the obligation", not "read from the reserve". A panic log's `file:line` also belongs to the
DEPLOYED revision, so reading that line in the repo copy can name an unrelated function; verify the framing
bytecode first rather than treating the printed line number as a source pointer.

### Obligation borrow entries (deployed KLend)

Borrow slots start at **1208** with stride **200** (the u64 at 1184 is `lowestReserveDepositLiquidationLtv`, not a slot), and the borrowing reserve pubkey sits at **entry+24** — not at
the entry's head, where the bytes are rate/amount data that decodes into plausible-but-nonexistent
pubkeys. Next to the deposits (96, stride 136) and the SF totals at 2208/2224/2240/2256
(deposited/borrowed/allowed/unhealthy); the deployed build's own active-borrow flag `hasDebt` is at **2287** and a 0 there means no liquidation can be built on the account however large its stored debt fields are. Derive all of it from the SDK IDL's `types.Obligation.fields` — IDL order IS deployed order, whereas a source struct walk drifts. Scan the whole account for
program-owned pubkeys to settle such an offset instead of probing candidate field positions: on a $48M
obligation that scan named the market, both deposit reserves and the debt reserve in one pass, while four
hand-guessed offsets had found nothing.

### Borrow-order book (the live order surface): guarded — do not re-audit

`borrowOrderCreationEnabled`/`borrowOrderExecutionEnabled` are the flag bytes that are ON in live markets
(see the flag-block rule above), so the reachable order surface is the borrow-order book, not obligation
orders. The fill path (`handler_fill_borrow_order.rs` v2 + `state/borrow_order_operations.rs`) was audited
(Nov 2026) and holds: destination bound to the order's stored `debt_liquidity_mint`/
`filled_debt_destination` (`check_accounts_match_order`), expiry (`BorrowOrderFillTimeLimitExceeded`),
amount caps (`BorrowSize::AtMost` + `min_borrow_order_fill_value` + `check_order_remaining_debt_value`),
rate ceiling (`reserve_config.max_borrow_rate_bps() > order.max_borrow_rate_bps` → reject; a config max,
so conservative in the right direction), term + maturity (`is_term_satisfied` against the configured term
and against `seconds_until_maturity`), and the exec-enabled gate. The filler drives the borrow as
`owner = payer` — by design for a standing order, and the guards above are what make it safe. Still unread:
the rollover-execution body and the state of the two rollover/migration flags (their bytes sit outside the
market's mapped flag block).

### Market-wide autodeleverage: no floor, no rate cap — measure debtors first

The deployed build lowers the LTV at which *anyone* may deleverage a reserve's positions once that
reserve's deposit or borrow limit is crossed: `eligible = 1 - bps_per_day/10_000 * days`, from 100 % down,
saturating at zero (no floor), and the only deployed bound on the rate is "greater than 0" — live values
reach 7200 and 48000 bps/day. This is a config-class lever, not a proven loss: of 1400 obligations touching
the seven reserves with enabled clocks and 0 % thresholds, **zero** carried a borrow the deployed build
recognises, and a liquidation must repay debt. Establish the debtor population (the deployed build's own
`borrow_count`, see above) before attaching any severity to an autodeleverage finding. Then test the two sets
for DISJOINTNESS instead of scanning one side: match every obligation's borrow entries (stride 128, reserve at
entry+24) against the clock-running reserves, and read each matched reserve's `autodeleverage_enabled` — a
borrower population sitting on feature-off reserves, plus enabled reserves with no borrowers, means the branch
has no reachable victim whatever the clocks say (measured: 148 reserves with running clocks, a healthy
$5.3 M borrower among 40 on them, and `enabled=0` on every reserve those borrowers touched). One-sided matching is the classic error: the branch fires on EITHER a crossed deposit limit on the obligation's collateral reserve OR a crossed borrow limit on its debt reserve, so also collect the obligations that DEPOSIT each clock-running reserve and screen those through the deployed build's own `hasDebt`/`borrow_count` before claiming a victim — on this population the deposit side surfaced 1,157 obligations and every one was a debtless ghost, which makes the branch inert for the opposite reason and is itself the finding (references/liquidation-refresh-contract.md). Two doors in this family are closed by ABI evidence, not prose: the SDK IDL gives `markObligationForDeleveraging` a `lendingMarketOwner` signer, so permissionless marking is not the route in; and the withdraw-ticket *progress callback* IS in the SDK IDL, but on the instruction named `enqueueToWithdraw` (accounts `progressCallbackCustomAccount0/1`, arg `progressCallbackType`), not on an instruction whose name contains `ticket` or `callback`. Search an IDL by instruction SEMANTICS and by account/arg names, never by a user-facing concept word: a name-only grep reports a false 'not in the IDL' and sends you to a needless ELF hunt. The deployed ELF independently carries `WithdrawTicketProgressCallbackAccountsMissing` / `InvalidWithdrawTicketProgressCallbackConfig`. A hand-built probe with two dummy custom accounts established the enum: `progressCallbackType` 0 and 1 deserialise and then hit `Custom(3012)`, 2 and 3 return `Custom(102)` (`InstructionDidNotDeserialize`). Proving arbitrary CPI still requires satisfying the 3012 gate, so park it with that named condition rather than claiming a clean surface.

Read the clocks
at their validated offsets, not guessed ones (`DEP_TS=280`, `BOR_TS=288`, feature flag at config base
`4856+94` on an 8624-byte reserve) — a self-calibrated sweep over hand-picked byte ranges returns a silent
zero that reads as "no affected reserves".

### Reading live scalars without an IDL

Walk the repo's structs for RELATIVE offsets only, then calibrate the absolute base on live data: find a
field whose value pair is unique and self-describing (a reserve's `(loan_to_value_pct, liquidation_threshold_pct)`
pair pinned the config base in one scan), take `base = anchor_offset − relative_offset`, and confirm with two
independent witnesses — values the deployed program itself enforced (vault accounts its own constraints
accepted, an available-liquidity number that produced an insufficient-liquidity error) and the plausibility of
the whole population's values for the neighbouring fields. A text walk mis-sizes nested structs and drifts
silently (`LastUpdate` read as 8 B instead of 16 shifted every later field by 8), and a struct-size assert
against the live account size catches only whole-struct errors, not shifted fields. A conservation-identity search (`mint_supply ≈ available + borrowed`) is only as good as its inputs: a collateral-mint offset learned on ONE reserve is not universal, and `mint_supply < available` on another reserve proves that input is wrong, not that the reserve is broken. Reject a winning hypothesis whose decoded value is 0 on every reserve: that is a padding field, not an aggregate. A search that passes those checks still counts only as a verified negative on the method, not as evidence that reserve accounting is sound.

Before joining a saved sweep JSON to fresh RPC reads, decode one sample row end to end: print the keys the
row actually carries (not the ones you remember writing) and read one known field from one account.
A stale key name or a `dataSlice` shorter than the field yields zeros, and zeros read as "no positions" — the shape of a silently empty result. When changing what a tuple holds, change its serializer in the SAME edit: an `enabled` byte replaced by a day count but still saved under the old keys silently becomes `None` at join time. For autodiscovered address sets, print the snapshot's first few hundred bytes and assert the collected values' owner/size profile against one known member before trusting any zero: a recursive collector takes the FIRST string-valued key it finds, so a snapshot whose reserve field is `pk` yields a set of `mint` addresses instead, and successive scans then "discover" zero hits for entirely different reasons. An **empty per-entry array** in a saved scan is the same trap one level deeper: a row whose `borrows` list is empty while the obligation's own account plainly carries debt means the entry parse failed, so take health from the obligation's aggregate totals (they were cross-checked row by row) and never quote per-entry breakdowns from a source you have not validated on one known-positive row.

**Resolve an account set from the instruction that already touched it.** When a byte-level read cannot pin an address, stop reading hex and read the chain instead: `getSignaturesForAddress(<the account you care about>)` → `getTransaction` (decode per the traps above) → the matched instruction's account list is ground truth exactly as the deployed program used it. An obligation's own `refresh_obligation` transaction lists its deposit reserves then its borrow reserves in the deployed build's own counting order — that resolved a debt reserve after two blind offset attempts failed — and the same list is evidence of how the deployed build COUNTS that account's state.

**Find a PDA by asking the chain, not by hand-rolling curve math.** Accounts that no imported helper can derive (a farm user state, a per-owner metadata account) fall out of a 256-way bump sweep: build every candidate as `sha256(seeds ‖ bump ‖ program_id ‖ "ProgramDerivedAddress")` and send them in ONE `getMultipleAccounts` — the address that resolves to a real account owned by the expected program is the PDA, and the sweep doubles as proof that the account exists (a 920-byte farms user state turned up at bump 255 this way). Take the seed recipe from the repo's own helper rather than the docs (`utils/seeds.rs`: KLend's obligation farm user state is `[b"user", farm_state, obligation]` under the farms program id), and when the source's `farm_collateral`/`farm_debt` offsets read as non-existent addresses on the live reserve, treat the farm state the deployed build names in its required-ix log as the real one — the deployed layout has moved those fields. With no farm named, resolve the pointer by scanning the reserve's 32-byte windows for an account owned by the farms program (validate the scan on a reserve whose farm state is known first), and expect a FARMLESS reserve to need no farms step at all: the deployed build answers `NoFarmForReserve` (6050) and the gate moves to the plain V1 path, so classify candidates by whether the deposit reserve has a farm before assembling the transaction.

**A stored aggregate is not the deployed build's view, and the common benign cause is a completed repay.** Before calling a non-zero stored debt field a defect, byte-verify three things on every victim: the active-debt flag (`hasDebt`), the occupancy of the borrow slot array (count of non-zero bytes across the full region), and the stale flag. A cleared flag, an empty slot region, and `stale=1` together describe the intended post-repay state. In that state a refresh recomputing zero borrows, a full collateral withdrawal, and `ObligationBorrowsZero (6023)` on liquidation are all expected behaviour, not a freeze or an extraction. Derive the borrow-region base and stride from the SDK IDL's account `types` order, not from a source struct walk or a `0xff` marker: an off-by-24 read lands in padding and manufactures a fake "borrow region" full of sentinel bytes. A control with `hasDebt=1` and populated slots is mandatory, but reaching liquidation math on the control proves only that the wiring works, it does not convert the repaid victims into findings. When a byte-level check disproves a class, retract it in the same pass across the finding file, coverage ledger, draft, addendum, send guide, and checksum manifest, then re-verify with `sha256sum -c`; a stale claim left in any active artifact is what gets submitted. Consequence for the lending money paths: references/lending-money-paths.md.

### Token-2022 mints and optional account slots (fixtures)

When a fixture mint is Token-2022, the harness needs that program loaded, and `add_program` only accepts names it recognises from the fixtures directory: dump the on-chain Token-2022 programdata ELF to `tests/fixtures/tokenzq.so` (the name is recognisable, "token2022" is not) and register it as `tokenzq`. Then match the token program slot to the SIDE whose mint is T22 — the repay/liquidity mint's program guards the repay accounts, the collateral mint's program guards the withdraw accounts — because swapping them surfaces as `ConstraintMintTokenProgram` (2022) or `InvalidProgramId` (3008) on the account that pairs with the wrong one. A pool whose collateral is T22 and whose debt is plain SPL therefore needs T22 only on the withdraw side. For optional accounts that are absent, an empty slot is not accepted: `Option<AccountLoader<…>>` still demands an account owned by the expected program (`AccountOwnedByWrongProgram` 3007 on the system program), while a `Program`/address-constrained slot rejects anything but its exact key — so pass a real, correctly-owned account (a sibling farm account works) rather than a placeholder.

A deposit instruction's destination collateral is the RESERVE's cToken supply vault (`#[account(address = reserve.load()?.collateral.supply_vault)]`), never the depositor's ATA — passing a derived ATA fails with `ConstraintAddress` (2012).

Before authoring a PoC, list `src/bin/` for an older `*poc*` binary aimed at the same instruction: an unwritten-but-unrun PoC from an earlier pass is free reconnaissance — building it costs a compile, and its first failures (an account-count rejection, a missing farm ix) are the deployed build teaching you the contract. Port its constants into a new bin rather than starting from a blank harness, and keep the fixture prefix per target (`ldN_*`) so two victims can coexist without clobbering each other's files.
