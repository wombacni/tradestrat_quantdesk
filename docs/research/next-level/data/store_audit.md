# Store audit: what `data/store` can and cannot support

Retrieved and measured 2026-12-22. Store data ends 2026-12-11. No strategy performance was
computed. Rebuild: `python scripts/nl/data/build_store_audit.py` (tables in
`data/store/ext/store_audit/clean/`). "Judgement" marks an opinion; the rest is measured or cited.

## Sources used for the checks

| source | what for | terms |
|---|---|---|
| Wikipedia S&P 500 and Nasdaq-100 pages and company pages (API) | changes, names, fates | CC BY-SA |
| Press releases cited there (prnewswire, globenewswire, ir.nasdaq) | membership dates | not read |
| `github.com/CNuge/kaggle-code`, IEX daily S&P 500 prices 2013-02 to 2018-02 | second price source | not stated |
| SSGA NAV history, FRED SP500, DJIA and VIXCLS | ETF and index check | not read |
| SEC filings, company releases, one news page (links in the tables) | wrong series, spin-offs | not read |

`spglobal.com/spdji` (403), `eepower.com` (403), `investor.axcelis.com` (403) and a few news sites
refused; they were not retried.

## Coverage

6,149 daily series; with data in 2000: 1,761; 2005: 2,211; 2010: 2,723; 2015: 3,359; 2020: 4,254.
`coverage_by_class` has first dates by class. Median first date: sector ETFs 2000, country ETFs
2002, industry and bond ETFs 2006-07, commodity and currency ETFs 2007, VIXY 2011. There is no FX
spot series. 159 of the 160 configured ETFs have a file (SPLG has none).

Intraday: SPY and QQQ, 2,752 sessions each from 2016-01-04, no missing day, median 390 bars
(210 on early closes), times are New York. `^GDAXI` 3,345 sessions from 2013-10-01, median 510
bars, one missing day (2014), Berlin time, a Dukascopy CFD and not the index.

## Survivorship

Share of point-in-time members with a price (annual mean of month ends):

| year | 2000 | 2005 | 2007 | 2010 | 2015 | 2020 | 2025 |
|---|---|---|---|---|---|---|---|
| S&P 500, as resolved | 49% | 56% | 61% | 69% | 77% | 91% | 97% |
| S&P 500, wrong series out, recoveries in | 49% | 56% | 62% | 69% | 79% | 91% | 97% |
| Nasdaq-100, as resolved | | | 57% | 60% | 69% | 89% | 98% |

* Only 6 series end before 2026 (24 before 2026-12-11). Delisted companies are essentially absent;
  many names delisted in 2026 have a single row, so their whole history is gone.
* Missing: 474 S&P intervals, 96 Nasdaq-100 intervals (`missing_members.csv`, with dates).
* Why (random 60 missing S&P names, `missing_sample60.csv`, cited): 50 acquired or merged, 3
  bankrupt, 3 taken private, 1 split, 1 delisted, 1 renamed and still listed, 1 not determined.
* Exit side: of 606 S&P departures since 2000 only 24% have a close in the next 60 days (7% for
  2000-07, 21% 2008-15, 37% 2016-21, 52% 2022-26). Nasdaq-100: 55% of 209.
* Data check, equal-weight average of priced members minus RSP per year: +3.8% (2004), mean +2.4%
  (2004-07), +1.7% (2008-15), +0.9% (2016-25), range -0.4% to +3.8%. This is the direct estimate
  of the level bias (monthly rebalancing against RSP's quarterly and its fee add some noise).
  Against the French market the gap swings -12% to +18% (size effect): not a bias estimate.

Effect on stock tests (judgement): any long-only result on member lists is too high by roughly the
gap above. Reversal (buy losers) is inflated most, because losers that went to zero are absent.
Momentum: long-only level too high; the long-short spread is probably too low, since the losers
left in the data are those that recovered. Low volatility: the failed high-volatility names are
missing, so low minus high is probably too low and both legs' levels too high.

## Wrong-company series

All 1,449 member intervals were scanned (`wrong_company_scan.csv`: late start, dollar volume,
zero volume, gaps, name against the index member's name): 879 fine, 556 no data, 11 wrong, 3
suspicious (JPM, T, USB hold the legal successor).

| label (interval) | the file holds | do |
|---|---|---|
| EP (1999-2012) | Empire Petroleum, not El Paso | drop |
| VIP (NDX 2013-15) | Vulcan Infrastructure | use VEON |
| CCU (to 2008-07) | Cervecerias Unidas, not Clear Channel | drop |
| CSR (to 2000-06) | Centerspace, not Central and South West | drop |
| WEN (to 2008-09) | Triarc | drop |
| CNC (2001-12 to 2002-07) | Centene, not Conseco | drop |
| PARA (2022-25) | Parabolic Technologies | use SKYD |
| CB (to 2016-01) | ACE (verified: 101.68 against Chubb's 95.14) | member only from 2010-07 |
| JCI (to 2016-09) | Tyco (30.59 against 35.60) | it is Tyco |
| DD (to 2017-08) | Dow (54.91 against DuPont's 74.55) | it is Dow |
| PLD (2003 to 2011-06) | AMB (32.93 against 15.21) | drop |

**Added 24 Dec 2026, missed by the scan:** SW. The membership is right (from 2024-07-08), but the file's rows before that
day are the thin over-the-counter line of Smurfit Kappa (60.5% of days without a price change), so every look-back to
mid-2025 was false. Dropped on reading (`config/price_corrections.yaml`).

GENZ is already dropped by `config/ticker_changes.yaml`. The scan cannot see every legal-successor
splice that keeps name and ticker.

**Recoverable history** (`recovery_map.csv`), worth adding to the ticker map after review: same
closes as IEX: PX=LIN, DWDP=DD, ARNC before 2016-11=AA, MYL=VTRS, CBS=SKYD, EQR=VMRK. By filing:
DOW before 2017-09=DD. Inferred from rename and price level: PARA=SKYD, ATGE=CVSA, VIP=VEON,
CCE=CCEP, NCR=VYX, HANS=MNST, RIMM=BB, UAUA=UAL. ERIC and VOD have no file and no failure record.

## Bad prices (members and ETFs)

`bad_price_ranges.csv`: exclude 19 rows, caution 213.

* Spin-off adjustment wrong (exclude the day): DHR 2016-07-05 (store +61%, implied +2%), XRX
  2017-01-03 (+38% / +10%), EXPE 2011-12-21 (-34% / -3%), VTR 2015-08-18 (-24%, at least -13%),
  JCI file 2007-07-02 (-53%, at least -31%). Not verified: DD 2019-06-03, DLX and ETN 2001-01-02,
  CNP 2002-10-01. This list came from a screen, so smaller errors may remain.
* CPER bad prints (2014-12-04/05, 2015-02-02/03) and thin trading 2012-18; `^VIX` 2026-02-06 is
  20.37 in the store, 17.76 in FRED VIXCLS.
* 194 days where the raw/adjusted factor steps by more than 8% without a normal split. There
  `close_raw` may not be the traded price. Dollar volume must use adjusted close times volume.
* Members and ETFs: no duplicate dates, no hole against the SPY calendar between a file's first
  and last date, one non-positive price (WBD stub). Stale runs, apart from EP and PARA, are T-bill ETFs
  (real) and thin early ETFs. Daily files carry dates only.

## Cross-check

* IEX, 429 tickers, 525,672 instrument-days: raw close within 0.1% on 94.7%, or off by exactly a
  split factor, 99.3%; daily return within 10 bp on 98.4%, within 1% on 99.7%. 167 days differ by
  over 5%; the large clusters (2014-10-30/31, 2017-09-14/15) are reversals in the IEX file, not
  the store. A seeded sample of 200 is in `crosscheck_iex_sample.csv`.
* SPY, XLK, XLE, XLF close against NAV: median 2 to 4 bp. `^GSPC`, `^DJI` equal FRED (2,506 days).
  VIX differs from FRED VIXCLS by over 0.5% on 11 of 6,780 days. Alpaca last minute against Yahoo close:
  median under 1 bp.
* Published number: S&P 500 price return 2008, -38.49% (Wikipedia table), store -38.49%. Total
  return -37.00% published, SPY adjusted -36.79% (fund, not index).
* ETFs other than the four SPDRs had no independent source that was tried.

## Membership files

* S&P file against Wikipedia since 2000: 691 of 769 events matched; 73% same day, 86% within 1,
  95% within 3, maximum 19. Against press releases: 39 of 45 exact, 42 within 1 day, worst -5.
* Nasdaq-100 against releases: 125 of 127 exact; CSX and KLAC 2016 are 6 days early.
* `start` is the first session in the index; `end` the first session out. Announcement came a
  median 7 calendar days earlier (S&P, range 3 to 17, n=58) and 10 days (Nasdaq, 0 to 12, n=138).
  Announcement dates are not in the files.
* S&P file has no change after 2026-08-18 (20 later events). Nasdaq file lacks the 2026-12-21
  reconstitution. The S&P file counts 489 members in 2000, so it is itself incomplete early on.

## What it supports (judgement)

| question | from | main bias, sign | usable |
|---|---|---|---|
| Index and broad ETF timing, daily | 2000 | none material | yes |
| Sector rotation | 2000 (XLRE 2015, XLC 2018) | none material | yes |
| Country, bond, commodity rotation | 2007 | ETF list picked today, up | with limits |
| Volatility products | VIXY 2011 | one bad VIX day | with limits |
| Stock momentum | 2016 | survivors, level up, spread down | with limits |
| Stock reversal | 2021 | survivors, up, large | with limits; before: no |
| Low volatility | 2016 | level up, spread down | with limits |
| Earnings drift | none | no announcement dates | no |
| Stock pairs (ETF pairs: yes) | 2016 | broken pairs missing, up | with limits |
| Intraday opening range | SPY/QQQ 2016, DAX 2013-10 | DAX is a CFD | yes; DAX with limits |
| Index additions | 2015 | needs announcement dates | with limits |
| Index deletions | none | 24% priced after exit | no |

## Use

```python
import loaders_store_audit as audit          # scripts/nl/data on sys.path
audit.clean_members_on("2015-06-30", "sp500", recover=True)
audit.bad_price_ranges("exclude"); audit.wrong_company_series(); audit.member_coverage("ndx100")
```

Do not use these tables as signals (hindsight), do not treat a member without data as absent from
the index, and do not read "fine" as proof: it means no flag was raised.
