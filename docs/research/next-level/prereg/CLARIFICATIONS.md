# Clarifications of frozen texts

The files are frozen byte for byte. Where a team found a gap, the ruling stands here with its time and with what had been seen.
A clarification fills a gap; it never replaces a rule.

## C1, 22 Dec 2026, 02:29, team T1, nothing computed or seen

**tsy_eom**
1. Replication statistic (falsifier 1 and criterion 6) is **net** of 1 x SpreadCost + PerBlock per side; gross is shown beside it, also net without CH10
   as information only (its configured spread is unusually wide).
2. A market-month is also skipped when the file's last row lies more than 5 calendar days before the calendar month end (data hole; CAD10 June 2023, CH10 November 2021).
3. Bund, BTP and OAT are dropped: no replication entry. The GSW curve is not used.
4. Criterion 3, diversifier route: base is SPY/T-bill with the inverse-volatility rule. Paper books and core book are reported, not gated.

**muni_cef_january**

5. Falsifiers 1 and 2: per January the compounded net return above the T-bill over the union of the windows (from S of the `fifth_last` cells to tau(January)) of the average of the
   four hedged cells; plain t over the Januaries; same statistic for the locked Januaries.
6. Falsifier 3 uses the January-window t of the hedged cells over all Januaries of the set; criterion 6 stays as the bench computes it on the full grid average. Both are shown. If they disagree, the
   stricter one decides the tier.
7. The dataset can be replaced only by a dated amendment of the main session.

## C2, 22 Dec 2026, 02:34, team T2, nothing computed or seen

**rb_core**
1. n = 756: per asset the standard deviation of the last min(756, available) own returns, at least 252.
2. Benchmarks and the "without gold" versions run on all periods as registered extras, labelled "extra, no evidence"; they count as own trials when run in development.
3. The falsifier is read strictly: the excess Sharpe must be above 60/40 in **both** replication sets, else falsified. Both readings are shown.
4. The UK set uses the reference calendar of the README (SP500 file).
5. Mixed costs (5 bp for the market, ticks for futures) through a small own simulation, checked against the bench engines on synthetic data.

**xa_trend**

6. Falsifier 2 strictly: the point gain must be positive in development **and** in the first futures set. "SPY" there is the SP500 future's excess return.
7. Weekend dates leave the futures reference calendar; a move on such a date is booked on the next session.
8. Tranches begin on the first fill day with 8 available markets, results count from dev_start. A class without an available market has budget 0. Breakout windows include today, ties count, if both
   conditions hold on one day the state is 0.
9. Rolls that cannot be linked: return 0 that day in the signal, position held, all listed in the result.

## C3, 22 Dec 2026, 02:34, muni_cef_january, dataset (amendment of the main session, nothing computed or seen)

Team 1B's interim check: 71 funds and MUB have no missing sessions, duplicates or splits; adjusted closes carry the distributions with two exceptions that matter: the source lacks five monthly
distributions of BMN and of NDMO (Sept 2025 to Jan 2026), of which one each falls into the locked January 2026. The dataset is therefore the store **plus a documented overlay with these verified
distributions** (team 1B writes it to `ext/muni_cef`, with source per entry). Price returns used by `ytd_losers` are unchanged. The store starts on 3 Jan 2000: Januaries for which the frozen rule has no
eligible fund or no base price are absent, not repaired. The single-state set has only 1 to 5 eligible funds in most years before 2012: shown with the number of funds; a January counts from 3 eligible funds on.

## C4, 22 Dec 2026, team T4, nothing computed or seen

**ind_trend**
1. Both falsifiers strictly: the grid average must beat B1, and B2, in development **and** in the country set. `us_1946_1999` counts for criterion 6 only and is shown.
2. Self-computed drift (also `crypto_trend`): a row dated d fills at the close of d+1; its weights drift with returns from d+2 on; T-bill income and costs ignored.
3. "All others at their drifted weight" literally: the row carries the drifted weights at the signal close, the one-day difference is traded and costed.
4. One state change a day; entry again from the next day. A state exists from n+1 (m+1) closes; the EMA starts at the first close the panel shows.
5. An industry-day without a return: position held, level carried, does not count towards the 260.
6. Country set: last known close on SPY sessions from 29 Jan 1993; a closed market returns 0 plus the dividend allowance; 260 counts sessions after an index's first close; B2 = equal-weight mean of the countries with a
   return that session.
7. Criterion 3: benchmark B1 over the same cells; diversifier base SPY/T-bill with inverse volatility.
8. Criterion 8 is "not shown" for the published portfolios. Only if 2, 5, 7 and (3 or 6) hold may the ETF form be registered separately, with my ruling.

**xs_premia**

9. Gate: monthly 0.5 VAL^AA + 0.5 MOM^AA, 2013-01 to 2018-12, no T-bill subtracted, mean / sd x sqrt(12); strictly below 0.2 stops the candidate (Tier C).

**crypto_trend**

10. `old_coins`: 1/8 per coin, fixed; not yet listed or already delisted = cash. `btc_before_the_paper`: BTC at 0.5.
11. Falsifier 1 strictly: above the volatility-sized holding in **both** replication sets. Falsifier 2: point difference of the grid averages in development above zero, interval shown.
12. Calendar of all days; a day without a trade carries the last close, return 0, and no order fills on it.
13. The dataset named in the file governs: ETH takes part from its first Bitstamp day plus the warm-up, even if that is later than the text assumed. No splicing of sources.

## C5, 22 Dec 2026, team T3, nothing computed or seen

**mom_div** (1, 2, 9 and 13 also for `loser_eom`)
1. Wrong-company ranges leave through `clean_members_on`. The single broken spin-off days (DHR, XRX, EXPE, VTR, JCI, DD, ETN, DLX, CNP) take the verified return of `config/price_corrections.yaml`,
   commit 08bae81, as a frozen copy; the same prices for strategy, five-name book and benchmark. A result without these corrections is shown once as a check.
2. Dollar volume = adjusted close x volume; raw close = `close_raw`; a signal needs a close at F-1 and at every point it reads.
3. Percentile = average rank / eligible names. A held name that is no longer eligible is sold when its tranche is renewed; a delisted one is cash until then.
4. Equal-weight benchmark: same fill days, lag 1, all eligible names, no costs. Criterion 3 takes the lower alpha t of the two benchmarks.
5. Five-name book: its live rule at lag 1, 5 bp, clean members, no extra filters. Falsifier 2 strictly: better in development **and** in the locked period.
6. Falsifier 3: mean of the residual cells against mean of the raw cells in both periods; the headline stays all six cells.
7. French months are stamped with their last weekday; the first month of a set is lost to the weights.
8. Criterion 8 on the average book of all six cells; the n = 30 cells beside it.

**loser_eom**

9. tau from the planned NYSE calendar (Sandy ignored); published sets: last date of the month in the file.
10. Weights at entry over names eligible at S that have a close at F-1.
11. Falsifier 3 gross, losers minus SPY, mean of the four cells, window against the other sessions of the month, point estimate with t.
12. JKP set: per country on window days the factor minus its mean on the month's other days, 0 elsewhere, equal mean over counting countries, Newey-West t. US set with market minus D1.
13. Delisting return 0% for shorts is the headline, -30% beside it.

**eq_composite**

14. Return series composite minus market minus monthly cost, basis "excess"; within a group monthly averages, `quarterly` lets only group weights drift.
15. Criterion 3 and falsifier 1: alpha against each of the two markets, the lower t counts; both halves shown.
16. OSAP signs and return basis are checked on months before 2006 only.
17. The bench tier is C by construction (published sorts, lag 0). The output is whether the three falsifiers justify a pre-registration of stage 2.

## C6, 22 Dec 2026, team T5, nothing computed or seen (only calendars, bar times, coverage, price levels)

Data facts: Xetra closes at 14:00 on the last trading day of a year while the CFD bars run to 17:29 (a 17:10 cutoff there would be look-ahead); NYSE early closes checked against
the exchange's notices, minute data only through `store.read_intraday_1min`; the minute store ends 2026-12-11, so the locked period of `index_reversal_live` ends there.

**index_reversal_live**
1. `one_day`: entry condition = IBS below entry alone; the VIX filter applies to entries from flat only.
2. VIX(t-1) strictly above the median of the 252 closes ending at t-1, SPY sessions.
3. An order in one ETF writes the full target book.
4. Benchmark 50/50 SPY and QQQ; criterion 3 takes the lower alpha t of this blend and of SPY.
5. Falsifiers 2 (net Sharpe above its own lag-1 form) and 3 (alpha at double cost) strictly in development **and** locked period; paired interval shown.
6. Weight 1/N per instrument; DAX 1.0.
7. `mid_and_small_caps_lag1` runs at 2 bp as frozen and counts only if it also passes at the protocol's 5 bp.
8. DAX shortened days: cutoff 13:40, fill at the bar ending 14:00; last bar to last bar; 20-day volatility from official closes through t-1 against the median of its last 252 values.
9. 2014-07-31 and 2024-12-17: no order, position held. 2014-08-01: not a session.
10. DAX cash rate: German call money of the previous month (FRED IRSTCI01DEM156N; if it cannot be fetched, EONIA/ESTR of the ECB).
11. DAX: criterion 6 needs t >= 1.5 on **both** the net excess minus mean exposure x index excess and the bench's plain excess; the stricter decides. Lag-1 form beside it.
12. The placebo 1972-1998 is dropped (no replication entry).

**stockbond_flow**

13. tau from the planned NYSE calendar; futures: last common weekday of the month.
14. Target 0 is an order only if something is held; band and drift on the SPY leg.
15. Futures: weekdays common to both files; moves on dropped dates booked on the next common date; unlinkable rolls as in C2.9.
16. No position before 252 stock-minus-bond returns; the period stays as frozen, the figure from the first fill beside it.
17. Multiplier after clipping, no further cap; the 0.05 band on the scaled position.
18. Pooled replication: equal average of the started countries' three-cell averages, Newey-West t.
19. Falsifiers on net returns; rev5 gross, SPY minus IEF.
20. The placebo 1983-1997 is dropped.
21. No interest on short proceeds; its size is stated.

## C7, 22 Dec 2026, team T4, `xs_premia`; seen so far: only the gate (gross Sharpe 0.45, interval -0.27 to 1.24, threshold 0.2, passed; no evidence for any criterion)

1. Ranks per signal over the members that have it, ties averaged; fewer than 2 = signal missing; a name without any signal is out of the bucket that day.
2. k = sum(z/s) / sum(1/s).
3. `blend`: mean of the three ranks, ranked again.
4. A bucket needs 3 members with a z, else no weight and the others share the book.
5. Bucket volatility from the sample covariance of the last 252 returns through F-1; scaling per tranche; the mean of the four tranches is not scaled up, gross may be below 1.
6. Tranches on sessions 1, 6, 11, 16; the first fill day with 8 instruments sets all four; results from dev_start.
7. "TR(F-22)" = close of session F-22; `sd_n` = last n returns through F-1.
8. Yahoo `close` and its `dividend` column as they are; capital gains cannot be separated, stated as a limit.
9. Futures: the same 8 cells; `without_yield` leaves bonds with momentum only.
10. Calendar of the SP500 file without weekends, moves on other dates booked on the next session, rolls as in C2.9.
11. Tick costs, rf = 0, cash zero, fractional contracts, 0.5/0.5 as target notional; value signal on the chained excess-return index, equity bucket only.
12. **Corrected by the main session:** the period stays as frozen (from 1990-01-02, flat first stretch included), as in C6.16; the figure from the first fill is shown beside it.
13. Alpha against SPY; other factors reported; the locked factor regression ends with the French data.
14. The gate's row stays in the own-trial count; the grid-only figure is shown beside it.

## C8, 22 Dec 2026, team T1, `tsy_eom`, no return computed or seen (file dates only)

1. Weekend rows (JGB 22 months, CAD10 3 months) are not sessions, as in C2.7, C6.15 and C7.10: the variant without them decides, moves booked on the next session; the literal reading is shown as information.
2. A market-month whose true tau lies after the end of the set is skipped (JGB, March 2024).
3. October 2012: the planned NYSE calendar counts, as in C5.9 and C6.13. Realised sessions would use the storm closure before it was known. An order planned for a closed day fills at the next open session's close;
   if that is tau itself, that cell does not trade that month.

## C9, 22 Dec 2026, team T1, `muni_cef_january`, replication sets, nothing read (counts from prices and volumes at the entry, not from returns)

A January that does not count is not traded in that set (T-bills in the daily path) and is absent from the January statistics; it is listed with its number of funds. State set: January 2008, 2011 and
2013 (2 eligible funds each), 16 of 19 remain. National set before MUB: January 2001 (only one of four cells could trade), 6 of 7 remain.

**Correction to C9, 22 Dec 2026, nothing read.** Team T1 had misread the table (it is indexed by December). The rule is unchanged: a January counts from 3 eligible funds on, decided at the earlier entry and derived by the
code, not from a list. In the state set January **2010 and 2012** do not count (2 funds each) and **17 of 19** remain; January 2008, 2011 and 2013 do count. National set unchanged.

## C10, 22 Dec 2026, team T4, `crypto_trend`, no real price loaded by the team

1. `data/crypto.md` is accepted. BTC and ETH from Bitstamp as the frozen file says (ETH from 2017-08-16), old coins from Kraken, no splicing.
2. EOS starts on **2018-02-16**: Kraken has no trade from 2017-08-22 to 2018-02-15, and the +664% "return" across the hole is an artefact. It ends on 2025-06-30. Holes of other coins follow C4.12.
3. Benchmark: the literal reading ("state always 1", 90 returns) decides; a registered extra lets each cell's benchmark start together with that cell. Both shown.
4. A coin without a trade on the decision day places no order; delisting return 0% (EOS, swapped 1:1); a row above 100% through drift pays financing and the days are counted; the ETF variant is dropped.
5. Liquidity: old coins were thin before mid-2017 and some later. The result states the share of days on which a 5,000 USD order was above 1% of the day's volume.

**ind_trend:** falsified (falsifier 2, country set). Tier C is final; no ETF registration. The market-only trend rule that did as well is not promoted after the fact.

## C11, 22 Dec 2026, team T3

**eq_composite**, falsifier 2, nothing from 2006 on seen: falsified if it fails under **either** reading: below half of the development net active return, or below half of the thresholds (0.5% a year and alpha t of 1).

**mom_div and loser_eom, correction of C5.2 (look-ahead in the dollar-volume filter).** Adjusted close x volume shrinks old dollar volumes by dividends paid later, so the 20M filter used future information (about 47 names
wrongly excluded per fill day in 2004, 32 in 2006, 3 or fewer from 2014). PROTOCOL section 3 forbids that and ranks above a definition in a README. Therefore:
- the **deciding** version uses the dollar volume a trader would have seen: `close_raw` x volume where volume is split-adjusted in the same way (split-only adjusted close x split-adjusted volume);
- the version as first frozen is computed too and shown beside it; the candidate passes a criterion only if **both** versions pass it;
- the same series is used for the weights `dollar_volume` of `loser_eom`; `multi_premium` takes the deciding version of `mom_div`.

What had been seen when this was ruled: development figures of the re-implementer for the frozen `mom_div` version (grid average 0.51, five-name book 0.60, equal weight 0.57). Nothing of the deciding version, nothing locked. The change can move the result
either way and is made because of the leak alone. `muni_cef_january` was checked for the same error by the main session: its eligibility table uses raw closes and is right.

## C12, 22 Dec 2026, 06:02, data correction for `index_reversal_live` (no registry row of this candidate exists, nothing read)

The store's ^VIX close of 2026-02-06 is wrong: 20.37 against 17.76 in FRED VIXCLS (checked by team 1B and by the main session; the days around it agree). That one value is replaced by FRED's 17.76, for every test that reads the series. On ten other days since 2000 the
two sources differ by 0.5% to 3.7%; they stay as they are, and the result shows once, as registered robustness, the version that uses FRED throughout. `load_fred()` dates rows by the first usable day: no second lag on top.

## C13, 22 Dec 2026, team T3, `loser_eom`, set `emerging_and_canada`, only counts looked at, no return

"At least 100 stocks" is counted with `n_stocks` of the factor file the pre-registration names (4,075 country-months; the stricter count). The count from JKP's market table (4,396) is computed in the same read and shown as information.

## C14, 22 Dec 2026, team T1, `tsy_eom`, ruled AFTER the replication was read, therefore strictly

The front matter says "falsified if t below 1.5" (net t 1.15), the body "if only the US shows it, Tier B at most". The first counts: falsified, **Tier C**, as `ind_trend`. The mechanical tier of the bench and the sentence are shown next to it. The result without CH10 (t 3.63) and
gross (t 4.18) stays information, as C1 fixed before the read; no other cost for CH10 is tried now. `muni_cef_january`: falsifiers 1 and 2 met, criterion 5 failed, Tier C. Neither is traded.
`multi_premium` keeps both as overlays in its headline, because its roster was frozen before any sleeve was run.

## C15, 22 Dec 2026, sleeves of `multi_premium`, all teams

No team loads locked data a second time to rebuild held weights. The reader of `multi_premium` computes them inside its own single locked read, with the frozen code of each sleeve, and checks that the sleeves' saved net paths come out to 1e-9; a deviation stops the read and is reported. Development weights may be saved by
rerunning identical registered cells on the development panel (no new trial). Each team leaves one documented function `held_weights(panel)` (per cell and grid average) with its frozen code.

## C16, 22 Dec 2026, all teams

A candidate that meets one of its own frozen falsifiers is **Tier C**, whatever the nine criteria give; the mechanical tier is shown next to it. Confirmed for `rb_core` and `xa_trend` (as for `ind_trend`, `tsy_eom`, `muni_cef_january`).
Checked by the main session with own code: `rb_core` (all six cells averaged) and four of the twelve `xa_trend` cells with their static mix, ETF periods; differences of the Sharpe ratio at most 0.02.

## C17, 22 Dec 2026, 06:50, team T6, `multi_premium`; no number of this candidate exists. Known: the verdicts of the finished sleeves

1. First orders fill on 2009-01-02, decided at the close of 2008-12-31. The locked run is the same continuous run, counted 2019-01-02 to 2026-12-11.
2. Band test with c_k and share_k as known after the close of d-1, reset filled at d.
3. Held weights are those of the sleeve's own engine run after the close of t; the order row of a grid average is the mean over its cells (order row where a cell orders, else its held weight); overlay orders write a row; the 1.3 cap is checked on order rows only.
4. K4: UTC days count to the next session on or after them; share resets of K4 cost nothing (literal); beside it 27.5 bp on the change of its share.
5. Costs: front matter plus CRYPTO_SLEEVE 0 and the 49 municipal funds at 15 bp, now also in `terms.yaml` (the text already said so; frozen anew with this reason).
6. Benchmarks: 60/40 reset on the first session of each month, 2 and 5 bp; K1 alone = frozen `rb_core` grid average; SPY total return without cost.
7. Falsifier 1 strictly: above `rb_core` alone in development **and** in the locked period, point values, interval shown. Falsifier 2: point value.
8. Criterion 3 needs both bases, SPY/T-bill and 60/40: the lower alpha t at least 2.0, or both paired gains with an interval above zero.
9. Replication: the reader runs the frozen K1 and K2 code through 2006-12-29 inside this read and checks the overlap to 1e-9; K2 absent until it has 252 returns; resets cost nothing (literal), beside it 5 bp.
10. `passed only`: a missing sleeve's budget goes to K1; as K1 itself is Tier C its slot stays in T-bills; missing overlays are dropped; beside it as information the version with K1 as core. If nothing passes the line is T-bills and has no Sharpe.
11. Leave one out (report only): budget to K1; K1 out: absent, surplus in cash; overlays one at a time. "Without gold": K1 = its no_gold book, K2's GLD weight in T-bills.
12. Criterion 8 on the average book of the four cells, whole shares, crypto in fractions; beside it with K3's n = 30 cells; number of orders a month for both and with fractional orders.
13. Sleeve rules for delistings and missing prices apply unchanged; no interest on short proceeds.
14. Comparison with the six paper books, effective number of bets, factor regression: extras, no gate.

## C18, 22 Dec 2026, team T5, `index_reversal_live`, after the reads

The blind re-implementer may run the DAX replication **once** with the code written before anybody read that set. Purpose: arithmetic check only. Conditions: the file's state from before the read is shown (commit or file time against `locked_reads.csv`) and not changed; same frozen configuration; a line in `locked_reads.csv`
with the kind `check`; no new trial; no influence on the tier in either direction. A disagreement above 0.05 in Sharpe or below 0.99 in daily correlation is reported to the main session and not resolved by a rerun.

## C19, 22 Dec 2026, team T3, `mom_div`, residual rank

"A stock without 36 blocks gets the median rank": such names are put at the median and **all** eligible names are ranked together, percentile = average rank / eligible names, as C5.3 already says (reading B, chosen blind by the re-implementer). Used in both volume versions; reading A (rank only names
with a residual, 0.5 for the others) is shown once as information, its earlier runs stay counted as trials. Seen when ruled: development figures of the adjusted-volume version, 0.503 (A) and 0.505 (B), a difference that cannot move a verdict; nothing of the deciding version, nothing locked.

## C20, 22 Dec 2026, team T5, `index_reversal_live`, DAX check run

The run allowed by C18 stopped in its loader (`set_index("date")` on a table that has `date` as index) before any signal, return or statistic. Option (b): the re-implementer changes **only that line**, commits the diff, tests the loader on a made-up file with the real schema, and runs once more, logged as kind `check`.
If it stops again for a purely technical reason before any number, the same applies to that loader line only; any change to signal, timing, cost or statistics code is excluded. The conditions of C18 stay: no trial, no influence on the tier, disagreements are reported and not resolved by a rerun.

## C21, 22 Dec 2026, team T6, `multi_premium`, no number exists

The double-cost path also doubles the 27.5 bp inside the crypto sleeve (stricter than the engine's `net_2x`). Three bench functions are replaced in the team's own code because they deviate from the frozen text (`sleeve_shares` without a start date, `_month_ends` before holidays, `drifted` without interest and costs); the bench is not
edited, the reasons stand in RESULT.md. `passed only` is T-bills alone, since no sleeve reached Tier A or B. The crypto sleeve in the locked read is checked against its saved locked path, which used all history.

## C22, 22 Dec 2026, team T3, `mom_div`, label only, after the read, therefore strictly

Tier C (falsifiers 1 and 2 met, C16). The lower volatility against the five-name book (8.9 points in development, 22.7 in the locked period) is stated as a finding next to the tier, not as a tier: it comes with a lower Sharpe ratio, and holding less of the five-name book lowers volatility too.

## C23, 22 Dec 2026, team T6, `multi_premium`, ruled AFTER the reads, therefore strictly

Protocol section 6, criterion 6 asks for a dataset that nobody in this project had used. The futures and French series of this replication had been read by the tests of `rb_core` and `xa_trend` before, and the frozen text itself calls the set "not independent". Criterion 6 is therefore **not met**; with criterion 3 also missed the tier is **C**.
Shown next to it: the mechanical tier of the bench is B, no falsifier is met. It is the best result of the programme and is described as such, not as a pass. It is not traded.
Checked by the main session with its own weighting code on the saved sleeve paths: Sharpe 1.11 and 0.80 (team 1.09 and 0.78; the check ignores the netting of trades), 60/40 0.99 and 0.64, better than 60/40 in the same three years.

## M1, 22 Dec 2026, 13:00, `tech_momentum` and `risk_layer`, nothing run, no return seen

1. All additions made after the draft (commit 86ebc2d) were read and are accepted.
2. Holes in foreign series: closing at the last price before the hole with return 0 applies to data errors and re-listings. Where the hole is a **failure** (insolvency, old share worthless, as Japan Airlines in 2010), a held position loses **100%** on the first day of the hole. The cases are listed in the result.
3. Dataset `intl_stocks`: accepted with its limits. Protocol section 7 asks for a second source on at least 50 instrument-days; 63 were compared, all German, 59 agree. The four that differ are explained in the sheet before the foreign read. Criterion 6 can count; the result names that Britain, France, Japan and Canada have no second source.
4. Missing names of the FTSE in 2014 and 2015 are accepted as stated.

## M2, 22 Dec 2026, 13:45, `tech_momentum`, nothing run, no return seen

The proposals in `docs/research/technical/AMBIGUITIES.md` (state of commit e673b74) are accepted as written and are part of this ruling, with these changes and additions:

- **Point 1.** X7 stays as coded and is compared with the two `momentum` cells of the grid. **X7b** is added as a registered extra: the crossover without the two momentum filters (n = 20 and 40, stocks ranked by R only to fill the slots, sale only when EMA 20 is below EMA 50 or the stock is no longer eligible). Never headline, counts as trials. The answer to the owner names both.
- **Point 7.** Accepted. The result shows the share of X12's purchases made in funds that traded less than 20M USD a day, because 5 bp may be too cheap for them.
- **Points 13 and 14, replaced.** `holes.csv` decides, one row per hole or early end of a foreign series: class, reason, source. Failure: -100% on the first day. Data error, re-listing, renaming, takeover paid in cash or shares: 0%. **Cause not found: -30%**, the same figure as for US delistings. The list is made without looking at positions or returns, by someone who has not written the rule. The main session approves it before the foreign read; after that it does not change.
- **Point 15.** Accepted. The result gives the member-days per country that are lost this way.
- **Point 16, changed.** B4 abroad costs **2 bp**, as frozen in the benchmark table. A dearer benchmark would help the strategy. 10 bp is shown beside it. B3 abroad pays 10 bp like the strategy, because it trades the same stocks.
- **Number of trials.** All variants, benchmarks and the delisting variant count, about 84 plus X7b. The deflated Sharpe uses the number actually registered.

## M3, 22 Dec 2026, 16:15, `risk_layer`, no figure of a layered book exists

The proposals in `docs/research/technical/AMBIGUITIES_RISK.md` (commit 749f868) are accepted as written and are part of this ruling, with these changes and additions:

- **Point 10, changed.** R8 is the traders' standard ("the books' default"), so it follows the plain text: level(t) = H(t) x (1 - 3 x atr_pct(22) at t), range updated at every close, not frozen at entry, and the level may fall when the range grows. Only R8 changes; the main stop stays frozen as the text says.
- **Point 12.** Accepted. The result shows how much of the added turnover comes from resizing names that had no order of their own, and what it costs a year.
- **Point 26.** A stopped name without a price 21 sessions later (delisted) counts as **not recovered**.
- **Disclosure.** The developer of the layer saw old, published figures of bare books after 2018. No layered figure was involved. Accepted, stated in the result.

## M4, 22 Dec 2026, 16:15, `tech_momentum`, holes and the repeated development run

- **`holes.csv` approved** (28 rows, sha256 starts b1b25ec567185527) and closed. The main session searched the price table itself: every further gap of more than 20 sessions since 2008 lies in a range that is excluded anyway. Only five cases concern a stock that was an index member on the day: BAYN.DE, III.L, VIV.PA (data, 0%), 6103.T (unknown, -30%), 9201.T (failure, -100%).
- **Repeated development run.** Accepted: the bug (rounding noise written as an order) was found by the re-implementation, contradicts the frozen text ("no row on a fill day without an order"), and nothing else changes. The 86 rows stay in the registry, marked invalid; the deflated Sharpe counts the repeated run. The result names the bug and its size.

## M5, 22 Dec 2026, 17:40, `tech_momentum`, after development, before any locked or foreign read

- **Development accepted: falsifier 2 met (against the filtered index -0.13), Tier C (C16) whatever later reads show.** Recomputed by the main session from the saved daily paths with its own code: Sharpe 0.403, B1 0.412, B2 0.483, B3 0.343, B4 0.533 (own signal from SPY closes: 0.530); own bootstrap against the filter -0.46 to 0.19, against plain momentum -0.12 to 0.24, against X1 -0.04 to 0.25. No date after 2018 in the paths.
- **Code frozen at commit 5b84409.** The locked and foreign reads still take place, once, together with those of `risk_layer`: the layer's replication needs this book and B3, and the owner's question on time frames was tied to the foreign set beforehand. They cannot change the tier.
- **X7b** (crossing alone, 0.52) is level with the filtered index (own bootstrap of the difference -0.36 to 0.33). It is not promoted.
- **To be said in the result:** the rule lost 37% in 2008, as much as the index (38%), while the filtered index lost 4%. Trend rules on single stocks did not protect in the crash; the trend of the market did. The ETF version (X12) earned 0.16.
- **Prologis:** stated, not changed.

## Correction of times, 22 Dec 2026 (M rulings)

The clock times written in some headings above were estimates of the main session and partly wrong. The commit times (Berlin) count: M1: commit a67a7a3, 12:50; M2: commit 20e38ec, 14:29; M3: commit ebf5ee9, 15:57; M4: commit ebf5ee9, 15:57; M5: commit ee9cc6d, 16:14. The order is unchanged: every ruling was committed before the run it governs.

## M6, 22 Dec 2026, 17:16, `risk_layer` after development; go for the four reads

- **Development accepted:** falsifier 1 not met (D +0.018, 2008 to 2018), no visible benefit. Recomputed by the main session from the saved daily paths with its own code: all Sharpe ratios, returns and losses of the table agree within rounding; D +0.018, full periods -0.018; R3 +0.067, R4 +0.057, R5 -0.159, R8 -0.248; own bootstrap R5 -0.31 to -0.01, R8 -0.42 to -0.07, R3 0.00 to 0.16.
- **Layer code frozen at commit 34b81ea.** `tech_momentum` stays frozen at 5b84409.
- **Go:** one reader, one session, the four reads once (tech locked, tech foreign, layer locked, layer foreign), after the lead has reviewed the export tested on made-up data. The reader changes no code; an error that stops the run is reported before anything is repeated.
- **R3 (less exposure in turbulent markets alone) and R4 are not promoted, whatever the locked period shows.** Their gain in development comes almost only from 2008 to 2011 (4.7, 1.1, 0.9 and 2.2 points a year on average over the six books, about zero from 2012). R3 could become an idea of its own with its own pre-registration on data not used here.
- **Wording for the result:** "cutting losses sooner cost money here"; not "stops never work".

## M7, 22 Dec 2026, 17:33, `tech_momentum` and `risk_layer`, after the four reads

Accepted: **both Tier C.** Recomputed by the main session from the saved daily paths with its own code: foreign D of the layer -0.049 (own interval -0.19 to 0.08; frozen book +0.006, plain momentum -0.104), locked D -0.038 (R3 +0.007, R4 -0.008, R5 -0.043, R8 -0.084), `tech_momentum` from 2019 0.29, SPY 0.70, equal weight 0.61, plain momentum 0.54, filtered index 0.41, X1 0.47, X7 and X7b 0.30; Nasdaq book with the layer 14.7% instead of 32.6% a year above T-bills.
The layer is not used in any live book. The 10-month filter on the index is not proposed either: ahead of SPY to 2018, clearly behind it from 2019.

## S1, 22 Dec 2026, 16:55, `trend_restart`, nothing run, no return after a signal seen

The proposals in `docs/research/restart/QUESTIONS.md` (commit 41d865c) are accepted and are part of this ruling, with these changes:

- **Q1 and Q2, early stop.** Accepted and widened to all three falsifiers, because any of them means Tier C (C16). This departs from the team rule that a falsified candidate still gets its reads; reason: these are the last unread futures data. The first step also contains X1 and X6, the owner's strong day and the adaptation to single markets.
- **Q7, swing high before the low.** Kept. It is the owner's own example: in oil the high of 2 December lies before the low of 15 December. D is shown separately for signals with the high before and after the low, as a description without a verdict.
- **Q13, the looks of 22 December, corrected.** Source: Yahoo Finance daily closes, dividend adjusted (`USO` from 10 April 2006, `BZ=F` from 30 July 2007, not adjusted for rolls), signal at the close, bought at the next close. Five conditions, not eight: up 1.4 usual days; up 2; up 1.4 after a fall of 10% or more from the 60-day high; the same above the 200-day average; the same below it. Two series: **10 looks** with three horizons each. The 16 rows stay; a later row states the correction. The higher number is used for the trial count.
- **Checked by the main session before the freeze:** 190 signals drawn at random from 48 markets, data cut off on the signal day: all present on that day with the same level, none one day earlier; 983.5 signals per cell in development (team 984); no level at or below zero.

## S2, 22 Dec 2026, `trend_restart`, after development

Accepted: **Tier C, all three falsifiers met, stopped after development (S1).** Checked by the main session with separately written exit, sizing and return code on the tested signals: D = -0.0028 (team -0.003), pattern day 0.0273, other trend day 0.0301; gross Sharpe 0.92 against 1.21 for the plain trend rule (net, team: 0.85 and 1.09); gross alpha -0.3% a year, t -0.6. The trend rule was ahead in each third of the period.
Locked period, both replication sets, the fund side read and X2, X3, X4, X7, X8 stay unread and may serve another idea. No watch list on the site unless the owner asks for one.

## Correction of times, 22 Dec 2026 (S rulings)

The clock times written in some headings above were estimates of the main session and partly wrong. The commit times (Berlin) count: S1: commit 4333c85, 16:12; S2: commit e67d490, 16:35. The order is unchanged: every ruling was committed before the run it governs.
