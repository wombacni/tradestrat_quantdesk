# de_midcaps: MDAX and SDAX members as of each date, with daily bars where a free series exists

Store: `data/store/ext/de_midcaps/{raw,clean}/` (about 260 MB). Retrieved 24 December 2026, bars to 23 December.
No return of a rule and no signal was computed. **[J]** marks a judgement; the rest is measured or cited.

**Do not use for: evidence for any strategy while dead names lack prices; survivors-only description only.**
No test may count a result on this set.

Build (from the repo root): `scripts/data/de_midcaps.py parse | download | wiki`, then
`scripts/data/de_midcaps_build.py series | recover | tables`. Company list, rulings and exit facts:
`scripts/data/de_midcaps_{companies.txt,overrides.csv,exits.csv}`.

## Sources and terms
- [STOXX Historical Index Compositions](https://www.stoxx.com/document/Indices/Common/Indexguide/Historical_Index_Compositions.pdf),
  dated 21 December 2026. No licence text in the file; the terms page answered 403.
- Yahoo Finance chart endpoint, plain requests, agent `research-data-client/1.0`, 1.2 s apart. No licence
  attached, terms not re-read: personal research only, do not redistribute.
- Deutsche Boerse's published lists of tradable instruments (XETRA and Frankfurt), for ISINs and symbols.
  Terms not read.
- German Wikipedia API (CC BY-SA 4.0), one article per company (ISIN, exit facts); refused once at one request
  per 1.2 s (429), then 8 s apart and in batches. Wikidata query service (CC0).
- Company investor pages for the check figures.

## Tables in `clean/`
| file | content |
|---|---|
| `membership.csv` | name, index (MDAX, SDAX, DAX, TecDAX), from, to (first day out), ISIN, ticker, price status |
| `prices.parquet` | date, company, symbol, open, high, low, close (split adjusted), adj_close, volume, dividend, split, close_unadj |
| `exits.csv` | members that left and have no series: reason, date, offer per share, source |
| `paid_pull_list.csv` | spells from 2000 that still lack prices or an ISIN, for a later paid pull |
| `isin.csv`, `series_check.csv`, `recovered.csv` | where each ISIN and symbol came from, and every rejected symbol |
| `coverage.csv`, `checks.json`, `second_source.csv`, `jumps.csv`, `stale_runs.csv` | evidence for `QUALITY.md` |

`docs/research/notes/de_midcap_names.csv` (in the repo) holds names and ISINs only.

## Membership
STOXX gives names, effective and announcement dates, no ISINs. MDAX from April 1994, SDAX from June 1999
(restarted with 50 names on 24 June 2002). Spellings were mapped to one entry per company by hand **[J]**; 526
companies, 463 of them in MDAX or SDAX. Renames are merged only where listed; some entries may still be the
same company twice.

## Survivorship
Companies with a series: 249 of 526 (MDAX/SDAX 226 of 463).

| share of member-months with a price | 2000-2026 | 2005-2015 | 2016-2026 |
|---|---|---|---|
| MDAX | 71% | 67% | 90% |
| SDAX | 62% | 56% | 86% |
| both | 67% | 61% | 87% |

A month counts with 15 or more bars. XETRA (`.DE`) alone gives 66%; regional lines add one point. Per year:
`coverage.csv` (SDAX 18% in 2000, 98% in 2026). Delisted, taken-over and insolvent companies are mostly absent.

## Exits
243 members left and have no series (from 2000). A reason was found for 115 (takeover 69, insolvency 27,
delisting 11, merger 8), an offer price or ratio for 23. The facts come from Wikipedia text read by keyword,
not from filings **[J]**; dates are of the event, often after the index exit. Some of the 128 without a reason
are still listed and only lack a series. An insolvency has no terminal value: none was imputed.

What the table repairs: a position held into a takeover can be valued at the offer. What it cannot repair: a
company with no price series can never be selected by a price signal, so a backtest still never owns it.

## Dead names: routes tried
Yahoo on other German venues and by ISIN: a few names only. onvista, Tradegate and the Hamburg exchanges forbid
automated reading; Ariva history needs a login; finanzen.net and Boerse Stuttgart refuse; wallstreet-online
forbids reuse. Deutsche Boerse lists hold current instruments only. Zenodo and Hugging Face: nothing found.
Not tried: OpenFIGI, Bundesanzeiger, London and OTC lines.

## ISINs
343 of 526 (MDAX/SDAX 309 of 463): 219 by XETRA mnemonic, 3 by list name, 57 Wikipedia, 64 Wikidata. 242 agree
in two or more sources, 27 have a conflicting second value. Historical ISINs can differ from current ones.

## Adjustment and time
`close` is Yahoo's split-adjusted close; `close_unadj` rebuilds the traded price from the split records;
`adj_close` also carries dividends, built backwards from 2026. A bar of date t is known at the XETRA close of
t: for a lag-1 rule, signal from data through t-1, fill at the close of t.

## Known errors
See `QUALITY.md` in the store: exclusions, thin regional lines, cent quotes after insolvency, unreviewed jumps.

## Do not use for
- Evidence for or against any strategy, ranking or filter (dead names lack prices).
- Any level, average or hit rate presented without the words "survivors only".
- A spread or capacity estimate (no quotes; volume is one venue's).
- Redistribution, or committing any price.
