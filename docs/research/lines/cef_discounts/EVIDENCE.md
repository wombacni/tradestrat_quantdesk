# Closed-end fund discounts: evidence and verdict

Group lead, 22 Dec 2026. Evidence stage: nothing was backtested. Figures are published ones or descriptions of
data; arithmetic of mine is marked. Specialist notes: `notes/`. Data sheets: `data/`.

**Verdict: outcome (b), park.** The line is not testable on free data, probably not buyable from Germany, and
does not fit the "uncorrelated, modest" role in the only form the owner could hold. It reopens only if two cheap
checks pass, in this order: an order preview at the owner's broker, then the terminal check in `PROPOSAL.md`.
No pre-registration is frozen now.

## 1. The case for

- **Discounts did revert.** Flynn (2005, full text read by me): 462 funds, 1985-2001, 91.6% of a gap remains
  after a month, so 8.4% closes. That is a half-life of 7.9 months (my arithmetic).
- **The published reward was large.** Flynn, long the fund and short its net asset value (NAV): 0.65% a month
  at discounts of 10-15%, 0.84% at 15-20%, 2.12% at 25-30%. Patro, Piccotti and Wu (1984-2011, 377 funds):
  14.9% a year for a plain long-short sort.
- **The reason is plausible:** private holders, costly arbitrage, funds too small for large money.

## 2. The case against

- **No published test matches what the desk could trade.** Every figure above is gross and hedged or
  long-short. Flynn's hedge is the NAV itself, which cannot be shorted, and his sample holds survivors only.
  Patro ends in 2011. No test is net, long-only, with dead funds, on data after 2011.
- **Costs sit where the signal is.** Flynn: spread 1.3% of price near the normal discount, 2.3% at 29-30%.
- **Unhedged, it is the asset class plus a discount that widens in the same weeks.** Average discount 27.4% in
  October 2008 and 21.6% on 18 March 2020. Flynn's hedged portfolio still had a market beta of 0.49 at 25-30%
  discounts, against 0.06 to 0.10 near normal.
- **Live specialists do not isolate an edge.** The two good records (Saba's CEFS, Matisse) are discretionary;
  CEFS was 68% equity in June 2026. Passive baskets trail their own indices.
- **The desk's one related test failed:** `muni_cef_january`, hedged gain 3.13% then 0.61%.

## 3. What was verified at the source

| Claim | Result |
|---|---|
| Reversion speed, alphas, spreads, beta (Flynn) | **Confirmed** from the paper's text and Table 1. Three details the notes omit: the sample is US **and Canada**; NAVs were weekly; the pooled regression reverts to one common level (5.2%), not to each fund's own mean. The literature note says a *later* Flynn paper carries an error warning. Wrong way round: this paper's footnote 8 corrects an *earlier* one. |
| Patro: sample, long-short, 14.9% and 18.2% | **Partly confirmed** on the open part of the CXO page: 377 US funds, August 1984 to December 2011, long-short fifths, July 2014 draft. "Gross", Sharpe 1.5 and 1.9, and 8.6% a month (7.7 months) appear only in search excerpts. A second summary gives 8.2 months. **The split between long and short leg could not be found.** |
| 2008 and 2020 discounts | **Confirmed** (Gottfried, Harvard Law forum 2021): 27.4% October 2008, the largest; 21.6% on 18 March 2020 for 498 funds; 8.6% by late April. The article names no data source. |
| CEFS and Matisse records | **Partly confirmed.** CEFS fact sheet, 30 June 2026: NAV return 12.43% a year since 21 March 2017, 72 holdings, average discount 11.2%, 68% equity, expenses 2.61%, leverage 0%. Matisse page, 30 September 2026: 11.21% over 10 years against 7.72% (global allocation index) and 6.81% (closed-end fund index); gross expenses 3.20%; 75 million USD. The CEFS benchmark rows come from SEC filings and were **not** rechecked (see below). |
| Market access | **Scope confirmed, practice not.** EIOPA's page lists "closed-ended and open-ended investment funds" among the products that need a key information document. LYNX (an Interactive Brokers introducer) states that retail clients may not trade ETFs "or other financial instruments" without a valid document, names only ETFs from the US, Canada, Mexico, Hong Kong and Australia, and allows holding and selling existing positions; professional clients are exempt. **No regulator or broker page names US closed-end funds.** Brokers classify fund by fund, so this is settled only by an order preview. |

**Not verified:** Durmaz and others (median half-life 8.1 months; my tools could not read the file); Patro's
spread; every Bloomberg field; Interactive Brokers' own pages (refused, not retried); tax; all figures for
PCEF, RiverNorth and Vanguard.

**A process point.** The practitioner and sceptic notes cite pages on sec.gov as read. `DECISION.md` section 8
says SEC files are not fetched from sec.gov. I did not fetch them. The owner should decide whether figures that
rest only on those pages (the CEFS, PCEF, RiverNorth and Vanguard comparisons) may stay.

## 4. Contradictions between the notes

1. **Direction of the survivorship bias.** Literature note: leaving out dead funds probably understates a
   long-discount rule. Data note and sceptic: sign unknown. Flynn: no bias. **Settled: unknown.** Exit type is
   missing for 491 of 542 dead entries, so payouts at NAV cannot be weighed against funds that eroded.
2. **Matisse.** The sceptic says it trails its comparison (about 10.2%, date unknown, against the S&P 500).
   The practitioner says it is well ahead of its benchmarks. **Both are true against different yardsticks; the
   practitioner's figures are the verified ones.** Against a stock index a fund-of-funds with bonds should trail.
3. **CEFS leverage.** Sceptic: 17.6% of assets pledged (November 2025 report). Fact sheet: leverage 0% (June
   2026). Different dates and measures; unresolved.
4. **Returns for CEFS, RiverNorth and PCEF differ** between the notes because the end dates differ. No conflict.
5. **Spread in Patro:** 0.67% or 0.68%, both from excerpts. Use "about 0.7%, unverified".
6. **2022 discounts:** four figures from four universes (2.3% to 8.1% over the year; 7.9% and 6.8% at year
   end). No conflict.
7. **Acceptance test for dead funds:** 20 names (sceptic) against 40 (data note). Merged in `PROPOSAL.md`.
8. **Paid routes.** The data note lists Tiingo at 30 USD a month; CEFData's history starts in 2012 in one note
   and 1990 in the other. Both are closed by the owner's decision of 22 Dec: no paid data in any form.

## 5. Four questions, weighed separately

**Testable?** Not now. The store has 313 living funds and no dead fund with both price and NAV. Of the funds on
our list that were alive at the ends of 2005, 2010, 2015 and 2020, 38% to 57% have both series. Bloomberg
is the only route left, and nothing about it is verified.

**Tradable from Germany?** Probably not for a retail account, on the rule's scope; unproven in practice. The
hedge has the same problem: US-domiciled ETFs are blocked on the broker page, so a hedged version would need
European funds that a retail account cannot easily short (my inference).

**Does it serve the role?** Unhedged, no. Independent bets, by N / (1 + (N-1) r): 25 funds with an average
correlation of discount changes of 0.3 to 0.5 are 2 to 3 bets (my arithmetic; r is assumed). Flynn's Table 2
shows a strong common factor near normal discounts (R-squared 0.56 to 0.59) and a weak one at deep discounts
(0.05). So a deep-discount book may hold more bets than that, but it also holds the funds' assets, with
leverage, and fell with them in 2008, 2020 and 2022. Hedged, it might serve; hedged is the form the owner cannot hold.

**Detectable?** This is where the line differs from the two finished ones. Assumptions: standard error of a
yearly Sharpe 1/sqrt(years); 80% power needs 2.8 standard errors; 15 development years (2005-2019) if the
terminal delivers them.

| Case for the hedged, net Sharpe | Basis | Years needed | Power on 15 years |
|---|---|---|---|
| 1.2 | Flynn's 10-20% bins: 8.6% to 11.2% a year on 6.9% to 9.2% volatility, gross, perfect hedge, survivors (my arithmetic on his Table 1) | 5 | near 100% |
| 0.7 | about half of that survives costs and an imperfect hedge | 16 | 77% |
| 0.3 | a gap of 4 to 5 points closing at 8.4% a month, less two round trips a year at 0.7% to 1.3%: 1.4% to 3.6% a year on an assumed 8% residual volatility | 87 | 21% |

At half the old reversion speed, costs take all of it. The smallest effect 15 years can detect is 0.72. So
the test would separate "the old studies still hold" from "little is left", which is more than the futures or
small-cap lines could offer. The diversifier route of the bar stays out of reach: a sleeve of 0.3 next to a
partner of 0.8 raises the book's Sharpe by about 0.05 (my arithmetic).

## 6. London investment trusts

They change no answer. Same structure and the same need for dead trusts with NAV, so the same terminal
dependence. Access is no clearer: the UK has exempted its trusts from its own document rule, the EU rule still
applies to sales to EU retail clients, and I found no broker statement for Germany. A new line would be
needed; I do not propose one. The listed alternative is the Saba UCITS fund
on Xetra (1.5% a year, under a year old): a manager's judgement, not a test.

## 7. What this says about the modest part of the book

None of the three lines found an uncorrelated return the desk can both prove and hold: trend is an allocation
choice, small-cap quality is market exposure, discounts are asset exposure the owner probably cannot buy. The best candidate in the desk's existing evidence remains the diversified premia book: `rb_core`
as a calm core (60 to 70% of the swings of 60/40, `next-level/results/rb_core/RESULT.md`) and `multi_premium`
(volatility 4.4% to 5.5%, largest loss 5.5% to 9.6%, Sharpe 1.09, 0.78 and 0.83, but less money than 60/40 and
no proven addition, `next-level/results/multi_premium/RESULT.md`; `DECISION.md` section 2). Its value is a
smaller loss, not an extra return; the honest fallback is T-bills, with the trend fund of
`lines/futures_trend_carry/PROPOSAL.md` as the one optional addition.

## 8. Reasons for the verdict

1. Not stop: the published effect is large enough for a sound test to decide, and the data may exist on a
   terminal the owner plans to have.
2. Not a pre-registration now: universe, fields, costs and hedge depend on unverified terminal content, and a
   frozen text for an instrument the owner cannot buy has no purpose.
3. Park: both gates are cheap, and the first takes minutes.

## Sources opened by the lead

- Flynn 2005, Vassar WP 69, https://www.vassar.edu/sites/default/files/2021-07/economics-VCEWP69.pdf (full)
- CXO Advisory on Patro et al., https://www.cxoadvisory.com/mutual-hedge-funds/enhanced-exploitation-of-closed-end-fund-discounts/ (open part)
- Gottfried 2021, https://corpgov.law.harvard.edu/2021/01/03/shareholder-activism-at-closed-end-funds-in-the-wake-of-covid-19/ (page)
- CEFS fact sheet, June 2026 (full; URL in `notes/practitioners.md`, S7); Matisse, https://www.matissecap.com/funds/our-funds/mdcex (page)
- EIOPA, https://www.eiopa.europa.eu/browse/regulation-and-policy/packaged-retail-and-insurance-based-investment-products-priips_en (page)
- LYNX, https://www.lynxbroker.de/service/produkte-und-regularien/regularien/basisinformationsblatt/ (page)

Everything else is as listed in the four notes and was not reopened.
