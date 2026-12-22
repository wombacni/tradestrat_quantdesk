# Form 8-K items with acceptance time (ZipLime)

- Source: https://huggingface.co/datasets/ZipLime/sec-8k-events , revision `1c716038d3204b33a12e7c2c59aa34004ec1da50`
- Terms as stated on the site: Apache-2.0; source EDGAR 8-K filings. Only the `items` layer downloaded (no exhibits).
- Fetched 22 Dec 2026 from huggingface.co by its public file URLs, no account, generic client name. Local folder (main checkout,
git-ignored): `data/store/ext/sec_fundamentals/raw/ZipLime__sec-8k-events/`. URL, size, SHA-256 and time of every file are in
`data/store/ext/sec_fundamentals/provenance.jsonl`; sizes matched the server's listing, and large (LFS) files matched its SHA-256.

- **Third-party build of SEC data, not fetched from the SEC.** Not yet compared with SEC originals (sec.gov refused our client).

## Coverage

3,751,785 filing-item rows, 30,092 CIKs, 23 Aug 2004 to 21 Dec 2026. Item 2.01 (acquisition or disposal completed) 47,620,
3.01 (delisting notice) 28,206, 1.03 (bankruptcy) 6,441.

## Use

Reason for a disappearance. Of 2,148 small non-financial filers (10-K years 2012-2025) with no periodic report after
31 Mar 2025, an item 2.01, 3.01 or 1.03 filed from 90 days before to 550 days after the last periodic report exists for 86.7%
(3.01 80.4%, 2.01 69.7%, 1.03 14.5%). Item 2.01 also covers disposals, so it does not prove an acquisition.

## Checks

Duplicate (accession, item): 0. 8.4% of rows have an estimated knowledge time. Text mostly not parsed (status `discovered` 96%).

## Do not use for

A delisting return or a last trading day. Neither is in the data.
