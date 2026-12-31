---
id: reruns_wave3
title: "Reruns on better data, wave 3: seven momentum records on the bought prices, with the companies that vanished, 1999 to 2021"
team: "research center, department momentum, round momentum-r09; on the owner's standing rule of 24 Dec 2026 (docs/WORKPLAN.md), protocol amendment A16"
published_evidence: []
role: alpha
universe: "as in each parent: members of the S&P 500 or of the Nasdaq-100 on the day of the signal"
dataset: "the side reads below; nothing is developed here"
dev_start: 1999-01-04
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "QQQ for the Nasdaq-100 books, SPY for the S&P 500 books; for all: equal weight of the same members, and the top tenth by the past 12 months less the last"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: "as in each parent"
max_tier: C
side_reads:
  - {name: mom_rot_sp500_d2_old, start: 2002-02-01, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as mom_rot_sp500 loads them: [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: mom_rot_sp500_d2_new, start: 1999-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: mom_rot_sp500_d2_cut, start: 2002-02-01, end: 2021-12-31, dataset: "as mom_rot_sp500_d2_new, only member days on which mom_rot_sp500_d2_old has a price of the company"}
  - {name: mom_rot_ndx100_d2_old, start: 2007-04-02, end: 2021-12-31, dataset: "meta/ndx100_membership.csv and the store's stocks as mom_rot_ndx100 loads them: [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: mom_rot_ndx100_d2_new, start: 2007-03-02, end: 2021-12-31, dataset: "meta/ndx100_membership.csv; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: mom_rot_ndx100_d2_cut, start: 2007-04-02, end: 2021-12-31, dataset: "as mom_rot_ndx100_d2_new, only member days on which mom_rot_ndx100_d2_old has a price of the company"}
  - {name: mom_div_d2_old, start: 2005-01-03, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as mom_div loads them: [daily@705ab3f5] [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: mom_div_d2_new, start: 1999-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: mom_div_d2_cut, start: 2005-01-03, end: 2021-12-31, dataset: "as mom_div_d2_new, only member days on which mom_div_d2_old has a price of the company"}
  - {name: ndx_leaders_d2_old, start: 2007-03-02, end: 2021-12-31, dataset: "meta/ndx100_membership.csv and the store's stocks as ndx_leaders loads them: [daily@705ab3f5] [us_stocks_delisted@720612c3] [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: ndx_leaders_d2_new, start: 2007-03-02, end: 2021-12-31, dataset: "meta/ndx100_membership.csv; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: ndx_leaders_d2_cut, start: 2007-03-02, end: 2021-12-31, dataset: "as ndx_leaders_d2_new, only member days on which ndx_leaders_d2_old has a price of the company"}
  - {name: ndx_leaders_sp500_d2_old, start: 2002-02-04, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as ndx_leaders loads them: [daily@705ab3f5] [us_stocks_delisted@720612c3] [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: ndx_leaders_sp500_d2_new, start: 2000-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: ndx_leaders_sp500_d2_cut, start: 2002-02-04, end: 2021-12-31, dataset: "as ndx_leaders_sp500_d2_new, only member days on which ndx_leaders_sp500_d2_old has a price of the company"}
  - {name: sector_rel_resid_mom_d2_old, start: 2001-03-02, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as sector_rel_resid_mom loads them: [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: sector_rel_resid_mom_d2_new, start: 1999-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: sector_rel_resid_mom_d2_cut, start: 2001-03-02, end: 2021-12-31, dataset: "as sector_rel_resid_mom_d2_new, only member days on which sector_rel_resid_mom_d2_old has a price of the company"}
  - {name: sector_rel_high_leaders_d2_old, start: 2001-03-02, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as sector_rel_high_leaders loads them: [daily@705ab3f5]; T-bill [rates@31550498]"}
  - {name: sector_rel_high_leaders_d2_new, start: 1999-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: sector_rel_high_leaders_d2_cut, start: 2001-03-02, end: 2021-12-31, dataset: "as sector_rel_high_leaders_d2_new, only member days on which sector_rel_high_leaders_d2_old has a price of the company"}
  - {name: slope_rank_d2_old, start: 2002-01-03, end: 2021-12-31, dataset: "meta/sp500_membership.csv and the store's stocks as slope_rank loads them: [daily@705ab3f5] [us_stocks_delisted@720612c3] [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: slope_rank_d2_new, start: 1999-02-02, end: 2021-12-31, dataset: "the panel's members; stocks and endings from ext/sharadar [panel meta.json 38930961ddc7]; funds [etf_daily@64f37c8a]; T-bill [rates@31550498]"}
  - {name: slope_rank_d2_cut, start: 2002-01-03, end: 2021-12-31, dataset: "as slope_rank_d2_new, only member days on which slope_rank_d2_old has a price of the company"}
  - {name: compare_sp500_old, start: 2002-02-01, end: 2021-12-31, dataset: "as mom_rot_sp500_d2_old, for the two plain books"}
  - {name: compare_sp500_new, start: 1999-02-02, end: 2021-12-31, dataset: "as mom_rot_sp500_d2_new, for the two plain books"}
  - {name: compare_ndx100_old, start: 2007-04-02, end: 2021-12-31, dataset: "as mom_rot_ndx100_d2_old, for the two plain books"}
  - {name: compare_ndx100_new, start: 2007-03-02, end: 2021-12-31, dataset: "as mom_rot_ndx100_d2_new, for the two plain books"}
falsified_if:
  - "for one record: the claim that missing companies flattered it is falsified only if the whole 95% interval of C less C cut on its word span lies above -1.0 point a year"
  - "for the group: the statement that one form of 'strong shares beat the index' stands clearly out is refused if no form meets all five conditions of section 5, second question; this does not show that nothing is left"
---
# reruns_wave3: what were the momentum records worth?

**Draft of 31 December 2026, repaired after the skeptic's attack (`momentum-r09_skeptic_plan.md`). No return of any of these rules on the bought prices has been computed.** Known are counts: who was a member, who has a price, how much of each book is another one (`momentum-r09.md`).

**Question.** Seven momentum records were made on prices that lacked half of the S&P 500 in 2000 and 40 in 100 of the Nasdaq-100 in 2007. Reruns 1 and 2 looked only from 2016 or 2017 on. What do the same rules show with every member in the data? And is anything left of "strong shares beat the index", in which form?

**What this cannot do** (A16). No year is new to the desk, no tier can rise, no word "Passed" can be won. It can lower trust in a record. 2022 and later is read by no path. The paper books are not touched.

## 1. The parents

| Rerun | What the record says of the years before 2016 | Rule, unchanged | Word span | Last rerun began |
|---|---|---|---|---|
| `mom_rot_sp500_d2` | 2005 to 2021: information ratio 0.25 against SPY; ten names in 2006 to 2008, a trend filter in 2009 and 2010 | five best by 6 months less one, inverse volatility, month end | 1 Feb 2002 to 29 Jul 2016 | 1 Aug 2016 |
| `mom_rot_ndx100_d2` | 2010 to 2021: 0.42 against QQQ, **but by a three-month signal in 11 of its 12 test years** | five best by 6 months less one (the paper book), equal weights | 2 Apr 2007 to 29 Jul 2016 | 1 Aug 2016 |
| `mom_div_d2` | 2005 to 2021: Sharpe ratio 0.50, SPY 0.55 | mean of six cells, 30 to 100 names, four lists | 3 Jan 2005 to 1 Feb 2017 | 2 Feb 2017 |
| `ndx_leaders_d2` | 2013 to 2018: 1.06, QQQ 0.98; survivors 2007 to 2012: 0.42, QQQ 0.41 | ten names by own move against QQQ, band 10/25, mean of two forms | 2 Mar 2007 to 1 Feb 2018 | 2 Feb 2018 |
| the same board on S&P 500 members (its second set) | 2002 to 2026: 0.41, SPY 0.49 | the same | 4 Feb 2002 to 2021 | never |
| `sector_rel_resid_mom_d2` | 2013 to 2021: 0.82; 2005 to 2009 weak, flagged as survivors | above the own sector's median by the past year; yearly settings of the record from 2013, the frozen ones before | 2 Mar 2001 to 1 Feb 2017 | 2 Feb 2017 |
| `sector_rel_high_leaders_d2` | 2013 to 2021: 0.75; the same flag | near the 52-week high within the sector | 2 Mar 2001 to 3 Jan 2017 | 4 Jan 2017 |
| `slope_rank_d2` | 2002 to 2018: 0.56, SPY 0.37 | slope times fit over 90 days, sized by range, weekly, index filter | 3 Jan 2002 to 2018 | never |

- The **word span** holds the years the parent's own programs ran on the old data and no rerun has asked. It is longer than the headline of some records, because the settings were chosen on all of it. It begins on the first day on which old and new path both hold shares; a month of cash in the old path would else have moved `sector_rel_resid_mom` by 0.6 points. (`slope_rank` starts in cash on both: its index filter was off until March 2002.)
- **The word belongs to "the rule on the old data of these years", not to the published figure.** Only 25 in 100 of the sector rules' span, 46 of `ndx_leaders`', 68 and 79 of the two rotation books' lie in the published headline years. So d with its interval is also given for those years, in the same sentence as the word.
- The rotation books run at their frozen settings, those of the paper account, as in wave 1. The published headline re-chose them every year to 2021.
- The board on S&P 500 members is no eighth trial: it belongs to `ndx_leaders`.
- **Left out:** `best_stock` (done, `best_stock_d1`), `earn_reaction` (a story of 2019 on), `x_rs_onset_map` and its line (measurements of weeks after a signal, no book), the sector reversal rules (no edge before costs). Not asked by the order, on the same old prices and named for a later wave: `tech_momentum`, `ath_trend`, `trend_factor`, `turnover_continuation`, `same_month_stocks`.

## 2. The paths

| Path | Prices and members |
|---|---|
| A | the record: saved daily paths; for the rotation books the frozen settings through the old simulator with the corrections of the record's commit |
| B | the old data, executed again today by the parent's own loader and rule, to 2021. A stopped series as the parent had it (0% for the rotation and sector books, -30% for the others) |
| **C** | the bought prices: total return, members, endings by reason (`sharadar_reason_v1`) |
| C strict | the same with `sharadar_strict_v1` (doubtful endings at the worst) |
| C cut | C, but only member days on which B had a price of that company |

**Drift first.** `--old` runs A and B alone. Where they differ by more than 1.0 point a year on common days, the cause is found and written down before the bought prices are opened. (Expected for `ndx_leaders`: its saved paths begin anew in 2013 and 2019.)
Then `--new`, once, after the head has released the commit. The program refuses a second start, a part of the reruns alone, and old paths of another plan or code (then `--old` is run again).
**If `--new` dies** before `result.json` is written: the cause is written on the round page, a fault that is not a figure is mended, the head removes the mark in writing and releases the commit anew. Nothing else may change.

## 3. Data rules of path C

1. **Only the bought prices.** Store and bought prices are never mixed in one path. `best_stock_d1` showed that the source alone changes nothing (0.0 points).
2. **A company is a permanent number.** Both classes of a company may be ranked where the parent allows it; `ndx_leaders` and `slope_rank` drop the second classes of the parents' list.
3. **Members of the S&P 500:** additions and removals by their effective day. The quarterly lists only check them (96 of 96 met). So a company that joined in mid-quarter counts from that day, not from the quarter's first. 181 member days of 3 million have no price.
4. **Members of the Nasdaq-100:** the desk's own dated file from February 2007, as the parents read it. A label is matched to the line that carried the symbol on that day, else to the one whose last symbol it is, else by the hand list of the settings file. Two labels have no bought price (Millicom 2007 to 2011, Liberty Latin America, half a year of 2015). Where both sources price a company (1,212 pairs of company and year), returns and symbol agree every time. In the S&P 500 they agree in 7,816 of 7,901 pairs; the other 85 are five companies that merged and whose earlier prices the old store keeps under the successor.
5. **Endings** are booked on the session after the last price by the panel's own function, also for the 17 foreign lines the panel leaves out.
6. **Prices:** `closeadj` for returns and signals; as traded for the 5-dollar floors; dollars traded for the size floors; open, high and low on the scale of `closeadj`. Its three decimals blur a daily return by more than 0.1 point on under 5 in 1,000 member days.
7. **Doubtful days are not masked,** because a jump that comes back is known only a day later. They are counted; see the round page.
8. **Funds and T-bills** (SPY, QQQ, the style funds, the index level) are the parents' own series on all paths. Before May 2000 the style funds do not exist: `mom_div`'s residual then takes the median, as its rule says for short histories, until 36 blocks are there (2003).
9. **Sectors** are the vendor's of today, translated by the settings file; the parent's were a fund list's of today. Old and new agree on 97 of 100 member days. What this changes stands in C cut less B.
10. **Starts.** C begins as early as the data allow (January 1999, Nasdaq-100 March 2007), B when its parent did. Bands and lists carry holdings of earlier months into the word span, other ones in C than in B. This fades within months: 0.0 to 0.6 in 100 of a book over the word span (skeptic, from the weights).

## 4. What is reported

For each path on its word span: return a year, 10,000 became, Sharpe ratio above T-bills, largest loss, all beside the fund. For C on the whole span also against equal weights and against the top tenth, at double cost and with the strict table; every first year to 2021; without the best year against the fund; both halves.
Differences are of the mean daily net return, scaled to a year, with a 95% interval from 10,000 draws of whole calendar months, the same months for both paths (A16): C less B, C strict less B, C less C cut (companies the old source had no price for), C cut less B (source, members' file with companies renamed since, endings, sector labels).
**The two plain books, the same for all,** 5 bp a side, on the days of the rotation books: equal weights of all members, and the top tenth by 12 months less the last (50 of the S&P 500, 10 of the Nasdaq-100). They run on old and new prices, with both tables of endings. With 50 names the top tenth is the sharpest answer to how much missing companies flatter momentum as such.
Then the counts: share of the money in names the old source lacked, endings while held by reason.

## 5. Words, fixed now

**First question, each record: C less B on the word span.** d = points a year, s = change of the Sharpe ratio.

| Word | Condition |
|---|---|
| **flattered** | d at -1.0 or lower, s at -0.05 or lower, the whole interval of d below zero |
| **weaker** | d at -1.0 or lower, s at -0.05 or lower, the interval reaches zero: lower on the full data, within chance |
| **stands** | anything else. If d is +1.0 or higher and s +0.05 or higher, the page adds "higher" |

- The same limits as in waves 1 and 2 (there "unchanged" for "stands"; "flattered" there needed no interval).
- If the strict table gives a worse word, it is named in the same sentence.
- **If B leads its fund in return and Sharpe ratio and C does not, the first sentence about that record says so, whatever the word.**
- **"Weaker" is a weak word: it comes in about 3 of 10 readings even where nothing was lost** (section 6, first column). The page says so beside the first "weaker".
- "Stands" is printed with the chance to have seen a drop of 4 points, from the error of the interval itself, not from section 6. Under 80 in 100 the sentence reads "stands, but a drop of 4 points could have been missed".
- **The cause.** A worse word is laid on the missing companies only if C less C cut is itself -1.0 or lower. Else the sentence is "lower on the new data, for other reasons".

**Second question: is anything left, and in which form?** C on the whole span, ten forms: the eight books of section 1 and the two top tenths.

| Word for a form | Return a year and Sharpe ratio against the fund, and in the same way against equal weights |
|---|---|
| ahead; ahead in one of two; behind | both higher; one; none |

**A form stands out** only if all five hold: ahead of the fund; ahead of equal weights; t of the monthly lead over the fund at least 2.8 (5 in 100 for ten forms together); still ahead in both without its best year; a higher return than the fund in both halves. Else the page says "no form stands out". The form with the highest t of its monthly lead over the fund is named, with "best of ten".
**"No form stands out" does not mean "nothing is left":** the bar is hardly in reach of the narrow books (section 6). The page then gives the leads with their t and says which were ahead.
The forms begin on different days. So the lead over the fund is also given from the first day on which all forms of an index hold shares (S&P 500: 2 February 2000, without 1999; Nasdaq-100: 2 March 2007).
A form that stands out raises no tier. It is told to the owner with the number of forms seen, and that its rule had been chosen on the later part of these years.
All forms hold the same kind of shares in the same years: ten forms are not ten votes.

## 6. What the sample can see

Error of d, estimated before any return: the share of the book that differs (counted from the weights) and the swing of the SAVED old path against its members. Tried like for like on wave 1, where the error is known, this sum was too large by 1.3 to 3.2 times, on `best_stock_d1` 5.3 against 4.0 (skeptic); so the chances are the cautious side.
In 100 cases, "weaker" or "flattered" together (by d alone); in brackets "flattered":

| | Years | Error of d, points a year | true drop 0 | 2 | 4 | 8 |
|---|---|---|---|---|---|---|
| five names, S&P 500 | 14.5 | 5.5 | 43 (2) | 57 (6) | 71 (11) | 90 (31) |
| five names, Nasdaq-100 | 9.3 | 3.8 | 40 (2) | 60 (8) | 79 (18) | 97 (56) |
| `mom_div` | 12.1 | 1.8 | 29 (2) | 71 (19) | 95 (58) | 100 (99) |
| `ndx_leaders` | 10.9 | 2.4 | 34 (2) | 66 (13) | 90 (39) | 100 (92) |
| the same on S&P 500 members | 19.9 | 2.4 | 34 (2) | 66 (13) | 89 (38) | 100 (91) |
| `sector_rel_resid_mom` | 15.9 | 0.9 | 14 (2) | 86 (59) | 100 (99) | 100 (100) |
| `sector_rel_high_leaders` | 15.8 | 1.6 | 27 (2) | 73 (23) | 97 (69) | 100 (100) |
| `slope_rank` | 17.0 | 2.6 | 35 (2) | 65 (12) | 87 (33) | 100 (86) |
| top tenth, S&P 500 | 14.5 | 2.1 | 31 (2) | 69 (16) | 93 (49) | 100 (97) |
| top tenth, Nasdaq-100 | 9.3 | 3.0 | 37 (2) | 63 (10) | 84 (26) | 99 (75) |

**The bar of the second question** (the skeptic, from the saved old paths, four of the five conditions, so the truth is lower):

| | Lead needed for t 2.8, points a year | Chance in 100 to pass at a true lead of 4 | of 6 |
|---|---|---|---|
| five names, S&P 500; Nasdaq-100 | 9.7; 10.9 | 6; 5 | 14; 14 |
| `ndx_leaders`; on S&P 500; `slope_rank` | 7.0; 7.6; 7.2 | 14; 11; 10 | 37; 30; 31 |
| top tenth, S&P 500; Nasdaq-100 | 4.5; 8.2 | 39; 9 | 80; 25 |
| `mom_div`; `sector_rel_high_leaders`; `sector_rel_resid_mom` | 4.1; 4.0; 2.4 | 48; 50; 96 | 90; 91; 100 |

*Prior.* `best_stock_d1` lost 9.9 points with three names; a rough estimate from many names was 4. Expected here: 2 to 4 points for the five-name S&P 500 book, 1 to 3 for the broad ones, less for the Nasdaq-100. "Flattered" 0.4 for each of the S&P 500 books, 0.25 for the Nasdaq-100 ones.

## 7. What follows for other pages

- Paper books `mom_rot_sp500` and `mom_rot_ndx100`: nothing changes; the owner gets the word and the money.
- `multi_premium` (Passed) holds `mom_div` with at most a fifth. Its own rerun is not part of this plan. The page gives the arithmetic: a fifth of d from 2009 on, and says that it is arithmetic.
- Each parent gets a note `<parent>_d2` in its line. `docs/STRATEGIES.md` and the pages of the records name the new figure beside the old.

## 8. Checks before the bought prices are opened

1. Made-up market where nothing vanishes: C equals B to 1e-9 in every rule and d is zero.
2. Made-up market where names lose 60% a year before they vanish: the top tenth is found "flattered" or "weaker".
3. A planted ending of -55% arrives in full on the session after the last price.
4. No order moves when all days after it are destroyed: every rule on the real panel, weights only (`--probe`).
5. The whole program once on made-up prices under the rules of the side reads (`--check`).
6. Old and new path hold nearly the same share in stocks on the first day of every word span (`counts.py starts`, from the orders).
7. The settings file and this front matter name the same spans and data versions; the run stops if the store holds others, the bought files included.

## 9. Limits

- Not blind. The settings were chosen on parts of these years, with the later ones in view.
- One vendor for the vanished companies; the panel missed one check set beforehand (daily correlation 0.994 with the fund RSP instead of 0.995, traced to the fund's closing price).
- 5 bp a side is too kind before decimal prices (April 2001) and for the weekly rule. Double cost stands beside; the parents' costs decide (A16).
- Membership of the Nasdaq-100 comes from one public list; no year before 2007.
- Sectors are today's on both sides.
- Largest risk of misreading: 1999 and early 2000 are in the whole span of the S&P 500 books. The page prints every first year.

**Trials.** One in the line of each parent (seven). Register rows, all `robustness`: 134 in the rehearsal, cap 170. Settings `config/research/reruns_wave3.yaml`, code `scripts/nl/tests_reruns_wave3/`. Daily series and holdings stay in `ext/sharadar/results/reruns_wave3/`; the repository gets statistics.
