# us_panel: the checked daily panel of US stocks

Store: `data/store/ext/us_panel/` (0.4 GB). Built 24 Dec 2026 from [alpaca_daily](alpaca_daily.md),
[us_smid_universe](us_smid_universe.md) and the daily store. Status: ready, with the limits below. **Never in git,
never on the site** (the bars are licensed for personal use). No strategy was tested. All figures are measured.

**This is the way to read `ext/alpaca_daily` for a test.** The raw files need decisions (which close, which split,
where a series ends, what a delisting pays); here they are made once, written down and versioned.

```python
from quantdesk import us_panel
p = us_panel.load(["sp400", "sp600"], start="2017-02-01", lookback=252, extra=["SPY", "IJH"])
p.close          # total-return level: signals and returns     p.price    # as traded: price filters, order sizes
p.member         # on a list that was public that day          p.suspect  # do not signal or fill on this close
p.dollar_volume  # traded dollars                              p.version  # write it into the register
p.delisting("by_reason_v1")   # the `delisting=` argument of the bench engine; "flat_30" and "strict_v1" beside it
```

Build: `python scripts/data/us_panel.py build` (45 seconds, no network), then `report`. `load` stops if the files it
was built from have changed. Settings and assumption tables: `config/us_panel.yaml`. Code: `quantdesk/us_panel.py`.

## What was wrong in the raw files, and what the panel does

| Fault | Extent | Here |
|---|---|---|
| Dead stocks carried on without volume at the last price, some until another company took the symbol (SanDisk: 76.18 from May 2016 to 2025) | 147 series by more than 60 days, 4,389 member days of 8.0 million | the series ends with its last traded day |
| Splits counted twice, on the wrong day or not at all; spin-offs before 2020 ignored (Yum 2016: -30% for a day of -2%) | the return used differs from the vendor's by more than 1% on 433 stock-days in 282 names | decided per day from the vendor, the published action and the daily store; list in `decisions.parquet` |
| Old shares cancelled in a bankruptcy, new ones under the same symbol (Gulfport 2021: +52,600%) | 46 days | no return on that day, marked |
| Wrong closes, mostly March 2020 | 2,130 days where a third source sides with the daily store, 292 from minute bars | replaced; what cannot be checked is marked |

No single source is right everywhere: the daily store shows Beauty Health at +1,914% on a day of +0.7%. So nobody is
trusted alone where two can be asked. Where they differ and nothing else decides, the smaller move is used (936 days):
a missed or doubled event makes a huge false return. This choice can hide a real move on such a day.

## Checks

| Check | Result |
|---|---|
| S&P 500 members, return against the daily store (another vendor) | 1,247,298 days, 25 differ by more than 2% |
| Equal weight of all S&P 400 and 600 members against the funds IJH and IJR, 2017 to 2026 | 2023: 16.1% against 16.4 and 16.1; 2019: 23.0% against 26.1 and 22.8; 2022: -13.4% against -13.1 and -16.2. Every year looks like the index, 2020 and 2021 above it (small stocks led) |
| Price paid in cash takeovers against the last close | 594 deals, median +0.02% |
| Nothing later changes an earlier day | tested on a made-up store (`tests/test_us_panel.py`) |

## Why a series ends

2,172 series ended. From July 2020 the action feed is complete; before, it holds no mergers.

| Reason | Series | `by_reason_v1` | Evidence |
|---|---|---|---|
| cash_merger | 603 | what was paid (594 known), else 0 | action feed |
| stock_merger | 304 | shares and cash received at the buyer's price (216 known), else 0 | action feed |
| renamed | 140 | 0 | action feed |
| deal_pattern | 455 | 0 | ten last closes within 3%: a deal about to close |
| good_standing | 314 | 0 | last price at least 5 dollars and half its half-year high |
| distress | 279 | -55% | below 1 dollar or down 70% in half a year |
| unknown | 76 | -30% | the rest |
| worthless | 1 | -100% | action feed |

`good_standing` and `deal_pattern` rest on this measurement: of the 850 series that ended in good standing since July
2020, 745 are deals or renames in the feed, 40 sat still, and the 65 without an entry include known takeovers
and renames (Cabot, CBS, Discovery, HCP). None is marked worthless. The flat -30% of earlier tests of this desk charged a
loss on every one of them. -55% and -30% are the published averages for failures (Shumway 1997, Shumway and Warther
1999), not measured here. Show `flat_30` or `strict_v1` beside the headline.

## Known limits
- **`suspect` on whole-market days:** on 12 Aug 2019 and 9, 12, 16 and 18 March 2020 the panel marks almost every
  close as doubtful. These look like real market-wide moves. It affects every test that respects the flag; small in
  `chart_patterns`, where it was found. Not changed: the owner decides.
- **Look-back:** the data begin on 2016-01-04, so a 252-session signal starts in 2017; `load` refuses an earlier start.
- **Quarterly lists.** They count from about 60 days after the quarter end (their filing date); lists before September 2019
  are reconstructed and count from the quarter end. A company taken over stays a member until its last trade.
- 601 falls of more than 20% against the market before July 2020 have one source only and may be spin-offs. They are
  marked in `suspect`, not changed; 343 of them are in the first quarter of 2020 and mostly real.
- A bankrupt share keeps its last stub price until the new share appears: a holder loses a few cents too little.
- A renamed company can have two columns (CREE and WOLF) with the same prices. The lists name one of them at a time; a
  rule that ranks all columns, members or not, would count it twice.
- `volume` and `dollar_volume` include extended-hours trades (about 1% on the median stock).
- `open`, `high`, `low` are the vendor's, scaled; on days with a replaced close they can lie on the wrong side of it.
- Under Armour 2016 (two share classes, swapped symbols) is set by hand: `known_returns`.

## Do not use for
S&P 500 or Nasdaq-100 membership (use the daily store); anything before 2016; publication of prices or series.
