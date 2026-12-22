# Splits and dividends inferred from filings (ZipLime)

- Source: https://huggingface.co/datasets/ZipLime/corporate-actions , revision `e812acec0079f078cfa1dd9658aaa4e36d335c13`
- Terms as stated on the site: Apache-2.0; source SEC filings.
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/ZipLime__corporate-actions/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Coverage

397,975 dividend-per-share statements (3,330 filers, filed 2009-2026), 5,782 splits (3,881 filers, detected 2010-2026), 9,663 factor spans.

## Limits

No ex-dates, record dates or pay dates (the publisher says so). Splits are dated only to a window between two filings.
Confidence: 532 high, 3,845 medium, 1,405 low.

## Checks

Duplicates: 0. Negative dividends: 0. Zero: 14,181. Above USD 100 per share: 4,633 (likely includes unit errors, not checked).
Period ends up to July 2027 (errors). No second source.

## Do not use for

Total returns. It only helps to put filed share counts on a split basis, and only after a check.
