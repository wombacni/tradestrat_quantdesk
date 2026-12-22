# Small-cap quality: decision note (DRAFT for the owner's approval)

Group lead, 22 December 2026. **Draft. Nothing runs before the owner has decided.** Reasons and sources:
`EVIDENCE.md` in this folder. This note is a research finding, not investment advice; what to hold and how much is
the owner's decision.

## Recommendation

**Do not pre-register a return test of small-cap quality, and do not buy data for it.** Record the line as
"allocation choice, not a research line for the return-seeking part".

1. **The edge is too small to see.** Published long-only small-cap quality earned 0% to 1.9% a year over its
   benchmark, net, in sample (1963-2012). A fair forward figure is 0% to 1%. On the best data within reach
   (Sharadar, 27 years) the desk's bar detects 3.0% a year at 80% power. A real effect of the expected size would
   pass about one time in four.
2. **Live products do not show it.** The US quality ETF (XSHQ) is behind the plain S&P SmallCap 600 since 2017:
   7.92% against 8.46% a year to 31 December 2025.
3. **It does not serve the return-seeking part.** It is small-cap market exposure: beta about 1 to small caps,
   volatility 20% to 22%, published falls of 55% to 60% in 2007-09. Levering it is not supportable: at 1.5 times a
   55% fall leaves 17.5% of equity, and the margin call comes at a fall of 52% (at 2 times, at 29%).
4. **A hand-built book starts behind a fund:** spreads, yearly tax on realised gains, delisting work, an unconfirmed
   live broker. Funds for the same tilt cost 0.14% to 0.39% a year.

## What the owner can do instead

- **If small-cap exposure with a quality tilt is wanted,** UCITS funds supply it. Verified to exist, with fees:
  Invesco S&P SmallCap 600 (IE00BH3YZ803, 0.14%, swap-based; the index admits only companies with positive
  earnings), iShares S&P SmallCap 600 (IE00B2QWCY14, 0.30%), L&G Russell 2000 US Small Cap Quality (IE00B3CNHJ55,
  0.30%), Avantis Global Small Cap Value (IE0003R87OG3, 0.39%, value plus profitability, global, active). This is
  an allocation choice. It needs no test and proves nothing. Tax treatment in Germany was not verified.
- **For the return-seeking part,** the evidence points elsewhere: stated market exposure sized on purpose
  (benchmark plus T-bills, leverage as a risk decision, `DECISION.md` section 4) and the momentum books, once they
  are rerun on data that includes dead companies.

## One narrow question that is decidable (optional, needs approval)

**Does a simple "junk" flag, known at the filing date, predict that a small company fails?** It is not a profit
test and computes no return. It would decide whether an exclusion rule is worth carrying into later stock tests,
and it exercises the new fundamentals data.

| Item | Draft |
|---|---|
| Economic reason | The published quality effect sits mostly in the stocks to avoid (Novy-Marx, table A1; Asness, Frazzini, Pedersen 2019, table 14). Failures are where a long-only book can use that. |
| Data | In the store: `ext/sec_fundamentals` (as-filed values, filing dates, 8-K items, SIC). No prices. |
| Universe | 10-K filers with public float of 75m to 2bn USD, not SIC 6xxx, filings of 2012 to 2023. |
| Signal | One, fixed: cash-based operating profit over lagged total assets (Ball et al. 2016), first-filed values. "Junk" = lowest 30% within the filing year. Exact formula and missing-value rule to be written before approval. |
| Outcome | An 8-K item 1.03 (bankruptcy) or 3.01 (delisting notice) within 24 months of the filing date, with no item 2.01 before it. |
| Comparison | Failure rate of the junk group against the rest, by year; companies as clusters. No grid. |
| Periods | Development: filings 2012-2017. Locked: 2018-2023. Outcomes to 2025. |
| Falsifiers | Rate ratio below 1.5 in development; or locked ratio below half the development excess; or the result disappears when 3.01 notices that were later cured are removed. |
| Power | About 3,500 distinct small filers. At an assumed base rate of 4% (not measured) the smallest detectable difference is about 2 percentage points (ratio about 1.7) at 80% power. To be recomputed from the measured base rate before approval. |
| Limits | No delisting returns, so nothing about money lost. Item 3.01 is a notice, not a delisting. Third-party data until the SEC check is done. |
| Effort | 2 to 3 days, no cost. |

A pass does not justify a small-cap book. It justifies one pre-registered "exclude junk" variant, counted as a
trial, inside the later survivor-free rerun of the momentum books. If the owner sees no use for that, skip this.

## What would reopen the line

1. **Survivor-free data arrives for another reason** (the momentum rerun, or Bloomberg), and the owner wants a
   small-cap test anyway. Then the form to consider is **value plus profitability**, not quality alone: published
   +3.9% a year net, information ratio 0.80 (Novy-Marx, small caps, 1963-2012). At half that size 27 years give 53%
   power; at full size 98%. It needs its own evidence file first; value's good years are in that sample.
2. A new, independent, net-of-cost, long-only small-cap quality study on data after 2012 that shows 3% a year or
   more over an investable index. None was found.
3. The quality ETFs pull clearly ahead of their plain indices over ten or more live years.

## Decisions for the owner

| # | Decision | Lead's view |
|---|---|---|
| 1 | Accept "no return test; allocation choice" as the verdict for this line? | Yes. |
| 2 | Approve the optional failure-prediction question? | Optional. Only if an "exclude junk" variant in later stock tests is of interest. |
| 3 | **Data purchase.** Sharadar bundle: 499 USD a year, or 69 USD a month (828 USD over a year), full history from 1998, dead companies included, personal use. | Not for this line. Decide it with the momentum rerun (`DECISION.md`, open decision 5). Before paying: check last prices of dead companies, and the licence clause on use with an AI assistant. |
| 4 | **SEC contact address.** The SEC serves automated requests only with a contact e-mail in the header. Supply one, so the Hugging Face copies can be checked against the SEC's own archives (SHA-256, then 50 filings)? | Yes, if the fundamentals are to be used for anything. Without it they stay "third-party, unchecked". |
| 5 | **Benchmark,** if the line is reopened: an investable S&P SmallCap 600 UCITS fund net of fees, in EUR, with the same-universe value-weighted portfolio beside it; Russell 2000 for information only. Which fund? | Fix it at reopening. The 0.14% fund is swap-based; the 0.30% fund is the alternative. |
| 6 | **Bloomberg.** Specify the pull now (`EVIDENCE.md`, data section), in the order S&P 500 and Nasdaq-100 members, then S&P 600? | Yes. Every field still has to be checked at a terminal. |
