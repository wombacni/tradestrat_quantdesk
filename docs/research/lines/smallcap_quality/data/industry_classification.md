# SIC codes and sector rollup with dates (ZipLime)

- Source: https://huggingface.co/datasets/ZipLime/industry-classification , revision `2554deacee45e999754dcd9e701a6fbad50dead8`
- Terms as stated on the site: Apache-2.0 for the sector rollup; SIC and NAICS as US government works.
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/ZipLime__industry-classification/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Coverage

22,344 filers, 23,874 dated spans, 15 sectors, April 2009 to 21 Dec 2026.

## Point in time

`spans` and the `sic` column in `filings` are dated. `by_ticker` mixes dated (16,089), undated (12,243) and unknown (2,528) rows:
do not use `by_ticker` for history. Not GICS; differences for technology and communication names are stated by the publisher.

## Checks

Duplicate spans: 0. SIC missing on 0.6% of 10-K filings (from `filings`). No second source.
