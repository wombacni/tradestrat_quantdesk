# A longer US stock history with dead companies: what can be bought

27 December 2026. Public pages of the providers, read today. No data downloaded, no account, no form, nothing about the
owner or the project sent. This replaces the search summaries in entry 1 of [`DATA_SCOUT.md`](DATA_SCOUT.md).

**Marks.** **[P]** read on the provider's page today (URL given). **[D]** provider page read by the desk on 22 December
([data sheet](../../../next-level/data/us_stocks_delisted.md), `paid_sources.json`), not re-read in full today. **[E]** read
elsewhere (search result, third party). **[U]** unverified, or my inference. Nothing here is legal advice.

## In short

1. **Buy: Sharadar bundle, full history, one year, USD 499** (prices alone USD 299). Local files, from December 1997,
   delisted companies, delisting reasons and takeover terms, and the downloaded copy may be kept after cancelling.
2. **Second: QuantConnect's cloud (free)**, from January 1998. No data may leave it; only code and summary results.
3. **Norgate is not barred outright, as the earlier scout said**, but on this desk it is awkward: a Claude subscription
   may not see its data, the updater needs Windows, and everything must be deleted when the subscription ends.
4. No free bulk source and no private route to CRSP was found.

## What the desk already holds [D]

| Set | Covers | Gap this search is about |
|---|---|---|
| Alpaca daily and minute bars, `us_panel` | dead names from 2016 | nothing before 2016 |
| S&P 500 members from 2005 (daily store) | prices of many departed members missing before 2016 | dead names |
| SEC fundamentals | XBRL era | nothing before about 2009 [U] |
| `ext/us_stocks_delisted` (DoltHub) | 2011 on; **not approved**: no named source, no delisted names before 2018 | not usable here |
| Databento (bought 23 December, USD 98.07) | one-minute bars and auction prices of Nasdaq-100 stocks (XNAS.ITCH) and four funds, May 2018 on | wrong period; internal use |

## Comparison

| Source | Start | Dead names | Delisting return or reason | Keeps identity | Shares or market value | Index history | Local? Keep after cancel? | Price to a private person | AI assistant |
|---|---|---|---|---|---|---|---|---|---|
| **Sharadar** | 12/1997 | yes, "99%" own estimate | reason; cash and stock terms of takeovers | permaticker, CUSIP, FIGI, ticker changes | daily market value from 12/1998 | S&P 500 from 1998 | yes; **yes** after 12 paid months | USD 499 a year all tables; 299 prices | excerpts only, no training, deleted in 30 days |
| **QuantConnect cloud** | 1/1998 | yes, about 27,500 symbols | delisting events; no return field seen [U] | yes | Morningstar fundamentals | ETF constituents, later [U] | **no** | free | sees only code and summary results |
| QuantConnect download | 1/1998 | yes | as above | yes | priced separately [U] | [U] | yes, LEAN use only, no conversion | at least USD 600 + 2,136 a year, plus a paid tier | [U]: agreement behind login |
| Norgate Platinum | 1990 | yes | none found [E, U] | asset id, symbol suffix | **current only** | S&P, Russell, Nasdaq-100 from about 1990 | yes; **delete** | USD 630 a year | not through a personal account |
| EODHD | mostly 1/2000 | yes, "26,000+" | none seen [U] | symbol change history (US) | none before 2018 delistings | S&P from 2012 [D] | yes; no deletion clause seen | EUR 199.90 a year | no clause seen |
| Kibot | 1998 (minute), daily from 1962 | some; "not survivorship-bias-free" for index sets | none | ticker only; reuse in one file | no | no | yes; **keep for good** | USD 990 once | explicitly allowed |
| FirstRate | 1/2000 | yes, "over 7000", thin early | none | ticker only, partly merged | no [U] | no | yes; keep for good | EUR 499.95 once [D] | no clause seen |
| Massive (ex Polygon.io) | about 2003 [U] | flag | none | [U] | no history [D] | no | yes; **delete in 30 days** | USD 199 a month for 20+ years | allowed if it keeps nothing for itself; no training |
| Tiingo | "30+ years" [D] | not stated | none | ticker | fundamentals add-on | no | yes; **delete** | USD 30 a month, fundamentals USD 299 a year [D] | allowed with a no-training provider |
| Databento US equities | 2018 | - | - | - | - | - | - | usage based | - |
| Intrinio individual | **5 years only** | - | - | - | - | - | delete in 30 days | USD 150 a month | allowed |
| CRSP | 1925 | yes, with delisting returns [U] | yes | PERMNO | yes | yes | institutions only | no private price | - |
| Stooq and free sets | - | not shown | no | no | no | no | - | 0 | - |
| SEC (own material) | filings from 1993 | names and dates | reasons in filings | CIK | XBRL from about 2009 | no | yes | 0 | - |

## The candidates

### Sharadar

Pages: [terms](https://sharadar.com/terms), [bundle](https://sharadar.com/bundle),
[plans](https://sharadar.com/subscribe), [FAQ](https://sharadar.com/docs/faqs),
[actions](https://sharadar.com/docs/actions), [tickers](https://sharadar.com/docs/tickers),
[prices](https://sharadar.com/docs/stocks). All [P].

- **Coverage.** "End-of-day prices for 21,000 stocks and 10,000 funds back to December 1997", "Delisted names included";
  fundamentals for nearly 18,000 companies from January 1998, as first reported and restated; daily market value from
  December 1998; S&P 500 additions and removals from January 1998; NYSE, Nasdaq, NYSE American. Insiders from 2008 and
  13F from 2013. **No Nasdaq-100 or Russell membership.**
- **Adjustment.** Open to close and volume split-adjusted; `closeunadj` as traded; `closeadj` adjusted for splits, cash
  dividends and spin-offs, so total return can be computed. Adjusted open, high and low must be derived.
- **Delistings.** Actions include acquisition (cash per share, shares received, about 99% of cases), bankruptcy or
  liquidation, regulatory and voluntary delisting, ticker changes; date = last trading day. No delisting-return column:
  the desk would build it (as `us_panel` does with `by_reason_v1`).
- **Plans (full history).** Bundle USD 69 a month or 499 a year; prices 39 or 299; fundamentals 39 or 399. Five years
  and ten years are cheaper and useless here. VAT for a German buyer [U].
- **After cancelling.** Otherwise delete within 30 days, but: "If you have paid ... for an annual subscription period or
  twelve (12) monthly subscription periods ..., you may instead keep and continue to use the Services Data you downloaded".
- **Terms.** "This License is granted solely to natural persons for personal use." FAQ: Personal Use covers "research,
  backtesting, and automated trading of their own account with no external clients or money managed for others."
  AI: "A model running on a machine you control, local or cloud, may process the Services Data. A hosted AI service may
  receive limited excerpts only - never a full table, the full history of a security, or a bulk file - and only if it does
  not train on them and deletes them within thirty (30) days." Own predictive models may be trained.
- **Publishing.** "Research outputs, backtest results, returns, signals, scores, models, summary statistics, trade logs
  and similar works are not Services Data if they cannot substitute for the Services Data or be used to reconstruct it".
  The public repository is covered for statistics. Never a ticker-level price or a rescaled copy.
- **Delivery.** Zipped CSV bulk file per table, or REST API. Prices file 950.9 MB zipped in the documented example;
  actions 9.4 MB; all tables needed est. 1.5 to 3 GB zipped [U].
- **Quality [E].** No independent audit found. Developers report single-day bad prints (closes of USD 0.001 that revert),
  rows vanishing from the ticker table for a day or two, some quarterly fundamentals wrong after a business was split off,
  and prices restated for later splits ([example issues](https://github.com/ZhaorongDai/quantlab/issues/223)). Delisted
  coverage in 1998 to 2000 is not documented [U]. Run the `us_panel` kind of checks before any test.

### QuantConnect

Pages: [terms](https://www.quantconnect.com/terms), [security master](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/us-equity-security-master),
[US equities](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-equities.md),
[download prices](https://www.quantconnect.com/docs/v2/lean-cli/datasets/quantconnect/us-equity.md),
[licensing](https://www.quantconnect.com/docs/v2/cloud-platform/datasets/licensing), [pricing](https://www.quantconnect.com/pricing). All [P].

- **Coverage.** "survivorship bias-free daily coverage of every stock traded in the ... CTA/UTP feed since 1998", about
  27,500 securities, with splits, dividends, delistings, mergers and ticker changes.
- **Cloud.** "Platform Data may be used only inside the Site's hosted environment". "You may export (i) your own source
  code, and (ii) the summary results of your own backtests and live trading (such as performance statistics, equity curves
  and your own order history)". No exception "because the amount is small ... or the purpose is personal, academic,
  research". An AI agent may not do what the terms bar, the API and MCP server included.
- **Free plan.** 10 KB of log per backtest (3 MB read a day), no API, one backtest and one research node.
- **Download.** Paid tier; security master USD 600 a year; daily US equities USD 2,136 a year (Quant Researcher), then
  600 a year for updates. "for the licensed organization's internal LEAN use only and cannot be redistributed or converted
  in any format". Too dear and too narrow.

### Norgate Data

Pages: [licence, version 20261218](https://norgatedata.com/subscribe/eula.php), [packages](https://norgatedata.com/stockmarketpackages.php),
[requirements](https://norgatedata.com/ndu-installation.php), [trial](https://norgatedata.com/freetrial.php),
[content tables](https://norgatedata.com/data-content-tables.php). All [P].

- Platinum USD 630 a year (6 months 346.50): from 1990, delisted securities (25,222 counted to September 2022, all
  types, from 1950) and historical index constituents. Only **current** fundamentals, so no past market value. Trial 3
  weeks, 2 years of history. Windows only ("VM usage is allowed"); 9.4 GB on disk.
- **AI clause 2(vi)(a):** "Use of a publicly available AI service through a personal account, including a paid personal
  subscription, in conjunction with the Content is prohibited, regardless of whether model training or model improvement
  functionality has been disabled". Business tier or pay-per-token API, or a private model, is allowed.
- **But:** "The AI-specific restrictions in subclause (vi) do not apply to activities in which the AI has no direct or
  indirect access to Content. Such activities may include software development, the interpretation of results qualifying
  as Derived Data, and the launching or orchestration of scripts ... provided that the Content is not made accessible to the
  AI through those activities". So local analysis by the licensee is allowed. Whether a coding agent that could open the
  files counts as having "indirect access" only Norgate can say.
- **End of subscription:** "delete all Content and Information relating to that Subscription". Derived Data may be kept
  and shown; "single-factor rankings" and plain indicator series do not count as Derived Data.

### EODHD

Pages: [pricing](https://eodhd.com/pricing), [terms](https://eodhd.com/financial-apis/terms-conditions),
[personal use](https://eodhd.com/help/personal-use), [delisted](https://eodhd.com/financial-apis/delisted-stock-companies-data),
[delisted count](https://eodhd.com/financial-academy/financial-faq/historical-stock-prices-for-delisted-companies). All [P].

- "26,000+ US stock tickers (mostly from Jan 2000)"; delisted before 2018: end-of-day prices only. Misses 1998 and 1999.
  Its own pages give other counts elsewhere [E].
- "Non-Professional Users are permitted to store, manipulate, and analyze the data for private, non-commercial purposes."
  Own capital is personal use. On publishing statistics: "Do not assume that transforming the data ... automatically
  permits publication. Contact sales". That would have to be asked before any result reaches the public repository.

### Kibot and FirstRate (one-off purchases)

- **Kibot** [P] ([packages](https://www.kibot.com/buy.html), [licence](https://www.kibot.com/license.html),
  [FAQ](https://www.kibot.com/faq.html)): all US stocks and ETFs, minute and daily, USD 990 once; adjusted and unadjusted.
  "Data already delivered is yours to keep permanently"; "The Licensee may process the Licensee's own copy of the Data with
  AI tools and services"; statistics may be shared. The most generous terms found. But delisted coverage is partial
  ("Some delisted symbols are not in the historical archive"), reused tickers share a file, no identifiers, no reasons.
- **FirstRate** [P] ([bundle](https://firstratedata.com/b/22/stock-complete-historical-intraday),
  [licence](https://firstratedata.com/about/license), [FAQ](https://firstratedata.com/about/FAQ)): from 2000, adjusted and
  unadjusted; "once downloaded, the data is yours to use forever". Delisted: "not the complete universe of tickers since
  2000, and more tickers are missing the further back in time you go". My count of its public list: about 9,000 entries
  marked delisted (warrants and units included), only about 1,150 with history from 2000 or earlier. Too thin early, which
  is exactly the period wanted.

### The others

- **Massive** [P] ([pricing](https://massive.com/pricing), [market data terms](https://massive.com/legal/market-data-terms-of-service)):
  "solely for your own personal, non-business and non-commercial use"; no training; "delete it promptly, and in any event
  within thirty (30) days". Starts after 1998 [U].
- **Tiingo** [P] ([terms](https://www.tiingo.com/tos/)): paid data must be "promptly and permanently" deleted when the plan
  ends, datasets validated against it too. AI use for analysis is allowed with a provider that does not train. Delisted
  coverage is not stated.
- **Databento** [P] ([equities](https://databento.com/equities)): US equity history "Since 2018". No help.
- **Intrinio** [P] ([pricing](https://intrinio.com/pricing), [terms](https://intrinio.com/terms)): 5 years on the
  individual plan; 50+ years from USD 1,099 a month.
- **Nasdaq Data Link** (resells Sharadar): pages need JavaScript and a browser check; price and terms not read.
- **CRSP** [P] ([page](https://indexes.morningstar.com/research-data-products)): for "licensees at academic institutions,
  government agencies, and investment practitioners"; no price. University libraries exclude alumni and outsiders from
  WRDS [E] ([Maastricht](https://library.maastrichtuniversity.nl/database/crsp/)). No private route found.
- **Stooq:** its robots file bars all but two search engines and the data page asks for a browser check. Not read further.
  Whether dead names are in its bulk files is unknown [E].
- **SEC:** free filings, delisting notices (Form 25) and merger terms, a partial way to get reasons. Automated access
  needs a declared contact ([rules](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) [P]),
  which the owner has ruled out; no prices at all.

## Ranking for this need

1. **Sharadar.** Only route with all of: local files, 1998, dead names with reasons and takeover terms, permanent id,
   market value and first-reported fundamentals, a licence that names personal backtesting and own trading, lets the copy
   be kept, and lets statistics be public. Weak points: self-estimated coverage, no independent audit, S&P 500 only.
2. **QuantConnect cloud.** Free, same period, strong on dead names. Fails "storable locally"; good as a fallback or as a
   second source to check a Sharadar result (by comparing summary results).
3. **Norgate.** The best index history (also Russell 1000 to 3000 and Nasdaq-100), but 1990 is its only other edge:
   no past market value, Windows, delete at the end, AI wall.
4. **Kibot** as a cheap permanent price source without a trustworthy dead-name record; **EODHD** from 2000.
5. Everything else: too short, too thin, or not open to a private person.

## What the owner would do

### 1. Sharadar (recommended)

1. Before buying, check that model training is **off** in the Claude account. Anthropic then keeps sessions 30 days [E:
   [data usage](https://code.claude.com/docs/en/data-usage),
   [retention](https://privacy.claude.com/en/articles/10023548-how-long-do-you-store-my-data)]; flagged content and
   submitted feedback can be kept longer, so send no feedback from such sessions.
2. At [sharadar.com/subscribe](https://sharadar.com/subscribe): **Bundle, Full History, per year, USD 499.** Annual, not
   monthly, so that the copy may be kept. Cheaper: Prices, Full History, USD 299 (enough for the momentum books and the
   filter, not for the small-company book, which needs fundamentals and market value).
3. Download the bulk files `stocks` (SEP), `actions`, `tickers`, `sp500`, `fundamentals` (SF1), `daily`, `descriptions`;
   `funds` if wanted. About 1.5 to 3 GB zipped [U]. Put them in `data/store/ext/sharadar/` in the main checkout.
4. Standing rule for agents: read the files with local scripts, print statistics only; no full table, no full history of a
   security into the session; nothing from them into git or the site.
5. Cancel before renewal if no updates are wanted.

### 2. QuantConnect (free)

1. Open a free account (his own step). No payment, no download.
2. The desk writes the code; **he pastes and runs it**; he brings back performance figures and equity curves only.
3. No API on the free plan, and nothing may be smuggled out through logs or charts.

## What it would let the desk test that it cannot test today

- **Momentum books (`pf_stagger`'s S&P 500 half, `mom_rot_sp500`, `mom_div`):** 1998 to 2007 were not used to choose any
  setting; 2008 to 2015 get their missing dead names. This bears on the portfolio draft's open question, whether momentum
  earns more than the market. The Nasdaq-100 half cannot be repeated exactly (no membership history in Sharadar).
- **The market filter:** two long falls (2000-02, 2008) instead of one.
- **US23 c, the profitable calm small-company book:** today about five years; with Sharadar 1999 to 2015 in addition,
  frozen. A "size rank" universe from daily market value stands in for the index.
- **Standing rule "retest on better data":** `sector_rel_resid_mom`, `sector_rel_high_leaders`, `earn_reaction` (8-K
  events from 1998 give filing dates) and the daily relative-strength line. Minute-bar work stays where it is.
- Each of these is a rerun of a frozen rule and needs its own registered row; a **new** rule still needs the owner's word.
  1998 to 2015 is history that published research has long read, so it is not a clean out-of-sample test.

## Questions only the owner can settle with the provider

- **Sharadar:** does an assistant on a consumer plan with training off meet "limited excerpts" and "deletes them within
  thirty days", given longer retention of flagged content? How many delisted companies are priced in 1998 to 2000?
- **QuantConnect:** is it fine that an AI writes the code he runs, and are equity curves with daily values "summary
  results" for the desk's purpose (the terms name equity curves)?
- **Norgate (only if wanted):** may a coding agent on a personal subscription start local scripts that read the database
  and return statistics? Are delisting returns supplied?
- **EODHD (only if wanted):** may statistics be published in a public code repository?
