# osap: Open Source Asset Pricing (Chen and Zimmermann), October 2026 release

- Source: https://www.openassetpricing.com/data/ links to
  https://huggingface.co/datasets/OpenSourceAP/CrossSection, branch `Data-Release-2026.10`.
  Retrieved 2026-12-22, public files, no account.
- Licence: CC BY 4.0 (dataset card); cite Chen and Zimmermann (2022), Critical Finance Review.
- On disk: `ext/osap/raw` (31 files, 1.7 GB), `clean` (23 return tables, `signaldoc`, `_tables`).

| Clean table | Content | Range |
|---|---|---|
| `ls_op_monthly` | 212 predictors, original-paper long-short, wide | 1926-01 to 2025-12 |
| `ports_op` | original-paper portfolios and LS, with firm counts | same |
| `ports_deciles[ew,vw]`, `ports_quintiles[ew,vw]` | alternative sorts | same |
| `ports_ff93style`, `ports_liqscreen_*`, `ports_holdper_1/3/6/12` | variants | same |
| `daily_predictor[vw]`, `daily_ctspredictor{decile,quintile}[vw]` | daily portfolios | 1926-01-02 to 2025-12-31 |
| `signaldoc` | 331 rows: authors, publication year, sample years, predictability class | |

Returns are converted from percent to decimal; monthly dates moved to calendar month end.

Not downloaded: firm-level signals `Predictors.parquet` (1.93 GB, optional). The dataset card says
it has 209 predictors keyed by CRSP `permno` and month, and omits Price, Size and short-term
reversal (WRDS account needed for those). It holds no prices or returns, and we have no map from
`permno` to tickers, so it cannot be joined to our price store. The file was not opened.

## Timing, survivorship, adjustments

- Publication lag: the October 2026 release ends December 2025, about 10 months. 17 signals end
  earlier (5 by 2022; OptionMetrics ones are frozen at the 2023 release). Roughly annual releases,
  with code fixes that change history (26 of 212 predictors revised non-trivially this time).
- Built from CRSP (v2, CIZ) and Compustat. Delisting treatment not stated in the files read.
- **Lag 0 in our terms.** Signals are dated as available at the end of a month, and the return of
  the next month starts at that same close (dataset card). For price signals (momentum, reversal)
  this cannot be moved to lag 1 from portfolio returns.
- Gross of costs; many are equal weighted and live in micro caps; short legs ignore borrow. Mostly
  not tradable by a retail account.
- "Clear" predictors were significant in their papers. In-sample months (to `SampleEndYear`, and
  publication `Year`) are not independent evidence.

## Checks (protocol section 7)

- Duplicates (signal, portfolio, date): 0 in all 22 long tables.
- Gaps: 16 of 212 long-short series have missing months inside their range (most: AdExp 106 of
  846, DivOmit 41 of 1,195). GP daily against SPY dates from 2000: 0 missing, 0 extra.
- Zero or negative prices: not applicable. Jumps: 512 of 175,529 monthly long-short values above
  25%. Some portfolios hold one stock: the largest value, 1,625% in IO_ShortInterest port 09 for
  2021-01, is one firm. Always read `Nlong` and `Nshort`.
- Stale runs: no long-short series has 5 zero months in a row.
- Consistency: wide LS file equals the LS rows of `ports_op` exactly (175,529 cells); decile LS
  equals port 10 minus port 01 (BM, 1e-15); GP daily legs compounded to months differ from monthly
  legs by 0.2 bp median, 112 bp at most.
- Second source: that 2021-01 value (16.2505) equals the GameStop monthly return in our price store
  (16.2505): one instrument-month only. Against French on the same sorting variable (different
  breakpoints, so no exact match): short-term reversal EW decile LS, 1,199 months, correlation
  0.972; 12-month momentum VW decile LS, 1,188 months, correlation 0.905. Daily: VW continuous
  decile LS against French daily VW sorts, 26,000 days: momentum 0.768, size 0.839 (from 2000:
  0.831 and 0.584; construction differs). Lead and lag correlations are at most 0.14, so no date
  shift. These confirm identity and dating, not values to the basis point.
- Time zone: US exchange dates. Delisting coverage: not verified.

## Reproduced published number

Novy-Marx (2013), gross profitability, Table 2: high minus low value-weighted quintiles 0.31 percent
a month, t = 2.49, July 1963 to December 2010. Opened:
https://www.johnhcochrane.com/s/Novy_marx_OSoV.pdf (author's manuscript copy).

`ports_op`, signal GP, LS, 570 months: 0.306 percent, t = 2.41. Difference -0.004 and -0.08
(independent replication with a later vintage).

## Use

```python
import loaders_factors as L
L.osap_signaldoc()
L.load_osap_ls(as_of="2026-12-31")             # assumes a 10-month lag
L.load_osap_ports("Mom12m", variant="decilesvw")
L.load_osap_ports("GP", daily=True)
```

Build: `python -I scripts/nl/data/build_factors.py osap [--refresh]`.

## Not to be used for

Live signals (stale by up to a year); net-of-cost or capacity claims; choosing signals on post-sample
performance and then testing them on the same months; stock selection (no stock identifiers usable).
