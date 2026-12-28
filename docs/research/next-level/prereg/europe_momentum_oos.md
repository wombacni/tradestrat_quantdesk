---
id: europe_momentum_oos
title: "One read of the published European size-by-momentum portfolios from January 2022: did the winners among smaller companies still beat their own size group?"
team: "search agent europe_momentum (screen, plan and code), on the owner's order of 27 Dec 2026"
published_evidence:
  - "Fama, French 2012, Size, value, and momentum in international stock returns, JFE 105: Europe, November 1990 to March 2011, winners less losers 0.92% a month (t 3.4), small companies 1.34% (t 5.3). FOR. Read by the desk earlier (lines/high_return/notes/momentum_beyond_megacaps.md)"
  - "Jacobs, Mueller 2020, Anomalies across the globe, JFE 135: a reliable fall after publication only in the US. FOR, but about all anomalies. The authors' slides were read"
  - "Novy-Marx, Velikov 2016, A taxonomy of anomalies and their trading costs, RFS 29: costs take about half of momentum in the US. AGAINST a gain after costs. Tables read"
role: alpha
universe: "European companies in the author's data, second-smallest of five size groups (3rd to 7th percentile of the region's total market value; about 600 companies of EUR 1.0 billion on average at the end of 2021)"
dataset: "ext/french Europe_25_Portfolios_ME_Prior_12_2 (value and equal weighted returns, number of firms, average firm size; monthly) and Europe_Mom_Factor, retrieved 21 Dec 2026, author's file of 30 Nov 2026"
dev_start: 2010-01-01
dev_end: 2021-12-31
locked_start: 2022-01-01
locked_end: 2026-10-31
replication: []
benchmark: "the same size group: all five momentum portfolios of the size fifth, weighted by number of firms times average size"
factors: []
headline: grid_average
grid: {}
costs: {bps: 0, borrow_bps: 0, financing_spread: 0.025}
cash: zero
sizing: "a difference of two published portfolios; not a book, nothing is traded"
ppy: 12
lag: 0
max_tier: C
falsified_if:
  - "the single claim (winners less own size group, second size fifth, value weights, before costs, mean of January 2022 to October 2026 above zero) does not pass if the one-sided p is 0.05 or more"
  - "evidence against: a mean below -1.6 points a year"
---
# europe_momentum_oos: one read, one claim

**Status.** Written 27 December 2026, before any figure of the judged months of this size group was computed. Waits for the lead's commit and
freeze. The owner was asked whether to open the unread months "with a rule frozen beforehand for this one test". His answer, 27 December 2026:
"Ja öffne die Monate für einen test".

**Plainly.** Published portfolios say that among European companies of about one billion euros the winners of the past year beat companies of the same
size by 8.3 points a year from 2010 to 2021, before costs. The desk found that in data it had already seen. This test asks once whether it went on.
It asks nothing about what the owner would keep after costs and tax, and it cannot open a paper book by itself (tier C at most).

## 1. Data

| | |
|---|---|
| Source | Kenneth French's data library, Europe, 25 portfolios formed on size and past return (months 12 to 2). The file header names Bloomberg data |
| In the store | `ext/french/clean`, sheet `docs/research/next-level/data/french.md` |
| Months | November 1990 to **October 2026**; from January 2022: **58**. Read from the date column alone; no value after 2021 was loaded |
| Currency | US dollars, gross of all costs |

`scripts/data_version.py` keeps no code for `ext/french`, so the files are pinned by their SHA-256. The run stops if one differs:

| Table | SHA-256 |
|---|---|
| value-weighted returns | `15aa174ec2340daae9d9e6dd1d7f1478ad3b3b3b60b40357afb900f4a6534ee8` |
| equal-weighted returns | `ac3ef9e3b3268ba391b0a8d0d13ecd5273f8ab6a083742b913e080348fd4f701` |
| number of firms | `5bfdc2634c247190e997994591657c8523ee203b15be7e0b475d8828adc7f253` |
| average firm size | `51261f294e76cc1e22a456687483c938c314cb2a36723db69c290b27ca28bd36` |
| momentum factor | `80ac4add5a923ef1d52179e7d8947fc7c7c259ecbc2332c7e894c77357110947` |

- The author sets the size limits, the past-return limits, the list of companies and the treatment of companies that disappear. The desk controls none
  of it. He restates the whole history with each release; **the version above is the one tested**, also if a later one differs.
- The portfolios are formed at the close at which they start to earn (lag 0), but the sort leaves out the last month, so no price of that day is in the
  signal (protocol, amendment A5).
- His terms do not allow the series to be passed on. Only statistics leave the store.

## 2. What is blind and what is not

- **Not blind: everything to December 2021.** Three agents of the strategy search read it (`de_stocks`, `smid_weekly`, `europe_momentum`).
- **The file itself is not untouched.** `mom_div` read this same file to October 2026 on 22 December 2026 (`locked_reads.csv`, reader T3-reader). Its code loads
  the whole tables and computes with the **five portfolios of the largest size fifth only**, averaged with Japan and Asia-Pacific: big winners less big companies from 2010,
  after 1% a year of cost, -0.55% a year (t -0.3). Europe alone was not reported.
- **The second and third fifth:** I found no figure after 2021 for them, neither in the register, the list of locked reads, the knowledge base, the result
  folders nor the scripts that name the file. The search agents cut the data at 2021 on loading.
- **Partly known from elsewhere, and known to me before this plan:** the MSCI Europe Momentum index (large and mid caps) was 3.6 points a year ahead of its parent in 2020 to
  2025, 5.5 points behind in 2022 and 6.8 behind in 2026 to November (`notes/momentum_beyond_megacaps.md`). The page of the MSCI Europe Small Cap Momentum index was opened for that note;
  it records only turnover and the largest fall. Large and small winners move together, so the direction of single years is not a surprise.
- The rule below was not shaped by any of this: it is the area's form of 27 December, fixed before that area's first return.

## 3. The single claim

**From January 2022 to October 2026 the winners of Europe's second size fifth earned more than their own size group, before costs.**

- *Winners:* `ME2 PRIOR5`, the fifth with the highest return over months 12 to 2, value weighted.
- *Own group:* `ME2 PRIOR1` to `ME2 PRIOR5`, weighted by number of firms times average firm size in the row of the same month. The author states
  market value as of the end of the month before; in the development data the growth of these sizes follows the market return of the month before (correlation 0.99),
  so the weights hold no later information. The winners are part of the group.
- *Figure:* mean of the 58 monthly differences, times 12, in points a year, in dollars.
- *Test:* 5,000 circular samples of whole months in blocks of 1 and of 3, seed 1, as in the screen. One-sided p = share of samples, with the mean taken
  out, that reach the measured mean; the larger of the two p counts. Beside it: the t and 95% range of the blocks (the wider) and the plain t.
- *Pass:* **p below 0.05.** One claim, one test, no correction for others.

## 4. Power, stated before the read

Monthly differences of 2010 to 2021 swing by 6.2% a year, so the error over 58 months is about 2.8 points and a pass needs a mean of about +4.6. Share of 1,000 made-up periods
(development months in blocks, the true gain put in) that pass:

| True gain, points a year | 3 | 5 | 8 |
|---|---|---|---|
| **Passes** | **26%** | **54%** | **87%** |

**My guess:** pass 0.40, not shown 0.50, against 0.10. The development figure leaned on 2020 (without it 3.2 points in 2016 to 2021, t 1.2), and momentum in large
European companies was weak in 2022 and 2026.

## 5. The three readings, fixed now

| Reading | When | Means | What follows |
|---|---|---|---|
| **PASS** | p below 0.05 | strong support that the published gain, before costs, went on | The desk proposes to the owner either a forward paper book or a fund with the market filter, and names the data an own share book needs (European prices with companies that disappeared, members as known on the day). He decides. A pass does not show a gain after costs and tax |
| **NOT SHOWN** | p of 0.05 or more and a mean of -1.6 or above | not shown; consistent with a smaller effect. With a mean between -1.6 and zero the page also says that the sign is negative | The area is closed in its share-book form. The note on the fund with the filter stays as it is |
| **AGAINST** | mean below -1.6 points a year | evidence against: a true gain of 3 points would give so low a mean in one of twenty cases (3.0 - 1.645 x 2.8) | The same, and the knowledge base says "did not hold" |

The bound is fixed at -1.6 whatever the error of the judged months turns out to be. Read beside it, without a rule: whether the 95% range contains the 8.3 points of 2010 to 2021.

## 6. Secondary figures: reported, labelled, no pass rule

1. The **third** size fifth, value weights. The area's rule had already failed there in development (2016 to 2021: 2.2 points, t 0.8).
2. The second fifth, **equal weights**.
3. The author's European **momentum factor**, long less short.
4. The claim by **calendar year** (2026: ten months).
5. **After costs**, by country group, for both fifths: the gross figure less turnover times cost, with the assumptions of
   `lines/high_return/search/areas/europe_momentum.md` (central and high). It is arithmetic on the pan-European figure, no measurement by country:

| Points a year taken off, central (high) | Second fifth | Third fifth |
|---|---|---|
| Euro area, names without purchase tax | 3.1 (4.8) | 2.0 (2.7) |
| United Kingdom | 6.7 (8.4) | 5.5 (6.2) |
| Switzerland; Nordics; taxed French names | 4.7 (6.4) | 3.5 (4.2) |

None of them can turn a miss into a pass, and a good one is no reason for another test on these months.

**Left out:** the small-company fund with and without the market filter from 2022. It needs fund and index prices of locked years, which this order does not open.

## 7. After the read

- **The 58 months are spent** for this question and for close variants of it (other size fifths, other weights, other look-backs, long less short, Europe by parts of this file).
  Whoever wants to test momentum in Europe's smaller companies again needs months after October 2026 or data of single companies.
- The result gets its knowledge-base entry, whatever it is. One row for the claim (`locked`) and three for the secondaries (`robustness`) go into the register.
- The bench asks that the reader is not the one who developed the test. The author of this plan developed it, so **somebody else gives the run command**.

## 8. Closest earlier entries

`mom_div` (largest companies, pooled regions: nothing after 2010), `idea_hr_europe_momentum` (parked, never tested), `search_de_stocks` (DE01), and `SW14` in `areas/smid_weekly.md`
(US small companies: about 1 point left after costs). New here: the second size fifth, Europe alone, and months in which nobody at the desk had looked at it.

## 9. Code

`scripts/nl/tests_europe_momentum_oos/run.py`, settings `config/research/europe_momentum_oos.yaml`, tests `tests/test_europe_momentum_oos.py` (made-up data only). `--stage check` loads nothing after 2021
and must find the development figures again (second fifth 2010 to 2021 +8.3, t 4.4; 2016 to 2021 +7.0, t 2.2; third fifth +5.2, t 2.9). `--stage run` refuses without a freeze, with changed code,
settings or data, without a reader, and a second time.
