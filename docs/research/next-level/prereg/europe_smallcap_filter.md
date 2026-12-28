---
id: europe_smallcap_filter
title: "One read of a real European small-company fund behind three market filters, January 2022 to November 2026: did the insurance work at a bearable price?"
team: "agent europe_smallcap_filter (development, plan and code), on the owner's order of 28 Dec 2026"
published_evidence:
  - "Goulding, Harvey, Mazzoleni, momentum turning points: the source of the present filter's two conditions. FOR smaller losses. Known to the desk from memory (areas/portfolio.md)"
  - "Page 1954, sequential change detection (memory); Siegmund's limit. The origin of the second form. No evidence about European funds"
  - "Clare and others, trend following in national markets, 1995 to May 2013. FOR smaller losses, as cited in areas/portfolio.md"
role: alpha
universe: "one fund: Xtrackers MSCI Europe Small Cap (LU0322253906), Xetra line, in euro"
dataset: "ext/eu_funds: Yahoo daily closes of European funds through the desk's provider (XXSC.DE fund, XMEU.DE signal, XEON.DE cash)"
dev_start: 2008-01-18
dev_end: 2021-12-31
locked_start: 2022-01-01
locked_end: 2026-11-30
replication: []
benchmark: "the same fund held all the time"
factors: []
headline: grid_average
grid: {}
costs: {bps: 25, borrow_bps: 0, financing_spread: 0.025}
cash: tbill
sizing: "the whole book in the fund or in a euro overnight fund; present filter in quarters, page_hinkley and kalman all at once; never above 1"
lag: 1
max_tier: C
falsified_if:
  - "primary claim, present filter: AGAINST if its largest loss is above nine tenths of the held fund's or its growth is more than 5 points a year behind"
  - "primary claim: NOT SHOWN if neither PASS (largest loss at most two thirds of the held fund's and growth at most 2.5 points a year behind) nor AGAINST holds"
  - "the second claim (page_hinkley) and the third (kalman) have the same bounds and their own readings; they cannot change the verdict"
  - "a PASS with less than 60% of the years invested reads PASSED BY HOLDING LESS unless the form is also better than the same average share held"
---
# europe_smallcap_filter: one read, a primary claim and two more

**Status.** Written 28 December 2026, before any price after 2021 of these funds was fetched. Amended the same night, before the freeze and with nothing after 2021 fetched, on the owner's words and
the lead's rulings (section 4). Waits for the lead's commit and freeze.

**The owner's orders** (translated). First: "Yes, please also use a real test on the locked data for this, that sounds promising. And use the market filter as it is in its
present form but also in a slightly changed one, maybe something can still be optimised here." Then, the same night: "I find the market filter nonsense too: 'when the index is negative
over 12 months and 1 month': corrections, even ones like Corona, have as a rule not lasted 12 months. One needs a filter on shorter time units here, such as, on a daily basis, short EMAs
breaking longer-running ones. That would be clearly earlier than waiting until the index is negative over 12 months."

Then: the averages were "only an example"; he asked for the best tools of the literature, and gave his measure: "I also do not want to go out of the market at every small setback. It should be a good balance. Of course one always gives
something away on re-entering, because one never finds the perfect entry afterwards, but perhaps one finds a filter that keeps one out of the largest crashes."

**Plainly.** Does a market filter protect a fund of smaller European companies from a large part of its worst fall, without giving up too much growth? Three filters are asked once, on five years nobody
has looked at in this fund. The first decides the verdict because it was ordered first and fixed long ago. The second is what the desk's toolkit rule chose. The third was named with hindsight. Four more are described beside them.

**What to expect, plainly.** In the development years 2010 to 2021 the first and the third would have been read AGAINST and the second NOT SHOWN. A pass here would be good news against the recent record.

## 1. Data

| Role | Fund, ISIN, line | Used from |
|---|---|---|
| **Fund of the claims** | Xtrackers MSCI Europe Small Cap, LU0322253906, `XXSC.DE` | 18 Jan 2008 |
| **Signal of all filters** | Xtrackers MSCI Europe, LU0274209237, `XMEU.DE`: stand-in for the published European market the area used | 3 Jan 2008 |
| **Money that is out** | Xtrackers II EUR Overnight Rate Swap, LU0290358497, `XEON.DE`, its own return | 3 Jan 2008 |
| Other lines | SPDR MSCI Europe Small Cap IE00BKWQ0M75 (`SMC.PA`), iShares STOXX Europe Small 200 DE000A0D8QZ7 (`EXSE.DE`, distributing), iShares MSCI EMU Small Cap IE00B3VWMM18 (`SXRJ.DE`), iShares Core MSCI Europe IE00B4K48X80 (`EUNK.DE`) | |

- Yahoo closes through the repository's provider, stored only under `ext/eu_funds`. Sheet: `docs/research/next-level/data/eu_funds.md`. The files to 2021 are pinned by SHA-256 in the settings; the run stops if one differs.
- **Repairs, fixed before any filter figure.** (a) `XXSC.DE` and `XMEU.DE` are served in **dollars** to the end of 2008; they are converted at the ECB rate. (b) A price more than 7% off the trailing 21-day median of its ratio to
  a sister fund is dropped (16 in `XXSC.DE`, 1 in `XMEU.DE` to 2021). The same rule runs on the judged years; it uses no later day.
- **The judged years come from one new download at the read.** The run first asks the provider again with the end fixed in 2021 and stops, before the read is logged, if it serves another history.
- Costs: 25 basis points per unit moved (half spread 10 for the small fund, 1 for the money fund, two order fees of 7: assumptions, none measured; EUR 5 on an order of about EUR 7,000). Double: 50. No tax.

## 2. What is blind and what is not

- **Not blind: everything to 2021.** The reconstructed fund with the present filter was read by `europe_momentum`; the real funds and all seven forms were computed for this plan; the trend toolkit read 30 stock markets to 2021, European indices among them.
- **This fund, its index and the size group's own level after 2021: no figure found** in the register, the list of locked reads, the knowledge base or the result folders.
- **Known to the desk about 2022 to 2026, and touching this test:**
  1. `europe_momentum_oos` read the published European portfolios of the second size fifth to October 2026 last night. Its files give only **differences** (winners less their size group: 2022 +3.5, 2023 -5.4, 2024 +4.0, 2025 +3.1, 2026 +4.5 points). **The level or the fall of the size group was not printed or stored.**
  2. `notes/momentum_beyond_megacaps.md`: the MSCI Europe index (large and mid companies, dollars) returned -14.5% in 2022, +4.1% in 2026 to November and 9.8% a year over the last five years.
  3. `turning_point_lev` read **the same two conditions** on SPY to December 2026: in the fall of 2022 they saved nothing (0.1 point worse than constant leverage).
  4. `ind_trend` read 24 national indices, European ones among them, to December 2026 with other trend rules. Only pooled figures for 1995 to 2026 were printed.
- **General knowledge.** Everyone, and the writer of this plan, knows that European shares fell for most of 2022, smaller companies more than large ones, that they recovered later, and that there was a short sharp fall in April 2025. So the test
  **cannot be blind to the kind of years it judges**: they hold a fall that lasted months, which suits a slow filter better than 2020 did. No figure of this fund was looked up.
- How each form was chosen, and what had been seen by then: section 4. The bounds come from the development years.

## 3. The claims

**Primary (it decides the verdict).** *The present filter:* `pf_stagger` S1, unchanged. The signal is on while the European market fund stands below its level of 252 sessions ago **and** below its level of 21 sessions ago. A quarter of the book each decides on
sessions 5, 10, 15 and the last of the month, on the close of the day before, and trades at that session's close.

**Second.** *`page_hinkley`:* a running count of how much worse than usual the market does, day by day. Out when the count passes a limit of about twelve ordinary daily moves, back in on the mirror image. Exactly as `RESULTS.md` of the trend toolkit defines it: return above cash, divided by the day before's
volatility (exponential, 60 days) and cut at 8; measured from its own mean since the last alarm (never below zero while in, never above zero while out); allowance 0.1; limit 11.92.

**Third.** *`kalman`:* a trend filter that chooses its own speed once a year from 20, 40, 60, 125 and 250 days by its past errors. Out when the chance of an upward drift falls under 30%, back at 50%.
**Label, fixed by the lead:** "named after the outcome of the toolkit comparison, not by its pre-fixed rule; it met the owner's measure in 24 of 30 markets in development (page_hinkley 9) and missed the small-setback bound (1.98 against 1.5)".

- The second and third call the toolkit's own functions (`scripts/nl/trend_toolkit`). They look **every day and move the whole book at once; quarters do not apply**. Same signal fund, same delay: close of the day before, traded at the next close.
- Both count from a start: 1 February 1999, on the published European market until 2 January 2008 and on the fund from then on. That path is part of the definition.

**All three are measured the same way,** January 2022 to November 2026, after costs, in euro, against the fund held:

| Reading | When | Means |
|---|---|---|
| **PASS** | (with the sentence on exposure below) largest loss at most **two thirds** of the held fund's **and** growth at most **2.5 points a year** behind it | the insurance worked at a bearable price |
| **AGAINST** | largest loss above **nine tenths** of the held fund's, **or** growth more than **5 points** a year behind | it insured next to nothing, or cost more than twice the bearable price |
| **NOT SHOWN** | everything between; also if the held fund never lost 20% (then nothing was tested) | neither shown nor refuted |

- **Two thirds** is the owner's own measure. He asks for the return of holding; the desk does not expect that and says so. **2.5 points:** the filter cost 2.3 points a year since 2010 in the reconstructed series, rounded up. It was fixed before the power was computed.
- On the real fund, at this test's costs, the present filter cost **3.2** points a year from 2010 to 2021. The bound asks for a little better than the recent past.
- **One sentence on exposure** (lead's ruling, fixed before any figure of the new forms on a European fund). *A form that meets the PASS bounds with less than 60% of the judged years invested reads "PASSED BY HOLDING LESS", unless it also had at least the growth and a smaller largest loss than
  the same fund held at the form's own average share, the rest in the money fund.* That reading is no evidence of timing and leads to nothing.
- **Rule for the three claims.** The primary reading is the verdict. The second and the third have their own readings and sentences. If only one of them passes, the page says "the verdict is ...; the second claim passed", or for the third **"the form chosen with hindsight passed"**, never "one of three passed".
  With three claims, luck gives one of them a PASS more often than a single row of section 6 says.

## 4. The rulings on the forms (lead, 28 December 2026)

| Form | Role | Reason |
|---|---|---|
| `present` | **primary** | "in its present form", as the owner first ordered |
| `page_hinkley` | **second claim** | the toolkit's selection rule, fixed before any market figure, chose it among 48 tools on 30 markets (`trend_toolkit/RESULTS.md`, "The choice by the frozen rule") |
| `kalman` | **third claim, with hindsight** | the toolkit's author found it more balanced after seeing the outcome. It is a proposal, no proof |
| `ema_10_50`, `partial`, `vote`, `trend` | beside, no verdict | the owner's example; the desk's own best change; the toolkit's best ensemble; the plain 10-month rule |

**The toolkit author's objections to `page_hinkley`, in full.**

1. **It holds little.** It was invested only **49%** of the time. Holding 49% always would have avoided 49% of the large falls, against its 64%. "It is half out of the market, and it is not what 'a good balance' describes."
2. **Its pass is narrow and fails at this test's cost.** Net cost of exits in small setbacks 1.48 points a year against a bound of 1.5 at 10 basis points a trade. **At 25, the cost here, it is 1.54; outside Europe 1.62: both fail.**
3. **The pick changes with the markets.** Without Europe `high52`; without 2007-09 `slope_t`; on the US alone `kalman`; from 2010 `divergence`; with falls of 30% `high52`. In 2,000 draws of the calendar it was chosen in 40%. "The evidence picks a family and not a tool."
4. **The rule has a fault, seen only after the outcome:** its score counts being out as protection even if a tool is simply out all the time.
5. Of its false alarms each cost 14% on average, and its longest stretch without a new high against holding was 18 years in the median market.

**Added by this plan: `page_hinkley` hangs on hairs.** It made five exits in 14 years on the real fund. With a second fund on **the same index** as its signal, growth from 2010 to 2021 falls from 9.7% to 6.2% a year; with the published market it is 4.3% and the largest loss -39% instead of -15%. The other forms move by at most 1.9 points (`signals.json`). So one reading of it
on one signal says little about the rule. The page of the result shows the same claims with the sister fund.

**What had been seen when.** The averages and `partial` were chosen first, by a rule of the first draft (settings file, block `selection`), and run on the European funds; the owner then called the averages an example. The toolkit's author did not open those figures. The lead made these rulings after the toolkit's results and before `page_hinkley`,
`kalman` or `vote` had been run on a European fund. The bounds of section 3 are those of the first draft.

## 5. Development figures, real fund, after 25 basis points

| | 2008 to 2021: growth, largest loss | 2010 to 2021 | Invested, exits a year (2010-21) | The same share held, 2010-21 | Reading by the bounds: 2008-21; 2010-21 |
|---|---|---|---|---|---|
| Fund held | 9.5%, -55% | 12.5%, -41% | | | |
| **Present filter** | 8.7%, -39% | 9.3%, -39% | 88%, 1.0 | 11.0%, -37% | NOT SHOWN; AGAINST |
| **`page_hinkley`** | 10.4%, -15% | 9.7%, -15% | 51%, 0.4 | 6.5%, -23% | PASS; NOT SHOWN |
| **`kalman`** | 7.3%, -29% | 5.4%, -29% | 77%, 1.8 | 9.7%, -33% | PASS; AGAINST |
| beside: `ema_10_50` | 7.5%, -22% | 5.9%, -22% | 71%, 2.3 | 9.0%, -31% | |
| beside: `partial` | 6.6%, -39% | 7.2%, -39% | 81%, 0.8 | 10.2%, -35% | |
| beside: `vote` | 7.0%, -24% | 5.8%, -24% | 76%, 1.6 | 9.6%, -33% | |
| beside: 10-month rule | 9.1%, -28% | 8.5%, -28% | 75%, 0.8 | 9.4%, -33% | |

The figure of `page_hinkley` is the lucky end of what the same rule gives on equal signals (section 4).

## 6. Power, stated before the read

2,000 made-up periods of 59 months from development months in blocks of 24, each with 72 months in front as warm-up; every rule runs again on each made-up market. "Worthless": the shares held come from another made-up market, so number and length of the exits are right and their timing is luck.

| PASS / passed by holding less / NOT SHOWN / AGAINST, % | Present filter | `page_hinkley` | `kalman` |
|---|---|---|---|
| Like 2000 to 2021 (reconstructed fund) | **39** / 0 / 39 / 21 | **42** / 13 / 19 / 26 | **62** / 2 / 23 / 13 |
| Like 2010 to 2021 (real fund) | **7** / 0 / 31 / 62 | **30** / 5 / 26 / 39 | **11** / 0 / 31 / 58 |
| Worthless, years like 2000 to 2021 | **7** / 0 / 30 / 62 | **11** / 9 / 27 / 52 | **10** / 2 / 31 / 57 |
| Worthless, years like 2010 to 2021 | **6** / 0 / 26 / 68 | **7** / 2 / 23 / 67 | **9** / 0 / 25 / 66 |

- **A PASS** is four to six times as likely from a form that works as in 2000 to 2021 as from luck: a hint, no proof. One period of five years holds one or two falls.
- **An AGAINST** says little about the long record: a form as good as in 2000 to 2021 gets it in one of four to eight cases.
- The judged years are known to hold a long fall; the table does not use that. The 30% of `page_hinkley` come from the same few exits as its good development figure.
- **My guess** (a judgement, with the general knowledge of section 2): present filter PASS 0.15, NOT SHOWN 0.50, AGAINST 0.35. `page_hinkley` PASS 0.25, by holding less 0.10, NOT SHOWN 0.25, AGAINST 0.40. `kalman` PASS 0.25, NOT SHOWN 0.35, AGAINST 0.40.

## 7. Secondary figures: reported, labelled, no pass rule

1. **All seven forms side by side:** growth, largest loss, exits, share of the time invested, days with orders, how often it bought back at a higher price. Description, whatever the verdicts.
2. **Each form against the same fund held at the form's own average share:** growth, largest loss, and the difference with a 95% range from whole months in blocks of 1 and 3.
3. By calendar year; at double cost; the present filter with its four days moved 1 to 4 sessions earlier.
4. The three claims with the sister fund (`EUNK.DE`) as signal; the other fund lines and the European market fund itself behind the same signal.

None of them can turn a miss into a pass, and a good one is no reason for another test on these years.

## 8. What follows

| Primary reading | What follows |
|---|---|
| **PASS** | The desk proposes to the owner that the European half of portfolio 3 (`PORTFOLIO_PROPOSAL.md`) runs on paper on the desk's site. He decides; `config/paper.yaml` is not touched by this test |
| **NOT SHOWN** | The fund with the filter stays a note |
| **AGAINST** | The present filter on small-company funds is closed |

- **Second claim:** a PASS leads to the same proposal with `page_hinkley`, named as the second claim, and only if the reading with the sister fund as signal is a PASS too. "Passed by holding less" leads to nothing. AGAINST closes it on these funds.
- **Third claim:** a PASS leads to the sentence "the form chosen with hindsight passed" and at most to a paper record. AGAINST closes it on these funds.
- **After the read the prices of European funds from 2022 on are spent for filter questions,** for all lines of section 1 and close relatives, in every form, also the other tools of the toolkit and the other averages. A new test needs months after November 2026.
- The result gets its knowledge-base entry, whatever it is. Three rows (`locked`) and four (`robustness`) go into the register. Tier C at most.
- The reader must not be the developer: **somebody else gives the run command**.

## 9. Closest earlier entries

`search_portfolio` (the filter on published winners and 27 countries: smaller losses supported, more return not), `turning_point_lev` (same signal with leverage, loss claim failed in 5 of 10 series because a monthly decision stayed in through fast falls such as October 1987),
`europe_momentum_oos` (left this fund out on purpose), `slope_rank` and `state_switch` (200-day index filters). New here: a real European fund, two daily tools of the trend toolkit, and years nobody had read for it.

## 10. Code

`scripts/nl/tests_europe_smallcap_filter/run.py` with `claims.py`, `rules.py`, `funds.py`, and the toolkit `scripts/nl/trend_toolkit`, whose files are checked against the frozen commit too; settings `config/research/europe_smallcap_filter.yaml` and `trend_toolkit.yaml`; tests `tests/test_europe_smallcap_filter.py` (made-up data, look-ahead test of
every form, `page_hinkley` written a second time). `--stage check` sees nothing after 2021 and must find section 5 again.
`--stage run` refuses without a freeze, with changed code, settings or files, without a reader, and a second time. Not frozen, development only: `select_form.py`, `develop.py`, `power.py`, `signals.py` and their tables.
