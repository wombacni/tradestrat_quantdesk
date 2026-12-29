# momentum-r03: specification of the panel from the bought prices

Lead, 29 December 2026, before anything was built. Settings and all assumptions: `config/research/sharadar_panel.yaml`. The builder follows this text, the checker recounts from this text with own code. Statistics only leave the program (licence, `data/sharadar.md`).

**Out:** `$QUANTDESK_STORE/ext/sharadar/panel/`

| File | One row | Columns |
|---|---|---|
| `days/<year>.parquet` | line and day | `date`, `sec` (permaticker), `ret` (total return since the line's last row: closeadj over closeadj), `price` (closeunadj), `usd` (close x volume, both split-adjusted), `mark` (bits), `member` (S&P 500 that day), `primary` (the company's line in force), `exch` (exchange of the day) |
| `lines.parquet` | line | `sec`, last symbol, `company`, `common`, SIC code, REIT and blank-cheque flags (SIC 6798, 6770), first and last day in the panel, `ended` (true if it ended by 31 December 2021 by the file's own dates) |
| `ends.parquet` | ended line | `sec`, last day, reason, what was paid as a share of the last close, the return under each table, whether the payment was known, not believed or missing |
| `checks.json`, `meta.json` | | counts and results of the checks; hashes of source files, config and code |

**Rules**

1. *Lines.* All of `stocks` whose category begins "Domestic Common", and every S&P 500 member of another category. A line is a permaticker, never a symbol. No day after 31 December 2021 is read; an ending is booked only if the last day lies before 31 December 2021.
2. *Company.* Lines with the same CIK are classes of one company. `primary` as in the config: the class with the highest median dollars traded over the last 63 sessions, decided at the last session of a month with data to that close.
3. *Member.* From `sp500`: additions and removals by their effective date, started from the first quarterly list; checked against every later quarterly list. On the day of removal a line is no member. Compare with the store's own `meta/sp500_membership.csv` (1996 on, other source): share of member days that agree, by year; days between the two dates of the same event.
4. *Exchange of the day.* From the last exchange backwards through `exchangefrom` and `exchangeto` (the name stands in `contraname`).
5. *Marks* as in the config. `spike` needs the next day's price: it is known one session later and may not be used for a signal or a fill on the day itself. A signal on day t may use `jump`, `huge`, `no_volume`, `otc` of t and `spike` of days before t.
6. *Endings.* The reason from `actions` in the window; cash and shares add up; for shares the buyer's `closeunadj` on the last day; where the holder could choose, the lower of the believable choices. More than one reason: bankruptcy before regulatory before payment before merger without terms before voluntary. No action: `deal_pattern`, then `distress`, then `good_standing`, then `unknown`. The return is booked on the session after the last price.
7. *Known faults to measure, not to hide:* `closeadj` has three decimals (share of days on which rounding exceeds 0.1%, by year, for shares above 2 million dollars a day); category, SIC code and CIK are today's; dividends a day late.

**Checks, fixed before the first run**

- **Look-ahead.** Build again from raw files cut at 30 June 2004 and at 30 June 2013: `member`, `primary`, `mark` (without `spike` of the last day), `exch`, `price`, `usd`, `ret` of all earlier days must be the same.
- **Members.** 500 to 505 lines a day; share with a price; number of ended members by reason and year.
- **French.** Equal-weighted monthly mean of all lines against his equal-weighted averages (`quality.py`, part C), in four steps, all shown: S0 as `quality.py` does it; S1 endings booked by `sharadar_reason_v1` (and `strict`, `last_price` beside it); S2 a line ends when it leaves the exchange, paid the first close with volume over the counter within ten sessions, else the loss in the config; S3 only lines trading on an exchange at the end of the last June, without REITs (his choice of companies). **Passes** if at S3 the mean gap is within 0.10 points a month in each of the first three spans. If it fails, the gap is split by last month's price (under 1 dollar, 1 to 5, over 5), by exchange and by volume at the month end, and reported as it is; no rule is changed to make it pass.
- **Equal weight of the 500** (set anew after the close of the third Friday of March, June, September, December) against the fund RSP (table `funds`) from May 2003: gap a year after adding back 0.40 points of fee, daily correlation.
- **Every total balances:** lines in, lines out, rows by year, ends by reason.
