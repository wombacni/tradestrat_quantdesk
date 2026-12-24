# us_smid_universe: US large, mid and small cap members by quarter since 2015

Store: `data/store/ext/us_smid_universe/{clean/,provenance.jsonl,QUALITY.md}`. Build:
`python scripts/data/us_smid_universe.py` (no network, under a minute). Built 24 Dec 2026. Status: limits. No return of
any rule was computed. All figures here are measured.

## Sources and terms
| input (`ext/`) | used for | terms |
|---|---|---|
| `sec_nport_holdings` | holdings of IWB, IWM, IJH, IJR, quarter ends 2019-09-30 to 2026-06-30 | Apache-2.0 (ZipLime), SEC data |
| `index_changes_zenodo` | changes undone for 2015-12-31 to 2019-06-30 | stated CC BY 4.0, doubtful; **local use only** (owner, 24 Dec 2026) |
| `sec_fundamentals`, security master | symbol of the date, company number (CIK), names | Apache-2.0 (ZipLime) |
| `sec_fundamentals`, industry classification | SIC code, sector, industry | the same |

iShares' own holdings files were not used: BlackRock's terms forbid automated copying.

## Tables in `clean/`
| file | content |
|---|---|
| `membership.parquet` | `index, fund, date, ticker, name, cik, cusip, isin, weight, source, known_from, label, company, sic, sector, industry, sector_basis` |
| `spells.parquet` | unbroken membership of a label in an index: `first`, `last`, `until` (first quarter end without it) |
| `symbols.csv` | pull list of `alpaca_daily.py`: `label, symbol, asof, first, last, group` |
| `checks.json` | counts |

`label` is the key of a price series: the symbol, or `SYMBOL@<year>` for an earlier company that used it (120 cases).
`source` is `nport` or `walked_back`. `known_from` is the filing date for N-PORT rows (about 60 days after the quarter
end): a test must not use a list before it. Walked-back rows have no CUSIP, ISIN or weight if the company was gone
before September 2019, and their `known_from` is the quarter end itself. 5,660 labels, 166,735 rows.

## Checks
| check | result |
|---|---|
| members at year ends | IWB 935 to 1,023; IWM 1,844 to 1,978; IJH 384 to 407; IJR 582 to 606 |
| gone from all four indices, per year 2016 to 2025 | 192 to 306 series |
| walk-back where the truth is known (1 to 3 years back from 2020 to 2022) | 96 to 99.6% of the reported companies found; 92 to 99% of the walked list right |
| the same without undoing changes | 66 to 94% found |
| rows without a symbol (dropped) | 377 of the N-PORT rows, 227 of them IWM |
| sector label | 99.3% of rows; dated filing span for 96% (2015) to 99.6% (2026), else the nearest span |

Full tables, per year and fund: `QUALITY.md`.

## Known limits
- Quarter ends only. Additions and removals inside a quarter are seen at its end.
- 2015-12 to 2019-06 is reconstructed. The recovery figures are measured on 2019 to 2022, not on those years.
- Russell 1000 changes are yearly ranges up to 2019: inside 2016 to 2018 the list is that of the start of the year.
- A fund holds a sample and some cash: it stands for the index, it is not the index list.
- The holdings carry **no sector**. The label here is the SEC's SIC code mapped to a sector by ZipLime, not GICS.
- Symbols of the date come from filings. Share classes written without a separator are repaired where the company's
  filings show the other form; a few may remain and will show as "nothing served" in the price pull.
- A company that changed its CIK (new holding company) can appear as two series.

## Do not use for
An official index membership; index weights or index returns; anything needing daily or monthly membership; a claim of
no survivorship bias before September 2019; publication of the walked-back lists.
