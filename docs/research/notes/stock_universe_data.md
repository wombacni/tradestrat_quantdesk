# Stock universe data: findings and state (24 Dec 2026)

Order of the owner: more high-quality single stocks with the dead ones, above all smaller companies; other markets he can
trade; more depth per name. Marks: **[M]** measured here, **[P]** stated by a page opened today, **[S]** seen only in a
search result summary (page not opened), **[J]** judgement, **[U]** unverified.

His decisions: Alpaca pull yes (run by the lead); Zenodo change lists yes, local only; `index` members only for now;
leave the iShares URL in `config/data.yaml` as it is; no markets he cannot trade; he is willing to create free accounts.

## Done

- **US universe** `ext/us_smid_universe` (4 MB), `scripts/data/us_smid_universe.py`, sheet
  [us_smid_universe.md](../next-level/data/us_smid_universe.md): Russell 1000 and 2000, S&P 400 and 600 by quarter end,
  2015-12 to 2026-06, 5,660 series **[M]**. From 2019-09 from SEC N-PORT holdings already on disk; before, by undoing
  the Zenodo changes. Where it can be checked, 96 to 99.6% of reported companies come back. iShares' own files are not
  usable: BlackRock's terms forbid robots and database scraping
  ([terms](https://blackrock.com/us/individual/compliance/ibonds-ladder-tool-terms)) **[P]**.
- **Daily price puller** `scripts/data/alpaca_daily.py`, `quantdesk/alpaca_daily.py`, `config/alpaca_daily.yaml`.
  5,665 names from 2016. Pulled and prepared 24 Dec: 5,620 with bars of their company **[M]**; sheet
  [alpaca_daily.md](../next-level/data/alpaca_daily.md).
- **The daily close** is the official close (same price as the Nasdaq closing cross on 99.64% of 298,172 days) but
  wrong on a few dates, mostly March 2020 and 2019-08-12; `read_bars` marks them (`close_suspect`, `close_best`).
  Of the 1.24% of days off the daily store by over 50 bp, 67% are the store's error, 2% Alpaca's, 5% another company
  under the symbol, 26% undecidable **[M]**. Run `closes`, then `prepare`, after any new pull.

## Before 2016

**Nothing was downloaded: no open set with a clear licence and no account was found**, so no spot check was possible.

| candidate | what was seen | state |
|---|---|---|
| Quandl WIKI, about 3,000 US names to 2018-03, "public domain" (archived page, read 22 Dec) | [archive.org search](https://archive.org/advancedsearch.php?q=title%3A%28wiki+prices%29+OR+title%3A%28quandl%29&fl%5B%5D=identifier&rows=50&output=json): 14 items, none the table **[P]**; Hugging Face: nothing for `WIKI_PRICES` **[P]** | needs an account |
| Kaggle "Arandkei" delisted archive (CC BY 4.0 **[S]**) | page gave a title only **[P]** | login needed, content unknown |
| Kaggle "Huge Stock Market Dataset" (CC0 claimed, to 2017-11) **[S]** | upstream source not named; dead names unknown | login needed, doubtful |
| Zenodo records for delisted stock prices | first 100,000 characters of the search: no US panel **[P]** | none |
| `ext/us_stocks_delisted` | no dead names before 2018 **[M]**, 22 Dec | no help |

## Accounts he could create

Keys go in the local `.env`. Sign-up addresses are from memory **[U]** unless marked.

| rank | site, sign-up | unlocks | served, per public pages | terms in one line | key name | worth 5 minutes? **[J]** |
|---|---|---|---|---|---|---|
| 1 | Nasdaq Data Link, `data.nasdaq.com/sign-up` | table `WIKI/PRICES`: US daily with dead names, splits, dividends, to 2018-03 | a key is needed for the tables API **[S]**; free Quandl sets still offered (2021 announcement) **[S]**; current availability not confirmed | "public domain" on the old page; Nasdaq's site terms apply, not read | `NASDAQ_DATA_LINK_API_KEY` | **yes**, the only route to many dead names before 2016 |
| 2 | Tiingo, `tiingo.com` | daily raw and adjusted, "30+ years" | free: 500 symbols a month, 50 requests an hour, 1,000 a day ([pricing](https://www.tiingo.com/about/pricing)) **[P]**; delisted only for symbols "not yet... recycled" ([symbology](https://www.tiingo.com/documentation/appendix/symbology)) **[P]** | internal use only, no sharing **[P]** | `TIINGO_API_KEY` | yes, as second source and gap filler; slow for thousands of names |
| 3 | Kaggle, `kaggle.com` | the two sets above; possibly WIKI copies | not verified | per dataset | `KAGGLE_USERNAME`, `KAGGLE_KEY` | only if 1 fails |
| 4 | J-Quants (JPX), search "J-Quants" | Japanese daily prices | free: 2 years, 12 weeks delayed, 5 requests a minute, one year then re-register **[S]**; dead names unknown; its site and jpx.co.jp answered 403 here | no redistribution **[S]** | `JQUANTS_API_KEY` | no: too short for research |
| - | Alpha Vantage | full history is a premium function ([docs](https://www.alphavantage.co/documentation/)) **[P]** | | | | no |
| - | EODHD | free plan: 20 calls a day, 1 year ([pricing](https://eodhd.com/pricing)) **[P]** | | | | no (paid from EUR 19.99 a month, out under the free-only rule) |

## Other markets he can trade

**Nothing was downloaded.** No open set and no exchange archive was found that gives delisted names free, in bulk and
under clear terms. Only part of these were opened; the rest rests on search summaries.

| market | what exists | dead names | terms | verdict |
|---|---|---|---|---|
| Poland, [GPW price archive](https://www.gpw.pl/price-archive) | one XLS per date and instrument class, no login shown **[P]** | by construction in old dates **[J]** | the [disclaimer](https://www.gpw.pl/disclaimer) gives only a copyright line **[P]**; GPW sells historical data by order **[S]** | best free candidate, terms unclear: ask GPW first |
| Poland, bossa.pl (broker) | quotes for own internal use, no redistribution **[S]**; old file address now redirects **[P]** | unknown | full terms not found | not now |
| Japan, JPX | paid history; J-Quants as above | unknown | both sites answered 403: left alone | no |
| Switzerland, SIX | paid time-series service **[S]** | - | paid | no |
| Australia, ASX | through vendors; academic set (SIRCA) **[S]** | yes, in paid sets | paid or academic | no |
| Canada, TMX | not checked | | | open |
| Nordics, Nasdaq Nordic | not checked: nasdaq.com refuses automated access | | | no |
| Europe, open research sets (Zenodo search) | no survivorship-free single-stock panel found **[S]** | | | no |

For Europe the realistic routes are a paid vendor or the Bloomberg terminal later **[J]**. The desk keeps `intl_stocks`
(survivors) and `de_midcaps` (another line).

## Depth for the US names (all on disk, no download)

| field | source in `ext/sec_fundamentals` or else | point in time |
|---|---|---|
| shares outstanding | companyfacts: a value filed in the 200 days before the date for 86 to 89% of member rows **[M]** | `filed` |
| public float (yearly) | companyfacts: 92 to 97% within 450 days **[M]** | `filed` |
| statements as reported | `ZipLime__company-fundamentals` | knowledge time |
| earnings dates, 8-K events, splits, dividends | earnings calendar, 8-K, corporate actions | yes |
| sector and industry (SIC) | industry classification; already in `membership.parquet` for 99.3% | mostly dated |
| insider trades | `ext/sec_insider_trading` | `knowledge_date` |
| institutional and fund holdings | `ext/sec_13f` (2013 on), `ext/sec_nport_holdings` (2019 on) | yes |

Market value = shares x raw close, adjusted for splits after the share count's date. Missing: short interest (FINRA
refuses automated access), analyst estimates, news, delisting returns, index providers' own sectors. Next step, when
asked: one loader joining these by CIK and date (2 to 3 hours **[J]**).
