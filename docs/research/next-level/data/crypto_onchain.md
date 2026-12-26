# crypto_onchain: stablecoin supply (DefiLlama), blocked

26 Dec 2026. **Blocked: the provider's terms do not clearly allow storing and reusing the data.** Nothing was fetched
from the data host and nothing was written to the store (`ext/crypto_onchain/` does not exist). co24 stays
"needs data".

## Terms (read through the fetch tool, which summarises; no script touched defillama.com)

[Terms of Use](https://defillama.com/terms), effective 24 June 2025:

- Licence: "for personal, non-commercial purposes". Whether research for trading one's own money is non-commercial is
  not said, and the owner has not ruled on it for this source.
- Automated access: clause 8 bars users to "programmatically access any API other than our official public API", and
  to "use robots, spiders or other automated means to access the Site". So the official API may be called by a
  program; the web site may not.
- Free use of the data: the same clause also bars "modify or copy the materials" under a licence to view "the Site
  and its data", and republishing "in any form without permission". A stored history and a cut file are copies.
- Nothing is said about storage, caching or AI.

[API documentation](https://api-docs.defillama.com/llms.txt): the host `https://stablecoins.llama.fi` needs no key
and is rate limited ("Standard", no number found); it serves `/stablecoins`, `/stablecoincharts/all` and
`/stablecoin/{asset}`. No terms are stated there.

The [data scout](../../lines/high_return/search/DATA_SCOUT.md) of the same day read this as usable. The difference is
the clause on copying. **What would unblock it:** the owner reads the terms and says that a local, private copy of
API responses for his own research is acceptable to him, or DefiLlama gives written permission.

## If it is fetched later

- The series are as published on the day of the download: coins are added, supplies restated, and there are no
  vintages. A backtest sees a cleaner past than was known then. Use a lag of at least two days (value of day t-2 or
  older for a signal of day t, filled at the close of t+1), and state the revision risk with any result.
- Keep the raw response apart and give research code only a file cut at 2024-12-31 (crypto locked period).
