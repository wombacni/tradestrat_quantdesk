# events_flow-r01: checker's reading of `ef_gap_auction`, written before the freeze

28 Dec 2026, `rc-checker`. Nothing was run or computed; no price and not `t1_ndx_cross.csv` was opened; no code in
`scripts/research/center/events_flow/` and not the skeptic's gap note or the power outputs were read. Read: plan, settings,
the data sheets and loader docstrings, the data note (whole file, sections 1, 5, 8, 9 used), `quantdesk/us_panel.py`,
`quantdesk/universes.py`, older desk code for members and filings (`scripts/research/search/{intraday_stocks/lib.py,
news_clock/build.py}`), and column names of the source tables.

Marks: **[A]** could move the main figure (net lead of both legs, bp a day) by more than 1 bp; **[V]** hardly moves the main
figure but can flip a condition or verdict; **[S]** small. All sizes are judgement, not measured.

Notation: D the day, P the session before D. `S` = `$QUANTDESK_STORE/ext`.

## Part 1: the test as I would code it

### Step 0. Sources

| what | file | columns |
|---|---|---|
| calendar, early close | `S/alpaca_minutes/sessions.parquet` | `date open close early_close` |
| members S&P 500, NDX | `meta/sp500_membership.csv`, `meta/ndx100_membership.csv` (`universes.intervals`, renames applied) | `ticker start end` (end exclusive) |
| members S&P 400, 600 | `S/us_smid_universe/clean/membership.parquet` through `us_panel.member_days` | `index date label known_from cik` |
| daily, checked | `S/us_panel/{high,low,close,price,volume,open}.parquet` | wide, date x label |
| daily, raw | `S/alpaca_daily` (`read_bars(label, adjusted=False)`) | `open low close` |
| actions | `S/alpaca_daily/corporate_actions.parquet`, `S/alpaca_minutes/events.parquet` | `type ex_date symbol source_symbol rate special`; `ticker date kind` |
| auctions | `S/alpaca_auctions/raw/*.parquet` | `label symbol date side t x p s c` |
| minute bars, raw, all sessions | `minute_store.read_bars(label, session="all", adjusted=False, source="alpaca")` | `open high low close volume` |
| crosses (control) | `minute_store.read_crosses(adjusted=False, official_only=True)` | `open_cross close_cross` |
| results | `S/sec_fundamentals/raw/ZipLime__sec-8k-events`, `.../ZipLime__earnings-calendar` | `cik item_code accepted_at is_amendment`; `ticker announced_at session first_tradeable_session` |
| exchange, else | `.../ZipLime__security-master` | `exchange` |

Auction `t` is UTC: convert to America/New_York before any comparison (minute bars are naive New York, stamped at the start).
Drop exact duplicate auction rows.

### Step 1. Members of the day

D a session from 2017-02-01 to 2021-12-31. Drop early-close days D entirely (no order, no like stock, account return 0).
Group of a stock on D: 1 = S&P 500 or NDX, 2 = S&P 400, 3 = S&P 600; lowest number wins.

Q1 [S]: "same list" can be read as (a) three groups, S&P 500 and Nasdaq-100 together, or (b) four lists, NDX-only names apart;
I would take (a); it matters because the like stocks and condition 3 are formed by list.

Q2 [S]: S&P 500/NDX members can come (a) from the daily store's intervals or (b) from another reconstruction; the meta labels
must also be mapped to panel and minute labels (`SYM@<year>`, renames); I would take (a), map by label and ticker-change table,
and count the unmapped; it matters because a lost label is a lost dead company.

Q3 [S]: two share classes (GOOG/GOOGL, FOX/FOXA, UA/UAA) are (a) two stocks or (b) one company with one place; also two panel
columns of one renamed company (CREE/WOLF); I would take (a), and only the label the list names that day; it matters for the ten
places.

### Step 2. The evening before

1. `C` = official closing auction of the listing exchange on P (step 6 for the choice). Keep if `C >= 5` (before any dividend).
2. `T` = median over the 20 sessions ending at P of `price x volume` (panel). Keep if `T >= 5,000,000`.

Q4 [S]: "last close" can be (a) the closing auction of P, (b) the raw daily close, (c) the panel's `price`; and if P has no
auction, (a) drop or (b) fall back to the daily close; I would take the auction and drop; it matters for halted and thin names.

Q5 [S]: the median can require (a) all 20 sessions or (b) any available; I would take (a); new listings and spin-offs.

3. ATR: for each of the 14 sessions i ending at P, `TR_i = max(H_i - L_i, |H_i - Cl_(i-1)|, |L_i - Cl_(i-1)|)` on panel
   `high, low, close` (scaled level); `atr = mean(TR_i) / Cl_P`, a fraction. All 14 needed.

Q6 [A]: "mean true range of the 14 sessions, in percent of the last close" can be read as (a) mean of ranges in price units over
the close of P, (b) mean of each day's `TR_i / Cl_(i-1)`, or (c) either of these from raw daily bars; I would take (a) on the
panel; it matters because atr sets the order threshold, all limits and the like-stock scaling (after a crash (a) and (b) differ
by a tenth and more).

4. Drop the stock on D if (i) an action with ex-day D: `forward_splits, reverse_splits, unit_splits, stock_dividends,
   spin_offs` (matched on `source_symbol`), `cash_dividends` with `special`, or a `new_company`/`distribution` event of
   `events.parquet`; (ii) a listed false day lies in the 15 sessions that feed the ATR.

Q7 [S]: "new share" and "special dividend" can be read (a) as the action flags above or (b) also as the panel's `decisions`
rows "new share: no return"; rights distributions in or out; I would take (a) plus the panel rows, rights out.

Q8 [S]: "a listed false day ... or a split without repair" can be (a) the seven days of data note section 5 (WRK, EBIX, RRD,
TGNA, SRC, ARNC, AAN; CKH "looks real"), (b) all eight, (c) also JWN 2018-03-26, WYN 2018-06-01, GRUB 2021-06-15; "split
without repair" is defined nowhere; I would take (c) without CKH. The plan should carry the list in the settings.

Q9 [S]: the panel's `suspect` flag is (a) ignored or (b) excludes D or P; the plan is silent; I would take (a); it matters on
9, 12, 16, 18 March 2020, when nearly every close is marked.

5. Ordinary dividend with ex-day D (`cash_dividends`, not special, `rate` summed by symbol): `A = C - dividend`; else `A = C`.
   `A` is used for limits, the 9:27 distance, the like-stock and list gaps and the 40% bound.

Q10 [S]: "taken off the last close" may apply (a) to all uses of the last close or (b) to the limits only; atr stays a fraction
of the unadjusted close; I would take (a).

6. Limits, k in {0.75, 1, 1.25, 1.5}: buy `floor_cent(A x (1 - k atr))`, short `ceil_cent(A x (1 + k atr))`. Round
   `100 x value` to 6 decimals before floor or ceil (float noise).
7. Rule 201: no short order on D if `low_P <= 0.90 x close_(P-1)`, on panel-scaled low and close (so a split does not trigger).

Q11 [S]: "traded 10% or more under its previous close" can use (a) panel-scaled low/close, (b) raw daily with the dividend of
P taken off, (c) minute bars including pre-market; I would take (a), inclusive at exactly 10%.

### Step 3. The morning (who gets an order)

1. `x` = close of the last minute bar stamped 04:00 to 09:26 of D (raw). No bar: no order.
2. `dist = (x / A - 1) / atr`. `dist <= -0.5625`: four purchases. `dist >= +0.5625`: four short sales (unless rule 201).
   No order if `|x / A - 1| > 0.40`.
3. Results known: an 8-K with item 2.02 (original filings, not 8-K/A) accepted in `[P 16:00, D 09:20]` New York, or a calendar
   row for the stock with `announced_at` in that window, or with `session = pre_market` and `first_tradeable_session = D`.
   Then no order.

Q12 [A]: how a filing reaches a stock is not said: (a) by `cik` from the membership file (400/600) plus the security master or
calendar `ticker` (500/NDX), (b) calendar `ticker` only, and time taken from `accepted_at` or from `knowledge_date`
(partly estimated); I would take cik and ticker united, `accepted_at` converted from UTC, unmapped = no results, share
counted; it matters because about a third of the large gaps are results, and every missed one enters the claim.

Q13 [S]: the calendar clause can be (a) as in step 3.3 (answer 8 of section 9: "before the open" counts without a filing,
whatever its time) or (b) only rows accepted in the window (section 2, step 6, read alone); I would take (a). Also: `P 16:00`
on an early-close P (13:00) misses releases from 13:00 to 16:00; I would take 16:00 as written.

The claim's orders are all of these, with no cut.

### Step 4. The cut to ten (account only)

Per D and side rank by `|dist|` descending, keep ten stocks; ties by label ascending. The cut comes after rule 201 and results
and before the auction, fills and repairs; a repaired-out case leaves its place empty.

Q14 [S]: a case removed by a repair can (a) leave its place empty or (b) be replaced by the eleventh; I would take (a).

### Step 5. The official opening

Rows of the opening side on D: listing exchange `x`, condition `c` containing `Q`; if that exchange sent none, `O`; several:
the one with the largest size `s`. Price `p`, time `t`. None, or `t > 15:30:00`: no fill.

Q15 [A]: the listing exchange is defined circularly ("the exchange that sent the official opening"): other venues send their
own `Q` too. It can be (a) the venue among N, Q, A, P whose `Q`/`O` print is largest that day, (b) the security master's
`exchange` (latest, not of the day), (c) the venue of the closing auction of P; I would take (c), with (a) where P has none,
and count disagreements with (b). It decides the fill price, the NYSE/Nasdaq split, condition 4 and the soundness check.
The plan should name one rule.

Q16 [S]: "two of a kind: the larger" is (a) the larger size or (b) the larger price; I would take (a).

### Step 6. The official closing

Same venue, closing side: condition `M` (market center official close), else `6` (closing print); several: the largest size.

Q17 [A]: the plan and the settings define the official condition for the opening only; the closing could be (a) `M` then `6`,
(b) `6` then `M`, (c) the raw daily close; I would take (a); it is the exit of every case and like stock, and the `C` of
step 2.

No closing auction on D: exit at the next session that has an official auction of the stock; none ever: the panel's last
payment (`ends.paid`, else table `by_reason_v1`). Return booked on D.

Q18 [S]: "next official auction" is (a) the next opening or (b) the next close; I would take whichever comes first (a), with
splits and dividends in between applied; rare.

### Step 7. Fills, cases, returns

Buy fills if `open <= limit - 0.01` (compare in integer 1/10000 dollars); short if `open >= limit + 0.01`. Each filled
(stock, limit) is one case with `r = close / open - 1`, signed `s = +1` long, `-1` short.

### Step 8. Repairs (claim judged on the survivors; the unrepaired figure beside it)

Applied in order, each counted:
1. (i) unsound print: keep if `size >= 0.5 x volume of its own minute` or `size >= 0.25 x the largest minute volume of
   09:30 to 09:44`.
2. (ii) `open < 0.999 x min(low)` or `open > 1.001 x max(high)` over the bars stamped `floor(t)-1, floor(t), floor(t)+1`
   (09:29 is a pre-market bar).
3. (iii) `|(raw_open_D / raw_close_P - 1) - (panel_open_D / panel_close_P - 1)| > 0.03`.
4. (iv) `|official close / raw daily close - 1| > 0.01` on P or on D.

Q19 [A]: (iv) can test (a) the close of P (data note step 6, at 3%), (b) the close of D, or (c) both; I would take (c); it
matters because it removes mostly March 2020 closes, where one day is worth many bp.

Q20 [S]: (iii) "overnight step" can be (a) open over previous close, as above, from raw daily bars, (b) the same with the
official prices, (c) close to close; I would take (a) (data note step 5). It may drop true crash openings.

Q21 [S]: with `Q` as official record, "the size of the official print" can be (a) the size on the `Q` row or (b) on the `O`
row, which may differ; a missing own-minute bar or a late opening (after 09:44) can count as sound or unsound; I would take the
size of the chosen row, no bar in own minute = unsound, late openings judged by the own-minute clause. Also whether (i)
applies to Nasdaq names (the check is headed "NYSE and all others"); I would apply it to all.

Cases over 40% (official open against A) are listed and looked at before returns.

Q22 [S]: the outcome of the look by hand has no rule; I would remove nothing that is not on a named list.

### Step 9. Like stocks and the lead

For each D and group: stocks of the group that pass step 2.1 to 2.4, have **no order wanted** (not `|dist| >= 0.5625`, this
includes those without a pre-market trade), no results by step 3.3, an official open (by 15:30) and close on D, survive repairs
(i) to (iv), and `|open / A - 1| / atr_j < 0.5`. `u = mean over j of (close_j / open_j - 1) / atr_j`. If fewer than 20: the
mean over all stocks of the group without an order wanted that have both auctions (and pass the repairs), results or not, any
opening. Like return of a case = `u x atr_i`. No cost, no whole shares on like stocks.

`lead = s x (r_i - u x atr_i)`.

Q23 [A]: whether like stocks pass the case's own exclusions (price, turnover, ex-day, ATR window) and whether stocks without a
pre-market trade are among them: (a) yes and yes as above, (b) all list members with no order; I would take (a); the group with
no pre-market trade is large and thinner (about 40% of gap cases had none), and it moves the yardstick.

Q24 [A]: "repaired" can remove like stocks too (a, above) or leave them untouched (b: repairs are only named for cases and
order days); I would take (a), the same function on both; it matters on the NYSE, where unsound early prints sit inside half an
ATR too.

Q25 [S]: the fallback "all stocks of the list without an order" (a) drops the results and half-ATR conditions or (b) drops
only the half-ATR condition; I would take (a), as written above, because a results stock has no order; it
matters exactly on the days when the whole list gaps. A case with no like stock even then: dropped from lead, counted.

Q26 [S]: stocks over 40% at 9:27 have no order but were "wanted" or not; I would treat them as wanted (not like stocks).

### Step 10. Cost, legs, days, error

Per filled case: `q = 100 x 2500 / T` (percent); `cost_bp = max(7, 1 + 37.5 sqrt(q) + 12.5 sqrt(q))`. `net = lead -
cost_bp / 10000`. Twice the cost: `2 x cost_bp`.

Q27 [A]: "the larger of 7 bp and 1 bp of fees + ..." can be (a) `max(7, 1 + 50 sqrt q)` or (b) `max(7, 1) + 50 sqrt q`; I
would take (a) (fits the stated mean of 7.3 bp); (b) costs about 6 bp more.

Leg of a day = mean of `net` over all filled cases of that side (all limits pooled, one stock can count four times). Day =
mean of the two legs, or the one that has a fill. Days without a fill are not in the series. Mean = average over days.
Newey-West of the mean: Bartlett weights `1 - l/6`, l = 1..5, lags counted in observations of the series, no small-sample
factor; `t = mean / se`; one-sided normal p; passes if `p < 0.05` (t > 1.645).

Q28 [S]: days without a fill are (a) left out or (b) zero; and lags count (a) observations or (b) calendar sessions; I would
take (a) and (a). Small for both legs (nearly every day has a fill before the cut), larger for a single leg or exchange.

### Step 11. Conditions and verdict (on the repaired cases)

1. mean net lead > 0 with `p < 0.05`.
2. mean > 0 without the year 2020; separately, mean > 0 without the ten days with the highest daily net lead of both legs.
3. mean > 0 after removing cases on days when their own group gaps: median over the group's stocks (step 2 passed, official
   open present, all of them) of `(open / A - 1) / atr` is `< -0.5` for a purchase case, `> +0.5` for a short case. Then day
   means anew.
4. mean lead **before cost** > 0 on NYSE (venue N) cases and, apart, on Nasdaq (venue Q) cases, each with its own day means.
   A, P and unknown count only in the main figure.
5. account of 25,000 ends above 25,000 after cost.

Q29 [V]: "gaps in the direction of the order" can mean (a) the direction of the gap that called the order (list down for a
purchase) or (b) the direction of the trade (list up for a purchase, the opposite); I would take (a), which is what the reason
given (rebound) needs. The wording should say "down for purchases".

Q30 [V]: condition 3 removes (a) the cases of that group and side or (b) the whole day; I would take (a) (the settings say
"days ... left out", which reads as (b)). The median's population: (a) all eligible stocks, (b) those without an order.

Q31 [V]: condition 2 is (a) two separate means or (b) both removals together; I would take (a).

Q32 [V]: "account above zero" is (a) compounded final equity, (b) arithmetic mean of daily returns x 252 ("yearly mean ...
only its sign is a condition", section 5); I would take (a) and show (b). They can differ in sign near zero.

Verdict, first that applies: FALSE PRICE (step 13) / AGAINST (mean <= 0) / STOP (any of 1 to 5 fails) / WORTH A READ. Each
leg: above zero at p < 0.05 / not shown / zero or below.

### Step 12. The account

Start 25,000 (also 10,000, 100,000). For each session D, `E` = equity after P. Orders from step 4; per stock and limit
`shares = floor(0.025 x E / limit)`. All fills happen at the official opening, all exits at the official close; no order
affects another during the day; longs and shorts are added. `pnl = sum s x shares x (close - open) - cost`, with `cost =
shares x open x cost_bp`, `q = 100 x 0.1 E / T`. No interest, no borrow fee. `E` then `+ pnl`. Sessions without fill or early
close: return 0. Return of D = `pnl / E`. Repaired cases are not traded in the judged account.

Q33 [V]: shares are sized at (a) the limit price (an order must name a number before the auction), (b) the last close, (c) the
9:27 price, (d) the fill price; I would take (a). Longs then spend less than a quarter place, shorts more.

Q34 [V]: the equity for the size is (a) current equity (compounding) or (b) the starting sum; and `q` then uses (a) the current
tenth or (b) the fixed 2,500 / 1,000 / 10,000; I would take (a), (a).

Q35 [V]: the judged account trades (a) repaired or (b) unrepaired cases; I would take (a) and show (b).

### Step 13. False prices and shown controls

**Independent price.** Members of the NDX on D from 2018-05-01, no repairs, the claim's orders. Version 1 official open,
version 2 `open_cross` for both fill and price; exit official close and the same like return in both. Only orders where both
prices exist. FALSE PRICE if version 1 minus version 2 of the mean net lead of both legs > 3 bp.

Q36 [V]: "the whole test runs twice" leaves open (a) the exit and the like stocks unchanged, only the case's opening swapped,
or (b) crosses also for exit and like stocks; and a missing cross as (a) order dropped from both or (b) no fill in version 2;
I would take (a), (a). The like returns use the group's stocks, not NDX names only.

**NYSE by soundness.** NYSE cases before repair (i), otherwise repaired: lead of unsound beside sound; lead of cases whose
official print's minute is the largest-volume minute of 09:30 to 09:44 beside the rest. FALSE PRICE (for the NYSE, main claim
failed) if the lead before cost inside that firmest group is <= 0.

Q37 [V]: "the official print is itself the largest of the first 15 minutes" can be (a) its minute is the largest, (b) its size
is at least the volume of every other minute, (c) its size is at least every minute including its own (nearly never true); I
would take (a). The verdict hangs on the group, and the sentence also needs "and above zero outside" or not: I take the
condition as "<= 0 inside", as after "i.e.".

Shown only: pessimistic price; first minute taken back; each limit; lag-1 form; twice the cost; the rest of section 7.

Q38 [S]: "average price of the auction's minute": `read_bars` has no vwap; (a) vwap of the raw bar file, (b) (O+H+L+C)/4;
I would take (a).

Q39 [S]: "open of the second minute bar after it": (a) bar stamped floor(t)+2, (b) the second existing bar after floor(t)
(or floor(t)+1); I would take (b), second existing.

Q40 [V for that figure only]: lag-1 form: with an order for every stock there is no stock "without an order", so the like
stocks are undefined; (a) use the same like set as the main form (9:27), (b) all stocks opening within half an ATR; I would
take (a), no results filter on the orders, no cut. The plan should say.

## Part 2: contradictions, text against header and settings

1. Header `headline: grid_average` and `grid: rung_atr` against section 5 and answer 1: one pooled mean over all filled orders.
   The bench's grid average (mean of four daily series) gives another figure **[A]**. I follow section 5.
2. Header `costs: {bps: 3.5}` is only the floor; the text's cost depends on turnover (claim and account) **[A]** if a bench run
   takes the header.
3. `official_condition: [Q, O]`: nothing for the closing (Q17).
4. Settings `list_gap_atr` "days ... left out" against the text's "case's list" and "40% of the fills" (Q30).
5. Header `falsified_if` names only the Nasdaq-100 false price, not the NYSE one of section 4 (which fails the main claim).
6. Section 4 "FALSE PRICE" is on the net lead; header says "lead". Nearly the same, say "net".
7. `seed: 20261228`: nothing in the plan is random; say what it is for or drop it.
8. Condition 5 "account above zero" against "only its sign [of the yearly mean] is a condition" (Q32).

## Part 3: ranking

- **[A], settle before the freeze:** Q15 (listing venue), Q12 (filing to stock and time), Q23 and Q24 (who is a like stock,
  repaired or not), Q19 (which close in repair iv), Q17 (closing print), Q6 (ATR form), Q27 (cost formula), contradictions 1, 2.
- **[V]:** Q29 (direction of the list gap), Q37 (firmest NYSE group), Q36 (cross version), Q30, Q31, Q32, Q33, Q34, Q35.
- **[S]:** all others.

Expected consequence: without answers to the [A] questions two codings will agree in daily correlation less than 0.99.
