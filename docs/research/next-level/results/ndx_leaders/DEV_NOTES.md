# ndx_leaders: developer's notes (23 Dec 2026)

**Built.** `scripts/nl/tests_ndx_leaders/`: `rule.py`, `stock_join.py` (store plus delisted set), `data.py`,
`report.py`, `foreign.py` (five countries), `published.py` (OSAP), three runners, 34 tests on made-up prices.
Constants: `config/research/ndx_leaders.yaml`. `intl_loader.py` is copied unchanged from the local branch
`research/technical` (`scripts/nl/data/loaders_intl_stocks.py`). Imported from `tests_mom_div`: `stockpanel.py`,
`nyse_calendar.py`, `price_corrections.yaml`.

**Development run.** Data check and look-ahead probe (11 signals) passed before any performance. 17
configurations, run three times with identical numbers (a cost label, then a column for the readers' code): 51
registry rows.

**Ambiguities and how I read them.**
- Split repair as frozen (within 1% of a whole ratio) leaves three real 2-for-1 days unrepaired in delisted-set
  series: CERN 27 Jun 2011 and 1 Jul 2013, DISCA 7 Aug 2014 (false moves near -50%). No board or plain book held
  them on those days; the equal-weight row carries them (about -0.6 points each), and their scores afterwards.
  A wider tolerance would need an amendment.
- Eligible names at year ends 2013 to 2018: 80, 76, 80, 89, 95, 98, below the pre-registration's count (81 to
  100): share classes, the price floor, and the delisted set's nulled closes, which break "505 in 510" for four
  names from October 2014 to July 2016.
- Plain momentum takes the last close on or before d-21 and d-252 (gaps up to 5 sessions).
- Parent: this test's code, checked against `momentum_rotation.rotation_weights` at lag 1; it starts at the month
  end before 1 Feb 2013.
- A member interval uses the store if its file has any close inside it, decided on whole files (dates only).
- No held series ended in development: the 0% delisting rows were not needed.
- Foreign set: a hole missing from `holes.csv` counts as "unknown" (-30%) instead of stopping the read.
- Deflated Sharpe is on this test's 17 trials; adding the parent's 36 is the lead's to apply. No whole-share run.

**Loaders tried before any read** (shapes, dates, hole list; no score, weight or return): all four sets. This
found and fixed one crash (SPMO absent before 2015).

**For the reader** (after the code is committed; `H` = the frozen hash, `PY` = the venv's python):

```bash
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
$PY scripts/nl/tests_ndx_leaders/run_locked.py --reader "<name>" --hash $H --check    # then without --check
for S in ndx_survivors_2007_2012 sp500_members_2002_2026 large_stocks_five_countries osap_residual_momentum_1930_2025
do $PY scripts/nl/tests_ndx_leaders/run_replication.py --set $S --reader "<name>" --hash $H --check; done
# then each set once without --check
```

Falsifier 2 needs the two `dev_*_daily.parquet` files in `data/store/nl_results/ndx_leaders/`.
