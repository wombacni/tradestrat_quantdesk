# reversal_lowturn: result (23 December 2026). Tier C, falsified

Reader: reader-sonnet-reversal_lowturn. Figures are net of 5 bp a side unless said; Sharpe is excess of the T-bill.

**The rule.** Each month end, among S&P 500 stocks take the fifth (or two fifths) with the lowest share turnover. Of
those, buy the fifth that did worst in the last month against their industry, with the three-day moves around results
filings taken out. Fill at the next close, equal weights, long only. Two cells, averaged.

**Expected.** Sellers in quiet stocks push prices too far and they come back over weeks. Prior: 0.60 that the ranking
works since 2019, 0.35 that the book beats its baseline at double cost.

**Came out.**

| a year, Sharpe | 2011-2018 (flattered) | 2019-2026 |
|---|---|---|
| book | 10.6%, 0.75 (10 bp: 9.6%) | 12.7%, 0.57 (10 bp: 11.6%, 0.52) |
| same quiet stocks, equal weight (baseline) | 11.7%, 0.86 | 12.2%, 0.58 (10 bp: 12.0%) |
| plain reversal, no turnover cut | 5.6%, 0.34 | 12.7%, 0.46 |
| SPY | 11.1%, 0.77 | 15.6%, 0.70 |

- Monthly rank correlation of the signal with next month's return among the quiet two fifths: 0.008 (t 0.9) in
  development, 0.0035 (t 0.4, 95% -0.017 to 0.024, 96 months) since 2019. Nothing in months two and three either.
- Book minus baseline, mean month since 2019: +0.07 points at 5 bp (t 0.7), -0.003 points at 10 bp (95% -0.16 to
  +0.15). The cells disagree: cut 0.2 earned 13.9% against 12.0%, cut 0.4 11.5% against 12.4%.
- Largest loss -37% (baseline -37%, SPY -34%). Alpha against seven factors -2.2% a year (t -0.8).
- In the 20 months with VIX at 25 or more the rank correlation was 0.049 (t 1.7) and the book led by 0.6 points a
  month; outside them it lagged. The paper's reason predicts this, but it is one reading among many.

**Costs.** The book trades 20 times its value a year (buys and sells), 0.99% a year at 5 bp; the baseline 0.14%.

**Replication** (plain large-stock losers only, gross, no industry, turnover or results step). French's big losers
against big stocks, 1926 to 2026: +0.09 points a month (t 1.05; 2001 to 2021 -0.09, from 2022 +0.07), and it includes
the first day's bounce. Open Source Asset Pricing's loser decile with the first day left out: +0.01 points (t 0.07;
from 2022 -0.70); with that day, +0.26 (t 1.9).

**Verdict.**
- Falsifier 1 (rank correlation not positive): not met, but the figure is indistinct from zero.
- Falsifier 2 (book not above the baseline at double cost): **met**, by 0.003 points a month. A hair; the honest
  reading is "no difference".
- Tier C (cap B). Criteria failed: 3 (alpha t -1.10 against the baseline, needed 2), 4 (deflated Sharpe 0.90, needed
  0.95), 6 (no replication). Not shown: 9. Passed: 1, 2, 5, 7, 8.

**Check.** Own code matches the development headline, baseline, plain book and rank correlation. Turnover does not
jump at splits inside the 63 sessions. Share counts and filings are used from their filing and acceptance dates.
Caveat: the ticker-to-company table reaches up to 400 days past the decision day. It changes no price or return, but
can change which share count, industry and filings a stock gets, so which names are held (about 1% of member months;
in development 97% the same names and under 0.2 points a year without it). Not rerun on the locked period.

**Technical.** Before the read: the delisting and whole-share rows carried a purpose a locked panel refuses, which
would have crashed the run after the read was logged. Fixed in `report.py` (commit aa3b013), no number changed. The
run's own tier step failed (it passes locked books as development evidence); the tier was computed afterwards
(`finish_reader.py`, `result_tier.json`).

**What the test does not show.** It does not show that reversal in quiet stocks is absent: eight years with about 5%
tracking error cannot detect the 0 to 2 points a year expected. It says nothing about small stocks, about the short
side, or about daily trading. Industries are filing codes, not the paper's 49.

No second version is named: the one in the pre-registration (hold three months) was conditional on the ranking
lasting into months two and three, and it did not.
