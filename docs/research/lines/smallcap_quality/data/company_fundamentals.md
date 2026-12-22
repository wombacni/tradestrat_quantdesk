# Company fundamentals as filed (ZipLime)

- Source: https://huggingface.co/datasets/ZipLime/company-fundamentals , revision `33eee0dea4d236454a3f726bb3e90f37249c5747`
- Terms as stated on the site: Apache-2.0 for the added work; source described as SEC Financial Statement Data Sets (US government work, public domain). NOTICE file kept.
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/ZipLime__company-fundamentals/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Contents and coverage

`fundamentals_wide` (one row per filing and period, 48 concepts), `fundamentals` (long, with the source XBRL tag), `filings`
(one row per filing: CIK, form, filed date, acceptance time, SIC, instance file name), `quarters` (source archives with SHA-256).
The `facts` and `facts_dimensional` layers (3.3 GB) were **not** downloaded.

440,233 filings, 17,176 CIKs, filed 15 Apr 2009 to 30 Sep 2026 (71 quarterly archives, 2009q1 to 2026q3). 2,663,799 wide rows.

| Filing year | 2009 | 2010 | 2011 | 2012 | 2015 | 2018 | 2021 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|
| CIKs filing a 10-K | 31 | 535 | 1,649 | 7,092 | 6,691 | 5,814 | 5,759 | 5,762 | 5,500 |

XBRL was phased in: small companies appear from filings of 2011-2012 on. 2026 is partial.

## Point in time, survivorship, adjustments

- `filed_date` and `accepted_at` give the knowledge date. Restatements are later rows; do not overwrite. Use the earliest filing.
- Dead filers stay. Of the 14,010 CIKs that ever filed a 10-K, 8,002 filed no periodic report after 31 Mar 2025 (includes shells).
- No prices, no tickers, no delisting returns. Share counts are as reported (not split adjusted).

## Checks (protocol section 7)

- Duplicate accession numbers in `filings`: 0. Duplicate (filing, period end, duration) rows in wide: 0.
- Assets = liabilities + equity (+ temporary equity) within 1%: 95.1% of 903,557 rows that have all three.
- Negative total assets: 49 rows. Zero: 10,268 (shells and errors, not separated). Currency USD 99.4%.
- Coverage on 10-K filings 2011-2025 (own fiscal year), percent of filings:

| Group (by public float) | n | revenue | cost of rev. | gross profit | op. income | assets | liabilities | equity | op. cash flow | net income |
|---|---|---|---|---|---|---|---|---|---|---|
| all | 88,926 | 83.5 | 47.1 | 35.4 | 73.0 | 96.7 | 78.3 | 93.9 | 96.5 | 95.6 |
| USD 75m-2bn, non-financial | 22,433 | 90.3 | 65.1 | 48.0 | 92.5 | 99.1 | 78.0 | 96.3 | 99.0 | 96.1 |
| USD 1-75m, non-financial | 19,416 | 79.7 | 58.7 | 51.5 | 88.4 | 97.8 | 79.2 | 97.7 | 97.9 | 97.4 |
| over USD 2bn, non-financial | 14,361 | 96.6 | 71.6 | 45.1 | 86.8 | 99.5 | 65.2 | 97.9 | 99.4 | 97.4 |

  Small non-financial: gross profit reported or computable (revenue minus cost) 67.0% (73.5% in 2011, 65.7% in 2025);
  liabilities reported or computable (assets minus equity) 98.1%; diluted weighted shares 82.9%; long-term debt 56.8%, short-term debt 47.3%.
- Source tags on the same small filings, percent: Assets 99.6, OperatingIncomeLoss 92.5, StockholdersEquity 92.3, NetIncomeLoss 91.1,
  NetCashProvidedByUsedInOperatingActivities 81.5 (other tags fill the rest), Liabilities 78.4, CommonStockSharesOutstanding 72.7,
  GrossProfit 48.0, Revenues 29.7, CostOfGoodsAndServicesSold 28.1, RevenueFromContractWithCustomerExcludingAssessedTax 26.6,
  SalesRevenueNet 20.1, CostOfRevenue 19.7, CostOfGoodsSold 12.8. Single tags are not enough; use the concept columns.
- One anchor: Apple FY2023 revenue 383,285m, total assets 352,583m, operating cash flow 110,543m: equal to Apple's FY23
  statements (images.apple.com, search excerpt).
- Second source for small companies: none yet.

## Do not use for

Returns of any kind; a claim of exact agreement with SEC files; missing debt read as zero; values before 2009.
