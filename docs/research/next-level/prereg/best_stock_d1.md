---
id: best_stock_d1
title: "Rerun on better data: best three S&P 500 stocks of the past half year, held half a year, with the companies that disappeared"
team: "research center, department momentum, round momentum-r03; on the owner's standing rule of 24 Dec 2026 (docs/WORKPLAN.md), protocol amendment A16"
published_evidence: []
role: alpha
universe: "members of the S&P 500 on the day of the signal, as of each date"
dataset: "the side reads below; nothing is developed here"
dev_start: 1999-01-04
dev_end: 2021-12-31
locked_start: 2022-01-03
locked_end: 2026-12-11
replication: []
benchmark: "SPY with dividends"
factors: []
headline: grid_average
grid: {}
costs: {bps: 5, borrow_bps: 0, financing_spread: 0.0}
cash: tbill
sizing: "three names at equal weight at the start of each holding time, left alone, always invested, no loan; mean of the six starting months"
lag: 1
ppy: 252
max_tier: C
side_reads:
  - {name: best_stock_d1_old, start: 2001-06-04, end: 2021-12-31, dataset: "S&P 500 members as scripts/research/best_stock/run.py loads them: [daily@705ab3f5] [us_stocks_delisted@720612c3] [us_panel@0d9b2563]; SPY of the store; T-bill [rates@31550498]"}
  - {name: best_stock_d1_new, start: 1999-01-04, end: 2021-12-31, dataset: "ext/sharadar/panel, prices, members and endings [panel meta.json 38930961ddc7]; SPY from ext/sharadar/clean/funds.parquet; T-bill [rates@31550498]"}
  - {name: best_stock_d1_cut, start: 2001-06-04, end: 2021-12-31, dataset: "as best_stock_d1_new, only the member months the old source could rank"}
falsified_if:
  - "the claim that the figure of June 2001 to 2014 was flattered is falsified only if the whole 95% interval of d (section 5) lies above -1.0 point a year"
  - "the lead over SPY, and with it the word Passed, is refuted only by the two spans that decide P4 (June 2001 to 2021) and P5 (January 1999 to May 2001); every other span is description and refutes nothing"
---
# best_stock_d1: the same rule, with the companies that disappeared

**Plan of 29 December 2026, repaired after the skeptic's attack (`momentum-r03_skeptic_plan.md`). No return of the rule has been computed on the new data, by nobody.** Known are counts: which names are picked, which had no price before (`momentum-r03_count_rerun.md`).

**Question.** From June 2001 to 2014 the rule earned 12.2% a year on prices that lacked half of the index at first and a fifth at the end. Is that figure still there when every member has a price?

**What this cannot do.** It is no new test (A16): the setting was picked among 100 cells after all had been seen. It can lower the trust in the record. It cannot raise a tier, and it cannot make a new pass. The years from 2022 are not read. The owner's depot is not touched.

## 1. The rule, unchanged

From `config/research/best_stock.yaml` (`three_half_year`) and `run.py`, whose functions `Market`, `past`, `book` and `mean_book` are imported, not rewritten:
at the last close of a month rank the members of that day by total return over the past six months; a line needs a price at both ends. Buy the best three at equal weight at the next close (lag 1), hold six months untouched, choose anew. 5 bp a side on what is traded. Six starting months.

| Form | What | Role |
|---|---|---|
| **Record** | `mean_book`: mean of the daily returns of the six starts, equal money each day | **decides everything below;** the 12.2% and conditions P2 to P4 come from it |
| Depot | six parts of the money, one renewed each month, each left alone, the whole part sold and bought anew (twice 5 bp), as `quantdesk/desk_account/engine.py` | beside it, no word hangs on it |

## 2. The paths

| Path | Prices and members |
|---|---|
| **A** | the printed figures, read from `results/best_stock/RESULT.md` and the record |
| **B** | the old loader, executed again today, untouched. **B must repeat A** (12.2%, -71%, 0.47) within 0.1 point a year, 0.5 point of largest loss, 0.005 of Sharpe ratio; if not, the cause is found and stated before C is opened (first suspect: B is loaded to 2021, the record was loaded to 2026, and doubled lines are searched over the loaded years) |
| **B mended** | B with the seven false days of `mo_narrow_or_wide` set right (splits and spin-offs read as falls, list in `config/research/mo_narrow_or_wide.yaml`) |
| **C** | the panel: total return, members, endings. Everything else as B |
| C cut | C, but only members that B could rank at that month end, matched by equal daily returns (`r03_count_rerun.py`); the member table is masked at month ends only |

- **C less B mended = d: was the figure flattered? This decides the word of section 5.** A corrected fault belongs to the old side (A16, point 5, and `reruns_wave1`). It matters: the false halving of Cabot Oil in January 2012 makes the printed 12.2% too low by about 1.0 point a year (from the printed figures of r01), as much as the whole threshold.
  Judged against the untouched path, a flattery of one point would have read "unchanged".
- **C less B, untouched:** how far the printed 12.2% was off, all causes together. Printed beside d.
- **C less C cut: the missing companies alone.** Same source, same rule, only the names differ. Description, error as large as that of d.
- C cut less B mended: what source and endings do. Description, error about 0.5 point.

## 3. Data rules of path C, where the frozen rule is silent (count note, "open points")

1. **Lines, not companies:** both classes of one company may be picked, as before. Units are no members (count: none).
2. **Taken over while held:** the holder gets what the deal paid (`ends.parquet`, `sharadar_reason_v1`), and the money lies idle without interest to the end of the six months, as in the old code. 55 of 849 picks. Where the payment is missing (one pick, 2015) the last price stands.
3. **Other endings and moves over the counter** did not occur among the picks. Should C cut hold one: the table's loss; over the counter the price goes on and is sold on the planned day; then, and only then, `sharadar_strict_v1` and `last_price` are run beside it.
4. **Keys.** Line numbers are text in prices, members and loss table. `Market` books 0% without a word when a key does not match (shown by the skeptic).
5. **Doubtful days.** No pick has a mark in its window, on the signal or on the fill day, so no filter is used. If one appears, the run stops.
6. **Holes:** returns are taken over the hole, the last price is carried forward.
7. **Ties:** the sort of the old code (stable; order of permanent numbers).
8. **SPY** is the bought series for C, the store's for B; the difference between the two is printed.

## 4. Spans and figures

| Span (record form) | Paths | For |
|---|---|---|
| **June 2001 to 2014** | A, B, B mended, C, C cut | **the word: the span of the 12.2%** |
| **June 2001 to 2021** | the same | P2 and P4: the development years of the record |
| **January 1999 to May 2001** | C | P5: years nobody has read for this rule |
| 1999 to 2015 | C | the head's span: the whole time in which the old source lacked names |
| 2015 to 2021 | all | comparison |

C is called with first day 1998-08-01, so that the six starts are the signals of July to December 1998 and all run from the second session of January 1999; the code asserts the first day of every span. On a common span every path is cut to the same days.

For each path and span: return a year, 10,000 became, Sharpe ratio above T-bills, largest loss, alpha and beta, all beside SPY; at 5 and 10 bp a side (5 bp decides everywhere, A16: costs unchanged); and for C also at the half spread the scout's note gives for large shares (40 bp a side to March 2001, 18 to 2005, 8 to 2015, 7 after: an interpolation, no measurement). If the dearer line turns the sign of a lead over SPY, that becomes a weak point.
Then: every calendar year; **every first year from 1999 to 2017, each to 2021, also without its best year;** each of the six starts alone; C without the one name that helped most; the depot form; how many names, how many bought out while held.

Alpha and Sharpe ratio are the record's (daily returns, as in `history/.../best_stock/summary.json`), not those of `figures()`.
Differences: compound returns a year; 95% interval (percentiles) from 10,000 draws of whole calendar months, the same months for both paths (A16), seed 29. On made-up markets its error is right (4.19 against a true 4.24). Blocks of six months stand beside it and decide nothing.
C over SPY: mean monthly lead with t (Newey-West, 12), as in the record.

## 5. Words, fixed now

d = return a year of C less that of B mended, record form, 5 bp, June 2001 to 2014, unrounded.

| Word | Condition |
|---|---|
| **flattered** | d is -1.0 or lower and the whole 95% interval lies below zero |
| **lower, not separable from chance** | d is -1.0 or lower, the interval reaches zero or above |
| **no sign of flattery** | d lies between -1.0 and +1.0 |
| **higher, not separable from chance** | d is +1.0 or higher, the interval reaches zero or below |
| **understated** | d is +1.0 or higher and the whole interval lies above zero |

*Why 1.0 point:* as in `reruns_wave1`; over 13 years it is about an eighth of the final money. Here the question is the figure of 12.2% itself, so the return decides and the Sharpe ratio stands beside it.

**What the sample can see** (scatter taken from the half years BEFORE each pick, no later return used):

The books differ in 46% of what they hold; their difference swings 15.6% a year, an error of 4.2 points a year (5.3 with the desk's factor of 1.25). In 100 cases (first figure 4.2, second 5.3):

| True d | 0 | -1 | -2 | -3 | -4 |
|---|---|---|---|---|---|
| d is -1.0 or lower | 41; 43 | 50; 50 | 59; 57 | 68; 65 | 76; 71 |
| "flattered" | 2; 2 | 4; 4 | 7; 6 | 11; 8 | 15; 11 |

An earlier judgement on record puts the flattery at 1 to 4 points. The error of C cut less B is only 0.5 point, so what the price source does can be told apart from what the missing names do.

**So the word "flattered" is nearly out of reach; "lower, not separable from chance" comes in 41 of 100 cases even if nothing was flattered, and "no sign of flattery" or better in 41 of 100 when 2 points were.** The text must say so beside the word. What the rerun settles is the figure, not the cause: whoever quotes the rule from now on quotes C.

## 6. What would change "Passed" (`config/passed.yaml`, A17)

All at 5 bp, record form, unrounded.

| | On the new data | Result |
|---|---|---|
| P1 rule with a reason | nothing | stays |
| P2 earned before and after, later Sharpe ratio at least half | C, June 2001 to 2021, replaces the old development figure (0.56). The later figure stays the recorded 0.84, from the old source, which prices 99% of the members then | missed if C's Sharpe ratio is zero or less (above 1.67 it would fail too; not expected) |
| P3 later years strong enough | not read here | stays |
| **P4 beat SPY in both** | C, June 2001 to 2021: alpha above zero **and** Sharpe ratio not below SPY's. Later years as recorded | **missed if either fails** |
| **P5 further data of the same market** | C on January 1999 to May 2001 (reading b below) | **missed if its Sharpe ratio above T-bills is zero or less, or below SPY's** |
| P6 no open error, no refuting condition met | recomputed by a second person: return a year within 0.1 point, daily correlation 0.999 or more. A gap is first traced to its cause; only an unresolved error is a miss | the words of section 5 refute nothing: "flattered" changes the figures and becomes a weak point |

**P5 is judged by reading (b): word of the head, 29 December 2026, before any return.** Until now it said that the desk holds no further data of this market. Now it does.

| Reading | For | Against |
|---|---|---|
| (a) 1999 to 2015 as one set | "another source"; the head's order names these years; 17 years | 175 of its 204 months are already in P4. The only new years could no longer fail by themselves: in 28 of 100 cases a truly better rule misses (b) and meets (a) |
| **(b) January 1999 to May 2001 alone** | "**every** further set of data: other years". `coin_neutral` was judged on 33 earlier months alone, `ndx_gold_mix` on the years before its record alone | 29 months decide little |

**(b) is taken, because A17 says "every further set of data" and names other years first; it was applied so to `coin_neutral`. No least length is brought in for one strategy.** The first draft had proposed (a). (a) would spare the rule a miss that others had to risk. The price of the letter, in 100 cases (made-up months, swings and correlation of the count note; what is known of 2001 to 2014 is left out, so the true odds are somewhat kinder):

| True Sharpe ratio, rule and SPY | P4 met | (a) met | (b) met | word kept under P4 and (a) | **word kept under P4 and (b)** |
|---|---|---|---|---|---|
| 0.50 and 0.40, truly better | 72 | 69 | 49 | 61 | **36** |
| 0.45 and 0.45, equal | 50 | 49 | 43 | 38 | **22** |
| 0.35 and 0.45, truly worse | 28 | 29 | 36 | 19 | **10** |

So the rule is more likely than not to lose the word even if it is good. That is what A17 asks; if 29 months are held to be too short, the clean way is a least length in A17 for all strategies, decided by the owner before C is opened (36 months would take away the set of `coin_neutral` too). Not a kinder reading for this rule.

**Outcomes that could be argued about, settled now**

| Case | Then |
|---|---|
| P4 met, P5 missed | moves to `not_passed`, missed P5. The page says on how few months |
| P5 met, SPY ahead in 1999 to 2015 or in 2015 to 2021 | stays, weak point by its own sentence |
| "flattered", P2 to P5 met | stays, new figures, weak point |
| "no sign of flattery", P4 missed | moves; the first sentence says that the figure held and the rule fell behind SPY |

**The record.** `tests/test_passed.py` compares every entry with the figures of its record, so an entry with P4 missed is refused while the old record stands. For both outcomes alike: the record `best_stock` is written anew by `scripts/research_record.py` with C as development years and the old later years, the old figures named in its field `correction`. A move out of `passed` is the head's step, and the owner is told, since a depot runs.
The weak points are renewed in every case ("Many companies that left the index before 2016 have no price" goes; the largest loss is that of C).

## 7. Checks before C is opened

1. Path C's own loader (returns to levels, text keys, member table, loss table) fed with a made-up market equals B's code on the same market to 1e-9; a planted ending of -55% is booked in full.
2. The 54 known payments among the picks are booked to the figure of `ends.parquet`.
3. 1,000 made-up markets without order, swings as counted: d on average within 0.5 point of zero; share of -1.0 or lower and share of "flattered" within 4 in 100 of the table in section 5.
4. 400 made-up markets with -30 points a year planted on the names B lacks: "flattered" in at least 60 (the skeptic found 70).
5. No choice of month t changes when all days after t are destroyed.
6. The picks are those of the count (849 of 849), the panel's hash is the one above, the first day of every span is right; else stop.
7. The whole path once with made-up prices to the finished tables.

Then B and B mended, compared with A, reported to the lead. Then C, once.

## 8. Limits

- The front matter must name a locked period; this file does not open it. The code refuses any day after 31 December 2021.
- Not blind: all years but 1999 to May 2001 are known for this rule on the old data, and the market of those years is known to everyone. The setting was the best of its row.
- Three names. One takeover or one crash moves a year.
- Members come from one vendor. Against the desk's own list no pick differs by membership.
- 5 bp a side is too kind before 2001: the dearer line costs about 1.4 points a year more to March 2001.
- The panel missed one check fixed beforehand: daily correlation 0.994 with the fund RSP instead of 0.995. The cause is the fund's closing price; the panel agrees at 0.9999 with the desk's other prices.

**Trials.** One trial in the line of `best_stock` (A16). Register rows, all `robustness`, every cut counted as it is, first years included: at most 130. Settings: `config/research/best_stock_d1.yaml`; code: `scripts/research/best_stock/rerun_d1.py`; daily series stay in `ext/sharadar/`, the repository gets statistics only.
