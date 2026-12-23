# Hunt: second versions of the desk's own rules that make money (23 Dec 2026)

Five rules, each a changed version of a record that earned money and was closed. Nothing was run. Figures marked
"record" are quoted from the desk's files; "arithmetic" rearranges record figures and is not a result. Web sources
were read as abstracts or summaries unless stated.

**What the records say in one line.** The desk's best rules are right when invested and rarely invested: the 15:40
reversal holds something on 23% to 31% of days at 9% to 14% average exposure (`index_reversal_live`), the crypto
rule holds 21% of its sleeve (`crypto_trend`). Each was then judged as a stand-alone book beside T-bills. None was
tested laid over a holding the owner would keep anyway.

## V1. Dip overlay on a core holding

Parent: `meanrev_etf_opt_1540` (and `index_reversal_live`). Hold the index always and add half an account more on
the days the reversal rule is long. The payer is whoever must sell into a weak close: hedgers of options and
leveraged funds (Baltussen, Da, Lammers, Martens 2021) and index products (Baltussen, van Bekkum, Da 2019).

- **Why the parent fell short (record).** Sharpe 0.78 [0.39, 1.18], largest loss -5%, but 44% in total over 2016
  to 2026, 3 to 4 points a year, because the account sat in T-bills four days in five. Alpha 1.4% to 2.0% a year
  (t 0.9 to 1.6). In `portfolio_core` it was mixed in by inverse volatility, which took the book's beta to 0.65.
- **Sources.** Nagel 2012, RFS 25(7), https://www.nber.org/papers/w17653: reversal returns are the pay for
  providing liquidity and rise with the VIX. Baltussen et al. 2021, JFE 142, https://www3.nd.edu/~zda/intramom.pdf:
  the last 30 minutes continue the day's move in over 60 futures, 1974 to 2020, and revert in the next days.
  Quantpedia 2026 on Pagonidis 2013,
  https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/
  (read through a summary): long after IBS below 0.10 on 15 equity funds, 18.2% a year to May 2013 and 5.05% at 4.5%
  volatility from May 2013 to Oct 2026, same-close fills, no costs, in cash about nine days in ten.
- **Rule.** Core: QQQ at 100% of the account, never sold. At 15:40 New York (12:40 on early closes) compute for
  SPY and for QQQ: IBS = (price at 15:40 - low so far) / (high so far - low so far). A fund's state turns on when
  IBS is below 0.15 and off when IBS at 15:40 is above 0.5 (the paper book's frozen levels). Overlay: 25% of the
  account in each fund whose state is on, bought and sold with market-on-close orders the same day. Exposure is
  1.0, 1.25 or 1.5. Borrowed money costs T-bill plus 2.5%; 2 bp a side. One grid: entry 0.15 or 0.20. Rows with
  another core: SPY and QQQ half each; the five-name momentum book (V4).
- **Data and comparison.** 1-minute bars of SPY and QQQ, 2016 to Dec 2026. Longer row on daily bars from 2000 with
  the next-open entry of V3. Compare with: the parent alone; **the core at constant daily leverage equal to the
  book's measured average exposure** (about 1.09, the decisive row); the core at 1.0 and at 1.5; 1,000 random
  placements of the same number of overlay days.
- **Expectation (arithmetic).** The overlay at 0.5 is the parent at its recorded size, laid over the index instead
  of over T-bills. So it should add the parent's 3 to 4 points a year to the index, of which constant leverage
  of the same size would give about 1.4 (0.09 times the index's excess return); the difference is the parent's
  alpha. Team C's held-day figures (22.4 bp a held day against 8.3 on all days, 2016 to 2021) give about 3 points
  instead of 2. Financing costs about 0.2. With a ceiling of 1.5 the two-fund overlay cannot be larger than this;
  more signal days need the wider universe of V3.
- **Main failure.** 96% of the parent's alpha came in 2020 and 2022 and its ten best days carry it. The book is at
  1.5 times exactly after falls, so a fall that continues costs half as much again. Second version: 0.5 less
  after a strong close (IBS above 0.8), which the Quantpedia piece suggests and the desk has not tested.

## V2. State switch: leaders in an uptrend, dip buying below it

Parents: `mom_rot_ndx100` with its trend filter, `risk_layer` rule R3, `meanrev_etf_opt_1540`. Own combination.
Momentum fails in rebounds after falls; the reversal rule earned most in exactly those years.

- **Why the parents fell short (record).** The 200-day filter cut the momentum book's 2008 loss from -52% to -21%
  but the information ratio fell from 0.68 to 0.21, "because the filter sits in cash through rebounds". R3 (less
  exposure in turbulent markets) gave +4.7 points in 2008 and -10.2 in 2020 for the same reason.
- **Sources.** Daniel and Moskowitz 2016, JFE 122, https://www.nber.org/papers/w20439: momentum crashes come in
  panic states and coincide with market rebounds. Butt, Kolari, Sadaqat 2024, Journal of Asset Management 25(5),
  SSRN 4342008 (abstract): switching from momentum to reversal when market volatility is high removes the crash
  losses in the US and other markets; a long and short stock result, so an analogy only. Nagel 2012.
- **Rule.** State from QQQ closes through t-1: ON when the close is above its 200-day average; the state changes
  only after two closes in a row on the other side. Orders at the close of t. ON: the momentum book as frozen
  (Nasdaq-100 members, return over 126 sessions ending 21 sessions ago, best 5, equal weight, last session of the
  month), 100%. OFF: the book is sold; SPY and QQQ are each bought with 50% of the account when their 15:40 IBS is
  below 0.15 and sold when it is above 0.5; the rest in T-bills. No leverage. One extra row: 25% QQQ added in ON.
- **Data and comparison.** 2016 to 2026 with minute bars; Feb 2007 to 2026 with the next-open entry (covers 2008).
  Compare with: the parent; the parent with the same filter and cash in OFF (shows what the reversal adds); QQQ
  under the same switch; the parent held at the constant share that gives the same average exposure; QQQ plus
  T-bills at the same beta.
- **Expectation and failure.** The filtered book's losses (record: -21% to -27%) with part of the rebound back.
  It fails if the reversal earns nothing in long declines: at lag 1 the four funds lost 14.6 bp a trade in 2008
  (Team C). Whipsaw around the average costs turnover. `idea_hb_state_momentum` was rejected because winners do
  not depend on the state; here the OFF state is the reversal rule, not the index. Second version: monthly state.

## V3. Open-entry reversal on 24 equity funds with a fixed slot

Parents: `meanrev_etf_fresh`, `meanrev_etf_book`; `x_reversal_next_open_entry`.

- **Why the parents fell short (record).** The wide books fell from 0.73 and 0.59 to -0.00 and -0.02 once the
  fill moved to the next close. Team C then found the gain sits in the next session (15.8 bp against 2.9 on all
  days), which a next-close fill misses: entering at the next open gave 0.79 [0.00, 1.71] against 0.38 on SPY and
  QQQ in 2016 to 2021 and 0.67 on four funds from 2000. It was never run on the wide universe. The slot of 1/22
  also kept exposure at 20%. Bond and gold funds lost 1.4 bp a trade; sectors made 15, countries 19.
- **Sources.** Nagel 2012. Hameed, Kang, Viswanathan 2010, Journal of Finance 65(1) (abstract): returns to
  supplying liquidity are economically significant after large market declines, which is the support for a slot
  that fills up when many funds signal together. Quantpedia 2026: the long rule held up best in country funds.
- **Rule.** Universe: SPY, QQQ, IWM, DIA, MDY, IJR, RSP, VTI; XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB; EFA,
  EEM, EWJ, EWG, EWU, EWZ, FXI. After the close of t take IBS from the official bar. Below 0.2: buy at the open
  of t+1. Sell at the first open after a close with IBS above 0.5. Slot 1/8 of the account a fund; gross at most
  1.5, scaled pro rata above twelve signals. 2 bp a side for the first eight, 4 bp for the rest, 5 bp as stress;
  T-bill plus 2.5% on borrowed money. One grid: sell at the close of the entry day instead.
- **Data and comparison.** Daily bars, 2005 to 2026 (all 24 exist). Compare with: the parent (same universe,
  next-close fill, slot 1/24); the same rule at slot 1/24 times a constant to the same average exposure (shows
  what the fixed slot adds); the 24 funds equal weight at the same average exposure; SPY; random entries. Also as
  the overlay of V1: QQQ at 100% plus these positions with the extra capped at 0.5.
- **Expectation and failure.** Team C's judgement for the family is a Sharpe of 0.4 to 0.6; here at several times
  the parent's exposure, with the account at 1.5 times on broad sell-off days. Fails on opening prices (Yahoo
  opens, wide spreads in EWU and EWG), and the desk's DAX replication had the wrong sign (-0.27). Second version:
  keep only the groups that pay, judged on years not used here.

## V4. Four-tranche leaders

Parent: `mom_rot_ndx100`. Closest entry: `mom_div`, which used four tranches but widened to 30 to 100 names.

- **Why the parent fell short (record).** Information ratio 0.42 [-0.08, 0.93], alpha t 0.86, loss -45%, and the
  result moves with the rebalance day: 0.61, 0.69, 0.48, 0.56, 0.64 for five offsets. `mom_div` cured the day and
  lost the return (0.50 against 0.60 for five names).
- **Source.** Hoffstein, Faber, Braun 2020, https://blog.thinknewfound.com/2019/11/the-dumb-timing-luck-of-smart-beta/:
  timing luck in long-only factor indices often above 100 bp a year; equal tranches cut it by 1/N.
- **Rule.** Same universe and score as the parent. Four tranches of 25%, rebalanced every 20 sessions at offsets
  0, 5, 10, 15. Each buys its best 5 equally and keeps a name while it ranks in the best 10. Signal through t-1,
  fill at the close of t, 5 bp a side. One grid: all members, or the 30 with the highest 60-session median dollar
  volume (few of those are missing from the store).
- **Comparison.** The parent on its own day; the mean and range of the parent over all 20 offsets (the honest
  parent); QQQ; QQQ plus T-bills at the book's beta. Average exposure is 100% in all rows.
- **Expectation.** The mean of the offsets with half the spread between start days; 8 to 12 names. No return
  claim: it is the base on which V1 and V2 should stand. Second version: 1.25 times with a QQQ sleeve.

## V5. Slow crypto trend at double size

Parent: `crypto_trend` (source: Zarattini, Pagani, Barbon 2025, SFI paper 25-80).

- **Why the parent fell short (record).** 1.57 in development, 0.54 locked (0.79 needed); at double cost 0.36
  against 0.44 for holding. It held 21% of the sleeve against 49%, earned 11.2% against 13.5%, turnover doubled to
  8.5 a year, and the 5-day channel went from 0.27 to -0.37 at double cost.
- **Rule.** As frozen, with three changes: channels 20, 30, 60, 90, 150, 250, 360 only; weight per cell
  min(0.50 / volatility, 1) in place of 0.25; orders only when a state changes and on the first day of a month.
- **Comparison.** The parent; the parent times a constant to the same average exposure; volatility-sized holding
  and plain half-and-half holding at that exposure. The channel choice uses the locked years, so this is a check
  with a forward shadow, not a test.
- **Expectation.** About twice the parent's return and loss (11% and -15%), less cost drag. Correlation with SPY
  0.19: the one engine here that is not the stock market.

## Looked at, not proposed (arithmetic on the records)

`tsy_eom` as a borrowed overlay: 0.5 times IEF for four sessions a month gives 0.5 to 0.8 points a year less 0.24
financing. `multi_premium` at 1.5 times: 5% to 7% becomes about 7% to 9% after financing, still under 60/40.
`sector_rel_high_leaders` and `vix_vrp_spy` have negative alpha (-1.8%, -1.4%); `open_us_orb` loses two thirds to
costs. The reversal on non-US indices: wrong sign on the DAX, and index opens are not tradable prices.

## Ranking

V1, V2, V3, V4, V5. V1 answers the owner's point most directly and is the cheapest to run; V3 is what makes V1
large enough to matter; V4 is groundwork.
