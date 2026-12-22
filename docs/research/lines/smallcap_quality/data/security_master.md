# Dated tickers per CIK (ZipLime security master)

- Source: https://huggingface.co/datasets/ZipLime/security-master , revision `3b922e657fe5140cf1de7a735a863276862d9c11`
- Terms as stated on the site: Apache-2.0 for the added work; sources named as EDGAR filings, the SEC ticker file and fails-to-deliver records.
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/ZipLime__security-master/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Coverage

23,668 issuers (14,068 marked inactive), 144,988 identifier spans, 75,797 CUSIP-ticker rows, 10.1m dated observations, 1960 to 21 Dec 2026.

## Point in time, survivorship

`valid_from`/`valid_to` are the first and last filing that stated the ticker, not exchange dates. Dead companies are kept.
Name lookups must use the span, never today's map.

## Checks

- Duplicate issuers: 0. Duplicate spans: 0. Spans with end before start: 0. Tickers used by more than one CIK: 2,243.
- A ticker span within 400 days exists for about 99% of small-company 10-K filings 2012-2025.
- Not checked against exchange records.

## Do not use for

Listing or delisting dates; a price join without a company-name or price-level check.
