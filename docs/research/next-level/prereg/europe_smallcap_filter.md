---
id: europe_smallcap_filter
title: "One read of a real European small-company fund behind three market filters, January 2022 to November 2026: did the insurance work at a bearable price?"
team: "agent europe_smallcap_filter (development, plan and code), on the owner's order of 28 Dec 2026"
published_evidence:
  - "Goulding, Harvey, Mazzoleni, momentum turning points: the source of the present filter's two conditions. FOR smaller losses. Known to the desk from memory (areas/portfolio.md)"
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
sizing: "the whole book in the fund or in a euro overnight fund; present filter in quarters, the owner's filter all at once; never above 1"
lag: 1
max_tier: C
falsified_if:
  - "primary claim, present filter: AGAINST if its largest loss is above nine tenths of the held fund's or its growth is more than 5 points a year behind"
  - "primary claim: NOT SHOWN if neither PASS (largest loss at most two thirds of the held fund's and growth at most 2.5 points a year behind) nor AGAINST holds"
  - "the second claim (owner's daily filter) has the same bounds and its own reading; it cannot change the verdict"
---
# europe_smallcap_filter: one read, a primary and a second claim

**Status.** Written 28 December 2026, before any price after 2021 of these funds was fetched. Waits for the lead's commit and freeze.

**The owner's orders** (translated). First: "Yes, please also use a real test on the locked data for this, that sounds promising. And use the market filter as it is in its
present form but also in a slightly changed one, maybe something can still be optimised here." Then, the same night: "I find the market filter nonsense too: 'when the index is negative
over 12 months and 1 month': corrections, even ones like Corona, have as a rule not lasted 12 months. One needs a filter on shorter time units here, such as, on a daily basis, short EMAs
breaking longer-running ones. That would be clearly earlier than waiting until the index is negative over 12 months."

**Plainly.** Does a market filter protect a fund of smaller European companies from a large part of its worst fall, without giving up too much growth? Three filters are asked once, on five years nobody
has looked at in this fund. The first decides the verdict because it was ordered first and fixed long ago. The second is the owner's own idea. The third is reported only.

**What to expect, plainly.** In the development years 2010 to 2021 all three would have been read AGAINST. A pass here would be good news against the recent record.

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

- **Not blind: everything to 2021.** The reconstructed fund with the present filter was read by `europe_momentum`; the real funds and all three forms were computed for this plan.
- **This fund, its index and the size group's own level after 2021: no figure found** in the register, the list of locked reads, the knowledge base or the result folders.
- **Known to the desk about 2022 to 2026, and touching this test:**
  1. `europe_momentum_oos` read the published European portfolios of the second size fifth to October 2026 last night. Its files give only **differences** (winners less their size group: 2022 +3.5, 2023 -5.4, 2024 +4.0, 2025 +3.1, 2026 +4.5 points). **The level or the fall of the size group was not printed or stored.**
  2. `notes/momentum_beyond_megacaps.md`: the MSCI Europe index (large and mid companies, dollars) returned -14.5% in 2022, +4.1% in 2026 to November and 9.8% a year over the last five years.
  3. `turning_point_lev` read **the same two conditions** on SPY to December 2026: in the fall of 2022 they saved nothing (0.1 point worse than constant leverage).
  4. `ind_trend` read 24 national indices, European ones among them, to December 2026 with other trend rules. Only pooled figures for 1995 to 2026 were printed.
- **General knowledge.** Everyone, and the writer of this plan, knows that European shares fell for most of 2022, smaller companies more than large ones, that they recovered later, and that there was a short sharp fall in April 2025. So the test
  **cannot be blind to the kind of years it judges**: they hold a fall that lasted months, which suits a slow filter better than 2020 did. No figure of this fund was looked up.
- The forms were chosen on other data by a rule written first (section 4). The bounds come from the development years.

## 3. The claims

**Primary (it decides the verdict).** *The present filter:* `pf_stagger` S1, unchanged. The signal is on while the European market fund stands below its level of 252 sessions ago **and** below its level of 21 sessions ago. A quarter of the book each decides on
sessions 5, 10, 15 and the last of the month, on the close of the day before, and trades at that session's close.

**Second.** *The owner's daily filter:* out when the 10-day exponential mean of the same market fund is more than 0.5% below its 50-day mean, back when it is more than 0.5% above. The whole book, checked every day, on the close of the day before, traded at the next close.

**Both are measured the same way,** January 2022 to November 2026, after costs, in euro, against the fund held:

| Reading | When | Means |
|---|---|---|
| **PASS** | largest loss at most **two thirds** of the held fund's **and** growth at most **2.5 points a year** behind it | the insurance worked at a bearable price |
| **AGAINST** | largest loss above **nine tenths** of the held fund's, **or** growth more than **5 points** a year behind | it insured next to nothing, or cost more than twice the bearable price |
| **NOT SHOWN** | everything between; also if the held fund never lost 20% (then nothing was tested) | neither shown nor refuted |

- **Two thirds** is the owner's own measure. He asks for the return of holding; the desk does not expect that and says so. **2.5 points:** the filter cost 2.3 points a year since 2010 in the reconstructed series, rounded up. It was fixed before the power was computed.
- On the real fund, at this test's costs, the present filter cost **3.2** points a year from 2010 to 2021. The bound asks for a little better than the recent past.
- **Rule for the two claims.** The primary reading is the verdict. The second has its own reading and its own sentence. If only the second passes, the page says "the verdict is ...; the second claim passed", never "one of two passed".
- **Third line, outside the verdict:** the desk's best other form, `partial` (half out when the market is below its level of 252 sessions ago, all out when both conditions hold), with a reading by the same bounds.

## 4. How the second and third form were chosen

Written into `config/research/europe_smallcap_filter.yaml` before the first figure; data: 27 national indices and the US market from 1926, all to 2021, **no European fund**. Eligible: loss saved per fall, against the same average share held, not below the present filter's. Winner: the highest gain against that
yardstick. Tables: `areas/europe_momentum.md`, last section.

- **Owner's form,** four pairs (10/50, 20/100, 50/200, price/100): all eligible, **10/50 chosen**. It saves clearly more per fall than the present filter (+4.2 log points, 99% range 1.1 to 8.5). It does **not** earn more at the same share (-0.1 points a year, -1.8 to +1.7): **not shown better in return**.
- **Desk's form,** five changes: **`partial` chosen**, +0.1 points (-0.4 to +0.6): **not shown better**.
- They were then run once on the European funds to 2021. Nothing was changed afterwards.

## 5. Development figures, real fund, after costs

| | 2008 to 2021 | 2010 to 2021 | Reading by the bounds above |
|---|---|---|---|
| Fund held | 9.5%, -55% | 12.5%, -41% | |
| **Present filter** | 8.7%, -39% | 9.3%, -39% | NOT SHOWN; AGAINST |
| **Owner's daily filter** | 7.5%, -22% | 5.9%, -22% | PASS; AGAINST |
| Third: `partial` | 6.6%, -39% | 7.2%, -39% | NOT SHOWN; AGAINST |

## 6. Power, stated before the read

2,000 made-up periods of 59 months from development months in blocks of 24; the rule runs again on each made-up market. "Worthless": the shares held come from another made-up market, so number and length of the exits are right and their timing is luck.

| Share of PASS / NOT SHOWN / AGAINST | Present filter | Owner's daily filter | Third line |
|---|---|---|---|
| As good as in 2000 to 2021 (reconstructed fund) | **41** / 38 / 21% | **60** / 23 / 16% | 44 / 35 / 22% |
| As good as in 2010 to 2021 (real fund) | **5** / 31 / 64% | **8** / 34 / 58% | 6 / 43 / 51% |
| Worthless, years like 2000 to 2021 | **9** / 28 / 63% | **15** / 35 / 50% | 15 / 28 / 57% |
| Worthless, years like 2010 to 2021 | 5 / 25 / 70% | 8 / 28 / 65% | 8 / 25 / 67% |

- **A PASS** is about four times as likely from a filter that works as in 2000 to 2021 as from luck: a real hint, no proof. One period of five years holds one or two falls.
- **An AGAINST** says little about the long record: a filter as good as in 2000 to 2021 gets it in one of five cases. It does say that the last years went on as since 2010.
- The judged years are known to hold a long fall, so the loss half is tested; the table does not use that.
- **My guess** (a judgement, with the general knowledge of section 2): present filter PASS 0.15, NOT SHOWN 0.50, AGAINST 0.35; owner's filter PASS 0.30, NOT SHOWN 0.40, AGAINST 0.30.

## 7. Secondary figures: reported, labelled, no pass rule

1. **The three forms side by side:** growth, largest loss, exits a year, days with orders, how often it bought back at a higher price. Description, whatever the verdicts.
2. Each form against the same fund held at the form's own average share, with a 95% range from whole months in blocks of 1 and 3.
3. By calendar year; at double cost; the present filter with its four days moved 1 to 4 sessions earlier.
4. The other fund lines and the European market fund itself behind the same signal.

None of them can turn a miss into a pass, and a good one is no reason for another test on these years.

## 8. What follows

| Primary reading | What follows |
|---|---|
| **PASS** | The desk proposes to the owner that the European half of portfolio 3 (`PORTFOLIO_PROPOSAL.md`) runs on paper on the desk's site. He decides; `config/paper.yaml` is not touched by this test |
| **NOT SHOWN** | The fund with the filter stays a note |
| **AGAINST** | The present filter on small-company funds is closed |

- **Second claim:** a PASS leads to the same proposal with the owner's form, named as the second claim. An AGAINST closes daily crossings of this kind on these funds. NOT SHOWN: a note.
- **After the read the prices of European funds from 2022 on are spent for filter questions,** for all lines of section 1 and close relatives, in every form, also the other pairs and changes of section 4. A new test needs months after November 2026.
- The result gets its knowledge-base entry, whatever it is. Two rows (`locked`) and one (`robustness`) go into the register. Tier C at most.
- The reader must not be the developer: **somebody else gives the run command**.

## 9. Closest earlier entries

`search_portfolio` (the filter on published winners and 27 countries: smaller losses supported, more return not), `turning_point_lev` (same signal with leverage, loss claim failed in 5 of 10 series because a monthly decision stayed in through fast falls such as October 1987),
`europe_momentum_oos` (left this fund out on purpose), `slope_rank` and `state_switch` (200-day index filters). New here: a real European fund, a daily crossing of exponential means, and years nobody had read for it.

## 10. Code

`scripts/nl/tests_europe_smallcap_filter/run.py` with `claims.py`, `rules.py`, `funds.py`; settings `config/research/europe_smallcap_filter.yaml`; tests `tests/test_europe_smallcap_filter.py` (made-up data, look-ahead test of every form). `--stage check` sees nothing after 2021 and must find section 5 again.
`--stage run` refuses without a freeze, with changed code, settings or files, without a reader, and a second time. Not frozen, development only: `select_form.py`, `develop.py`, `power.py` and their tables.
