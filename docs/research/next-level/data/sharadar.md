# sharadar: US prices from December 1997 with the vanished companies

Bought by the owner on 29 December 2026 (plan "Prices", full history, monthly; he goes on paying). Loaded the same day by a one-off job of the private repository, sums compared, the copy there deleted. Store: `data/store/ext/sharadar/`: `raw/*.zip`, `provenance.jsonl`, `clean/{stocks,funds,actions,sp500,tickers}.parquet` (1.2 GB). Code: `scripts/research/sharadar/` (`full_load.py`, `clean.py`, `quality.py`).

**Never in git, never on the site.** By the licence a hosted AI service sees limited excerpts only: programs print statistics, no table, no history of a security. If the subscription ends before twelve paid months the files go within 30 days, after twelve they may stay. Results may be kept and shown.

**Status: checked, good for rules held for weeks or months, from 1999 on. Closed for returns of any rule until a plan is frozen:** 1999 to 2015 of smaller and of vanished companies have never been read here, and they are read once a rule.

| Table | What |
|---|---|
| `stocks` | 45.8 million days; open, high, low, close and volume adjusted for splits, `closeadj` for splits, dividends and spin-offs, `closeunadj` as traded; 31 December 1997 on |
| `funds` | 16.1 million days of funds, living and ended |
| `actions` | splits, dividends, spin-offs, takeovers with cash or shares paid, bankruptcies, delistings with the reason, changes of symbol |
| `sp500` | every member by quarter since 1998, additions and removals since 1957 |
| `tickers` | all securities; symbol, permanent number, kind, exchange, first and last day |

Not in the plan: accounts, market value. Size has to be judged by dollars traded.

## Checks (`quality.py`, US common shares to 2021; no rule computed)

**A. The prices themselves.** 32.3 million days of 15,557 companies. No price of zero or less. No day is missing between a company's first and last; days without trade are carried with the last price and no volume (4 to 9 in 100 to 2010, 2 to 3 later). Prices that double or halve and come back the next day: 25 to 145 a year, **nearly all in shares nobody trades; above one million dollars a day 0 to 11 a year to 2018.** A rise above 300% on more than one million dollars a day: 0 to 9 a year to 2016. *Filter such days, do not signal on them.*

**B. Against our own panel, February 2016 to 2021.** 3,681 companies, 4.27 million days.

| | Return off by more than 0.1% | more than 1% | more than 10% |
|---|---|---|---|
| under 1 million dollars a day | 0.76% of days | 0.16% | 0.010% |
| 1 to 5 million | 0.43% | 0.06% | 0.007% |
| 5 to 20 million | 0.46% | 0.09% | 0.006% |
| over 20 million | 0.38% | 0.07% | 0.005% |
| companies that vanished by 2021 | 1.23% | 0.50% | 0.038% |

Of 277 days off by more than 10%, 146 have a third source (the daily store), which sides with Sharadar on 121. **So most large differences are faults of `us_panel`,** in 83 companies; one to take up at the next check of the data layer. 6 in 100 companies end the whole span more than 10% apart.

**C. Against CRSP** (French's equal-weighted averages, which rest on CRSP and count what a delisting paid):

| | Correlation by month | Mean gap a month | Companies here, CRSP |
|---|---|---|---|
| 1998 to 2002 | 0.998 | +0.23 points | 6,925; 6,121 |
| 2003 to 2008 | 0.997 | +0.30 | 5,572; 4,561 |
| 2009 to 2015 | 0.995 | +0.11 | 4,670; 3,691 |
| 2016 to 2021 | 0.997 | -0.01 | 4,556; 3,411 |

The gap is upward in the early years. A likely reason, not proven: here the last price stands, CRSP books the loss of a delisting; tiny shares do the rest. **A test must book an ending by its reason, on the cautious side,** as `us_panel` does (`by_reason_v1`).

## Traps
- A symbol is not a company: use `permaticker`; `ticker` in `stocks` is the last symbol. 27 symbols meant another company in our panel.
- More companies than CRSP counts: several share classes, tracking shares, units. Keep one line a company.
- 1998 has few vanished companies: begin in 1999.
- Dates of some dividends stand a day late (Honeywell, November 2022).
