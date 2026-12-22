# Cover-page shares outstanding and public float (companyfacts extract)

- Source: https://huggingface.co/datasets/DenyTranDFW/edgar_xbrl_companyfacts , revision `e4088db1b10363c29719508935991a851587d17c`
- Terms as stated on the site: card says `license: gpl` (odd for data; the underlying SEC facts are public). Only two files downloaded. No method text on the card.
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/DenyTranDFW__edgar_xbrl_companyfacts/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Coverage

`EntityCommonStockSharesOutstanding` 381,098 rows, 15,204 company folders; `EntityPublicFloat` 117,438 rows, 14,301 folders.
Filed April 2009 to 2 Oct 2026. Fields: period end, accession, filed date, value.

On 10-K filings 2010-2025: public float found for 99.1% (98.7-99.5% per year from 2010), cover share count for 90.5% (86.8% for USD 75m-2bn).

## Point in time, survivorship

Filed date per value; dead filers are present. Public float is non-affiliate market value at the end of the filer's second
fiscal quarter, so it is 6 to 18 months old when used. It is **not** market cap. It is good for a first size class only.

## Checks

- Exact duplicate rows: 0. Zero values: 6,858 (shares), 14,869 (float). Negative: 1 and 53. Period ends up to 2207 and 2214: filer typos.
- Filer scale errors (thousands, millions) exist and are **not** cleaned.
- Against the balance-sheet share count of the same filing (74,172 pairs; different dates): median difference 1.2%,
  55% within 2%, 72% within 10%, 2.2% differ by more than 100 times.
- Only non-dimensional facts: companies with several share classes are often incomplete.

## Do not use for

Market cap without a unit and split check; values without a filter on zero, negative and future dates.
