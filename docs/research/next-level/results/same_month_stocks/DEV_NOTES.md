# same_month_stocks: development notes (23 Dec 2026)

**Built.** `scripts/nl/tests_same_month_stocks/`: `rule.py` (decision days, eligible set, signals, books, rank
correlations, `month_sort` for monthly portfolios), `data.py` (stock panel of `mom_div` plus `DL:<label>` columns
of the delisted set, long-history panels, checks), `report.py`, three runners, 43 tests on made-up prices;
constants in `config/research/same_month_stocks.yaml`.

**Data check.** 4,779 sessions, 168 decisions, month ends agree with the planned calendar, 241 to 430 eligible
stocks. The delisted set adds 84 series and 28 to 39 eligible names a month in 2016 to 2018 (the
pre-registration said 43 to 48, counted without the price, volume and hole rules). Probe ok for all 16 books.

**Development, 2005 to 2018.** Rule A 0.40 (-0.02 to 0.93), SPY 0.42, equal weight 0.49; rank correlation
-0.003 (t -0.4). All three falsifiers are met in development (`result.json`); 23 registry rows.

**Readings of unclear points.**
1. Dollar-volume filter: all 60 values needed, as in `mom_div`'s code.
2. A store series that ends while held: sold at its last close, 0%.
3. After the unforeseen closure of 30 October 2012 the row is dated with the real session before D.
4. Rank correlation: the two cells averaged within a month, then over months. Rule A against the off-season
   book: daily net returns compounded per complete calendar month.
5. Lag 0: the first fill lies one session before the window and is not reported.
6. Delisted set: used where a member has no store close on any member day (after the audit's recoveries); cut
   at the member's last day. Where the set's build nulled a close (eleven dates), dollar volume is the last
   close times the day's volume. The closes of 29 November 2013 are null, so the set has no November or December
   2013 return: its names are out of the November and December books of 2014 to 2018. Marked days remove a month
   from the signal only.
7. Long history: OSAP decile 05 of `MomSeasonShort` is empty in June 1933 (mean of the other nine); French
   `Rubbr` has no return from July 1943 to June 1944 (not eligible then, nor five years after in those months).
   These panels carry returns as an extra; their prices are a calendar only.

**For the reader** (after the code is committed; `QUANTDESK_STORE` set; `<hash>` =
`bdd645b2335c474b3f459946eea8129447b275316ea9f6be89e73cbf58e5169f`):

    python -m pytest -q scripts/nl/tests_same_month_stocks
    python scripts/nl/tests_same_month_stocks/run_locked.py --reader "<name>" --hash <hash> --check
    python scripts/nl/tests_same_month_stocks/run_locked.py --reader "<name>" --hash <hash>
    python scripts/nl/tests_same_month_stocks/run_replication.py --reader "<name>" --hash <hash> --check
    python scripts/nl/tests_same_month_stocks/run_replication.py --reader "<name>" --hash <hash>

The locked run takes about 40 minutes and 3 GB. Robustness rows carry the panel's purpose; their note says so.
