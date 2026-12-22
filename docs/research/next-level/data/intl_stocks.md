# intl_stocks: members of five non-US indices as of each date, with daily bars

FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60. Store: `data/store/ext/intl_stocks/{raw,clean}/`
(about 206 MB). Retrieved 22 December 2026, data 2006-01-02 to 2026-12-18, membership from January
2008. 580 series, 2.8 million bars. No return, average return or signal was computed in the build.
**[J]** marks a judgement; the rest is measured or cited.

**The one fact to know first: Yahoo served no delisted company, so this is a survivor panel.**
Every series but one (`BIP-UN.TO`, to 30 November) runs into December 2026.

Build (run in `scripts/tech/data/`, in this order): `intl_membership.py`, `intl_titles.py`,
`intl_yahoo.py`, `intl_select.py`, `intl_clean.py`, `intl_checks.py`, `intl_holes.py`. Loader:
`scripts/nl/data/loaders_intl_stocks.py`. Tests: `scripts/nl/data/tests/test_intl_stocks.py`.

## Sources and terms
- Wikipedia (English, German, French, Japanese), public API, text under CC BY-SA 4.0. About 90
  calls, at least 6 s apart, agent `research-data-client/1.0`. No refusal in the build.
- Yahoo Finance chart data through yfinance 1.8.0. Its default session imitates a Chrome browser;
  we added only a guard (1.6 s between HTTP requests, stop at the first 403 or 429). No licence is
  attached and Yahoo's terms were not re-read: personal research only, do not redistribute. 501
  symbols asked (753 requests) plus 274 answers reused from the feasibility check. No refusal.
- FRED `IRSTCI01` call money (already on disk, `fx_rates`).
- Deutsche Boerse 2007 AGM agenda (one split), company investor pages (check figures), gov.uk and
  BOFiP (taxes). `clean/` and `raw/` are never committed.

## Tables in `clean/`
| file | content |
|---|---|
| `membership` | index, country, name, ticker, start, end (first day out), source_revision, candidates |
| `prices` | date, ticker, country, open, high, low, close (split adjusted), adj_close, volume, dividend, split |
| `calendar` | country, trading day |
| `exclusions.csv` | ticker, start, end (inclusive), fields (`all` or `volume`), reason |
| `holes.csv` | long holes, series that stop early, unusable series, each with a class |
| `screen.csv`, `cleaning.csv`, `symbol_check.csv`, `unpriced.csv`, `coverage.csv`, `checks.json`, `snapshots.csv` | the evidence behind the rules below |

`raw/yahoo` holds each answer as received (parquet and a metadata file), `raw/wiki` each page
revision used; `provenance.jsonl` has URL or call, time, size and SHA-256.

## Membership
- **FTSE, Nikkei, TSX:** the revision current at each quarter end (31 Dec 2007 to 30 Sep 2026, and
  18 Dec 2026). A list counts from the UTC date of its revision, so it can be late, never early.
  Age of the revision at the quarter end, median and maximum in days: FTSE 4 and 24, Nikkei 7 and
  90, TSX 43 and 215. A young revision can still carry old content (FTSE 2014-15).
- **DAX, CAC:** the dated change table of the current page, effective dates. Announcements, about a
  week earlier, are not used.
- Nikkei at 31 March 2008 the page was broken (3 names): the previous list was carried. One editing
  slip (a subsidiary listed for one quarter) is dropped.
- Size at every year-end 2008-2025 equals the nominal size (100, 30 then 40, 40, 225, 60) except
  **FTSE: 98 at end 2014 and end 2015** (stale page).
- Identity: article title after redirects (FTSE, Nikkei), page symbol (TSX); renamed entries are
  joined by symbol. Date splits: Volkswagen ordinary to preference share (23 Dec 2009), Brookfield
  old (`BN.TO`) and new (`BAM.TO`), "SoftBank" meaning the group (`9984.T`) before 2018.

## Symbols
The assignment of a Yahoo symbol to a member is ours **[J]**: hand maps in `intl_names.py`, page
and infobox codes, the candidate with most bars in the membership spells. `symbol_check.csv` puts
Yahoo's name beside ours; it was read through by eye. Two Tokyo members use a later code under
which Yahoo carries their own history (Hino `543A.T`, Nippon Light Metal `5703.T`). Nokia is the
Helsinki listing (`NOKIA.HE`). Members without any series: GB 82, DE 8, FR 9, JP 43, CA 33 names;
they were acquired, merged, restructured or lost the listing **[J]**. No further hunting was done.

## Prices, adjustment, time
`close` is Yahoo's split-adjusted close (not the traded price), London in pence. The loader
multiplies open, high, low and close by `adj_close / close`. **That factor is Yahoo's, built
backwards from all dividends up to 22 December 2026**: ratios between two dates are unaffected by
later events, levels are not. A bar of date t is known at the local close of t. For a lag-1 rule
in its own market: signal from data through t-1, fill at the close of t.

`load_intl_cash`: the monthly call money rate usable on the previous trading day (assumed
publication lag of about two months, see `fx_rates`), times calendar days over 360 (DE, FR, both
with the German series) or 365 (GB, JP, CA).

## Cleaning rules
1. Calendar: weekdays on which more than half of the series then alive have volume or a range
   (`LIN.DE` and `STLAP.PA` do not vote). Rows on other days are dropped.
2. Rows with a single price (high = low) and no volume are dropped.
3. Bars whose open or close lies more than 0.1% outside high and low are dropped whole.
4. A volume of zero on a kept bar is missing. A year with more than 10% of bars without volume has
   its volume excluded.
5. Repair only what a source proves: one split, `DB1.DE` 2:1 on 11 June 2007 (the AGM agenda
   proposes a capital increase from reserves at 1:1; the price halves that day).
6. Anything else that is wrong is excluded by date range.

| rows dropped | CA | DE | FR | GB | JP |
|---|---|---|---|---|---|
| flat holiday rows | 0 | 320 | 112 | 117 | 8,826 |
| flat, no volume, on a trading day | 1,451 | 3,153 | 1,802 | 2,721 | 1,053 |
| open or close outside high-low | 0 | 25 | 87 | 1,755 | 12 |
| other off-calendar rows, no close | 0 | 28 | 5 | 1 | 44 |

Rule 3 costs most in `GAW.L` (371 of 5,299 bars), `CCEP.L` (365 of 1,953, a thin London line) and
`ENT.L` (242). Over all series the violation is small (median 0.6%), mostly auction prices **[J]**.

## Screen of large steps
Every step of `adj_close` above 40%, and every step above 25% undone by more than half within 3
bars: 371 steps. 267 fall in or next to excluded ranges (232 of them `LIN.DE`), 104 were kept. "Kept"
is **[J]** from the day's volume and range and well known events (2008, 2020, company news); no
source was looked up for them.

## Exclusion list (fixed before any return was computed)
| ticker | excluded | reason |
|---|---|---|
| `CPG.L`, `IHG.L` | all years | quoted in USD by Yahoo, conversion unknown |
| `MTLN.L` | all years | quoted in EUR in a pence panel |
| `URW.PA` | before 2023-04-14 | no bar exists (recorded so the gap is not read as a delisting) |
| `LIN.DE` | to 2018-10-28 | corrupt 2007-09, no volume in most years |
| `STLAP.PA` | to 2021-01-17 | holds Fiat, not Peugeot |
| `PCA.TO`, `G.TO` | all | symbol reused by another company |
| `BGEO.L` | to 2018-05-28 | USD receipt, then an unadjusted demerger |
| `CS.PA` | 2006-2007 | frozen prices with full volume |
| `EDV.L` | to 2021-06-13 | before the London listing |
| `WEED.TO` | to 2014-04-03 | shell company |
| `CURY.L` | to 2012-01-29 | unadjusted capital return |
| `FSV.TO` | to 2015-06-01 | unadjusted company split |
| `PCT.L` | 2009-01-02 to 2013-01-01 | ten times the level around it |
| `III.L` | 2009-01-02 to 2009-05-27 | rights issue applied to other years only |
| `CNE.L` | from 2023-05-16 | capital return wrongly adjusted |
| `VIV.PA` | from 2024-12-09 | spin-offs not adjusted |
| `ATO.PA` | from 2024-11-12 | broken share-count handling |
| `ADM.L`, `ENT.L`, `MRO.L` (2), `RMV.L` | one day each | spike or flat bar, gone next day |
| volume only | years | `AAL.L` 2006-07, `CRDA.L` 2006, `ENT.L` 2008-09, `FXPO.L` 2008, `GAW.L` 2009, `IMB.L` 2006, `LIN.DE` 2006, `MNDI.L` 2008, `QSR.TO` 2014, `SDLF.L` 2009, `SMIN.L` 2006-07, `STLAP.PA` 2008, `WPP.L` 2006-08 |

Worst cases by member days lost: `CPG.L` and `IHG.L` (their whole membership), `URW.PA`
(2007-2023), `LIN.DE` (Linde AG 2008-2018 in the DAX), `STLAP.PA` (Peugeot 2008-2020).

## Holes and early ends (rulings M1 and M2)
`clean/holes.csv` (ticker, country, last_bar, first_bar, class, reason, source), loader
`load_intl_holes()`, build `intl_holes.py`. A row is a run of more than 20 sessions without a bar,
January 2008 to 18 December 2026, exclusions applied: inside a series; before the first bar where
bars were excluded or the name was already a member (`last_bar` empty; no position can exist
there); after the last bar (`first_bar` empty). The hole begins on the session after `last_bar`.
Made from dates, the membership table and sources only; no position, return or backtest result was
looked at. **28 rows: 20 `data`, 5 `relisting`, 1 `renaming`, 1 `failure`, 1 `unknown`, 0
`takeover`** (companies that were taken over mostly have no series at all, see the coverage table).

| ticker | last bar | first bar | class | reason | source |
|---|---|---|---|---|---|
| `9201.T` | 2010-02-16 | 2012-09-19 | **failure** | Japan Airlines bankruptcy, old shares delisted | [wiki](https://en.wikipedia.org/wiki/Japan_Airlines) |
| `6103.T` | 2016-04-07 | 2016-06-09 | **unknown** | flat rows without volume; vendor gap likely, not shown | own series |
| `ATO.PA` | 2024-11-11 | | data | broken share counts; see below | exclusion list, [wiki](https://en.wikipedia.org/wiki/Atos) |
| `VIV.PA` | 2024-12-06 | | data | spin-offs not adjusted | exclusion list |
| `CNE.L` | 2023-05-15 | | data | capital return wrongly adjusted | exclusion list |
| `CPG.L` | | | data | USD quotes | exclusion list |
| `IHG.L` | | | data | USD quotes | exclusion list |
| `MTLN.L` | | | data | EUR quotes | exclusion list |
| `III.L` | 2008-12-31 | 2009-05-28 | data | rights issue applied to other years only | exclusion list |
| `PCT.L` | 2008-12-31 | 2013-01-02 | data | wrong scale | exclusion list |
| `BAYN.DE` | 2009-08-17 | 2009-09-21 | data | vendor gap: Frankfurt has volume on all 25 days | `BAYN.F` series |
| `WEED.TO` | 2015-11-12 | 2015-12-15 | data | vendor gap: flat 18.1 between trades at 22-28 | own series |
| `WEED.TO` | 2015-12-15 | 2016-01-25 | data | the same | own series |
| `PSH.L` | 2017-03-10 | 2017-05-02 | data | one stray bar before the London listing | [company](https://pershingsquareholdings.com/https-pershingsquareholdings-com-pershing-square-holdings-ltd-announces-admission-to-the-official-list-of-the-uk-listing-authority-and-commencement-of-trading-on-the-premium-segment-of-the-london-st/) |
| `ENT.L` | 2011-08-12 | 2011-10-31 | relisting | halt, reverse takeover | [notice](https://www.investegate.co.uk/announcement/rns/entain--ent/statement-re-suspension/2474696) |
| `ENT.L` | 2012-10-15 | 2013-01-28 | relisting | halt, takeover offer | [notice](https://www.investegate.co.uk/announcement/rns/entain--ent/temporary-suspension-of-trading/2704752) |
| `FXPO.L` | 2026-04-30 | 2026-09-07 | relisting | suspended, resumed with a share issue at 16.5p against 28.6p | [notice](https://www.investegate.co.uk/announcement/rns/ferrexpo--fxpo/results-of-fundraise/9755149) |
| `SUNB.L` | | 2026-03-03 | relisting | new US holding company of Ashtead | [wiki](https://en.wikipedia.org/wiki/Sunbelt_Rentals) |
| `1333.T` | | 2014-04-01 | relisting | listed after absorbing the holding company | [wiki](https://ja.wikipedia.org/wiki/Umios) |
| `TRI.TO` | | 2008-06-04 | renaming | Thomson became Thomson Reuters | [wiki](https://en.wikipedia.org/wiki/Thomson_Reuters) |
| `BIP-UN.TO` | | 2026-07-17 | data | vendor has no earlier history | [TSX 60, 2019](https://en.wikipedia.org/w/index.php?oldid=918908989) |
| `LIN.DE` | | 2018-10-29 | data | corrupt record | exclusion list |
| `STLAP.PA` | | 2021-01-18 | data | series holds Fiat | exclusion list |
| `URW.PA` | | 2023-04-14 | data | Yahoo starts in 2023 | exclusion list |
| `BGEO.L` | | 2018-05-29 | data | USD receipt, demerger | exclusion list |
| `CURY.L` | | 2012-01-30 | data | capital return not adjusted | exclusion list |
| `EDV.L` | | 2021-06-14 | data | before the London listing | exclusion list |
| `WEED.TO` | | 2014-04-04 | data | shell company | exclusion list |

"own series" and "`BAYN.F` series" are Yahoo's answers in `raw/yahoo/`.

**Two rows to decide on.**
- `ATO.PA` is `data` because the hole is an excluded range. In the same weeks a court restructuring
  turned EUR 2.8bn of debt into shares and diluted the old ones heavily; they were not cancelled.
  It left the CAC 40 in 2021.
- `6103.T` (a member then) is `unknown` and so costs 30% under M2. It looks like a vendor gap, but
  no source that the share traded in those 40 sessions was found.

Not rows: `BIP-UN.TO` ends on 30 November (14 sessions, under the limit; units exchanged into BIP
Inc.), `PCA.TO` and `G.TO` are excluded symbols that never stood for a member, and companies with
no series at all are the survivorship gap below.

## Delisting coverage: members with a price at the year-end
A member counts if it has a close (after exclusions) in the 10 days up to the date.

| end of | GB | DE | FR | JP | CA | all |
|---|---|---|---|---|---|---|
| 2008 | 62 (62%) | 27 (90%) | 33 (82%) | 196 (87%) | 42 (70%) | 360/455 (79%) |
| 2009 | 63 (63%) | 28 (93%) | 32 (80%) | 197 (88%) | 45 (75%) | 365/455 (80%) |
| 2010 | 64 (64%) | 28 (93%) | 32 (80%) | 201 (89%) | 45 (75%) | 370/455 (81%) |
| 2011 | 66 (66%) | 28 (93%) | 34 (85%) | 206 (92%) | 46 (77%) | 380/455 (84%) |
| 2012 | 66 (66%) | 29 (97%) | 35 (88%) | 207 (92%) | 46 (77%) | 383/455 (84%) |
| 2013 | 66 (66%) | 29 (97%) | 34 (85%) | 209 (93%) | 46 (77%) | 384/455 (84%) |
| 2014 | 67 (68%) | 29 (97%) | 34 (85%) | 210 (93%) | 48 (80%) | 388/453 (86%) |
| 2015 | 67 (68%) | 29 (97%) | 35 (88%) | 210 (93%) | 50 (83%) | 391/453 (86%) |
| 2016 | 75 (75%) | 29 (97%) | 36 (90%) | 211 (94%) | 51 (85%) | 402/455 (88%) |
| 2017 | 74 (74%) | 29 (97%) | 36 (90%) | 213 (95%) | 52 (87%) | 404/455 (89%) |
| 2018 | 80 (80%) | 28 (93%) | 37 (92%) | 214 (95%) | 54 (90%) | 413/455 (91%) |
| 2019 | 80 (80%) | 28 (93%) | 37 (92%) | 217 (96%) | 56 (93%) | 418/455 (92%) |
| 2020 | 83 (83%) | 29 (97%) | 38 (95%) | 220 (98%) | 55 (92%) | 425/455 (93%) |
| 2021 | 83 (83%) | 39 (98%) | 39 (98%) | 220 (98%) | 56 (93%) | 437/465 (94%) |
| 2022 | 88 (88%) | 39 (98%) | 39 (98%) | 223 (99%) | 58 (97%) | 447/465 (96%) |
| 2023 | 91 (91%) | 39 (98%) | 40 (100%) | 224 (100%) | 59 (98%) | 453/465 (97%) |
| 2024 | 93 (93%) | 40 (100%) | 40 (100%) | 224 (100%) | 59 (98%) | 456/465 (98%) |
| 2025 | 94 (94%) | 40 (100%) | 40 (100%) | 225 (100%) | 59 (98%) | 458/465 (98%) |

## Checks (protocol section 7)
| | GB | DE | FR | JP | CA |
|---|---|---|---|---|---|
| duplicates, non-positive prices, high below low | 0 | 0 | 0 | 0 | 0 |
| days missing inside a series | 0.56% | 0.07% | 0.08% | 0.08% | 0.16% |
| series with 5 or more equal closes | 9 | 1 | 2 | 24 | 5 |

The longest gaps are the exclusions themselves and Japan Airlines between its two listings (636
days inside the series after cleaning). Do not compare `9201.T` across 2010-2012: the shares are
new ones. Unchanged closes are common in Tokyo because of coarse price steps (3% of days).

**Second source.** No source of daily prices that allows automated access without login was found:
stooq refuses (robots.txt and a browser check), the Deutsche Boerse open data set denies access,
`sap.com` and `airliquide.com` refused their investor pages (403, not retried). Instead 63
instrument-days published by three German companies were compared (year-end, year high, year low:
[BASF](https://report.basf.com/2018/en/shareholders/basf-on-the-capital-market.html) and
[current](https://www.basf.com/global/en/investors/share-and-adrs/share-overview/key-basf-share-data),
[Allianz](https://www.allianz.com/en/investor_relations/share/key-indicators.html),
[Siemens](https://www.siemens.com/en-us/company/investor-relations/share-bonds-rating/basic-data-key-share-figures/)):
59 agree within 0.1%. **No second source for GB, FR, JP or CA prices.**

### The four German days that differ
| day | page | Yahoo | finding |
|---|---|---|---|
| Siemens, 30 Sep 2021 close | 142.58 | 141.92 | **Page is the odd one.** Siemens' own [Q4 FY2021 analyst presentation](https://assets.new.siemens.com/siemens/assets/api/uuid:ec99c49c-490d-4f9e-b3fe-155de98fd8d4/2021-q4-presentation-en.pdf) shows EUR 141.92. Xetra and Frankfurt at Yahoo both give 141.92. Why the key-figures table (and its P/E and market value) uses 142.58 is not known. |
| Allianz, 2023 low | 219.45 | 199.98 close, 192.48 intraday | **Page is wrong.** Allianz's own [buy-back table](https://www.allianz.com/en/investor_relations/share/share-buy-back.html) shows average purchase prices from EUR 206.42 (week of 29 May 2023); 13 of its 21 weeks from May to November average below 219.45. |
| Allianz, 2021 high | 221.95 | 222.65 (17 Jun) | **Unexplained.** |
| Allianz, 2021 low | 184.74 | 183.92 (20 Sep) | **Unexplained.** |

For 2021: neither page value occurs in any 2021 bar on Xetra or Frankfurt (Frankfurt closing extremes
222.25 and 184.22), so it is not the venue; the gaps have opposite signs (0.31% and 0.45%), so it is
no dividend or spin-off factor; the [German page](https://www.allianz.com/de/investor_relations/aktie/kennzahlen.html)
shows the same figures. A vendor error on those two days cannot be ruled out.

**Wider problem in the German series? No sign of one [J].** All 40 weekly buy-back averages of
2021 and 2023 (198 sessions) lie inside Yahoo's weekly range for `ALV.DE`, with a median
difference of 0.22% to the week's mean close (largest 1.6%). This covers one stock.
`SIE.F` and `ALV.F` were fetched for this check only (in `raw/`, not in the panel).

**Published numbers reproduced:** 10 of 10 dividends (Allianz 10.80, 11.40, 13.80, 15.40, 17.10
and Siemens 4.00, 4.25, 4.70, 5.20, 5.35 EUR, paid 2022-2026).

## Transaction taxes (pages read 22 December 2026)
- **UK stamp duty reserve tax:** 0.5% on electronic purchases, paid by the buyer, on shares of
  UK-incorporated companies and of foreign companies with a UK share register; 1.5% into depositary
  receipt or clearance services. [gov.uk](https://www.gov.uk/tax-buy-shares),
  [basics](https://www.gov.uk/guidance/stamp-duty-reserve-tax-the-basics). The pages show no date.
- **French financial transaction tax** on purchases of shares of companies with their registered
  office in France and a market value above EUR 1 billion on 1 December of the year before
  ([BOFiP scope](https://bofip.impots.gouv.fr/bofip/7570-PGP); yearly list in annex
  BOI-ANNX-000467): **0.2% from 1 August 2012**
  ([2012 text](https://bofip.impots.gouv.fr/bofip/7575-PGP.html/identifiant=BOI-TCA-FIN-10-30-20120912)),
  **0.3% from 1 January 2017**
  ([notice](https://bofip.impots.gouv.fr/bofip/10831-PGP.html/identifiant=ACTU-2017-00089)),
  **0.4% from 1 April 2025**
  ([notice](https://bofip.impots.gouv.fr/bofip/14605-PGP.html/ACTU-2025-00034)).
  CAC members seated elsewhere (for example ArcelorMittal, Airbus, STMicroelectronics, Stellantis)
  are outside it **[J]**, not checked against the annex.
- Not checked: Irish stamp duty on Irish-incorporated FTSE members, and any tax in DE, JP, CA.

## Known weaknesses
- Survivors only (table above). Levels are too high; against the equal weight of the same names,
  rules that buy weakness are flattered and stop-losses look less useful than they are **[J]**.
- Spin-offs and special dividends that Yahoo did not adjust and that move the price less than 40%
  are not found by the screen.
- Yahoo's dividend adjustment was not checked against an independent total return.
- Some early Yahoo series are coarse (for example `LI.PA` 2006-07) and were left in.
- Exclusions and "keep" verdicts were made with the whole series in view: data filters, never
  signals.

## Loader use
```python
import sys; sys.path.insert(0, "scripts/nl/data")
import loaders_intl_stocks as li          # not yet in loaders.py (shared file, not edited)
li.load_intl_membership("DE")
li.intl_members_on("2015-06-30", "GB")    # tickers of members that have a series
close = li.load_intl_panel("close", "GB", start="2008-01-01", end="2015-12-31")
close.pct_change(fill_method=None)        # never fill across a gap
li.load_intl_cash("JP")
li.load_intl_holes("GB")                  # rulings M1, M2
```
Fields: `open`, `high`, `low`, `close` (total return), `close_raw`, `volume`. Exclusions apply
unless `apply_exclusions=False`. Columns are names that were members at some time in the window;
rank only `intl_members_on` of the day.

## Do not use for
A level estimate free of survivorship; traded price levels; London volume rules before 2009;
mixing countries without ranking inside each; redistribution.
