# Data scout: which data would open new ground

26 December 2026. Public documentation and terms pages only. Nothing was downloaded as data, no account, form or key was
used, nothing was screened. Nothing here is a result.

**Marks.** (R) page read through the fetch tool, which summarises: quoted words are as it returned them. (S) search
summary only. (M) from memory. (D) from the desk's own data sheets. "est." is my estimate. **Unverified** means check
before relying on it.

## In short

1. The largest gap is **US stocks with dead companies before 2016**. A free route exists that the desk has not used:
   run the rules **inside QuantConnect** (US equities and fundamentals from January 1998). Nothing can be exported, only
   summary results. The paid route with local files is Sharadar, USD 499 a year.
2. The cheapest decisive test is **first-printed unemployment for other countries** (OECD, Dallas Fed): free, and it
   tests the strongest loss-reduction rule of the search, which today rests on 11 US falls.
3. Several ideas flagged "needs data" stay **blocked**: European stocks with dead names (nothing affordable found that
   reaches back far enough), German free-float rankings (site terms bar it), dated unedited token unlock schedules.
4. **Terms about AI assistants now decide which vendor is usable**, because an AI runs this research. Norgate is out on
   that ground (and needs Windows).

Already in the store, so not to be fetched again (D): US first releases, CFTC positioning 1986 to 2026, VIX futures and
Cboe indices (hold lifted for local research on 22 December), put/call ratios to October 2019, insider trades, 13F,
N-PORT, US auction dates.

## Ranking

Unlocked = ideas the areas flagged, weighted by their priors. Against it: cost, effort, terms risk.

| # | Source | Unlocks | Prior of what it unlocks | Cost | Effort | Terms risk | Needs the owner |
|---|---|---|---|---|---|---|---|
| 1 | US stocks 1998 to 2015 with dead names: QuantConnect (or Sharadar) | momentum half of the portfolio, US23 c, the whole stock family, retest rule | high (largest single limit) | 0 (Sharadar USD 499 a year) | medium to high | low if used as written | account, and running the code; or payment |
| 2 | First-print unemployment abroad | LT28 own keys, `pf_lt05` out of the US, LT31 in part | medium (risk) | 0 | low | low | nothing |
| 3 | Goyal, Welch, Zafirov predictor file | LT44 (short interest) and a market-timing panel already tested by others | low-medium | 0 | very low | unstated | nothing, or a yes to download |
| 4 | Crypto additions (basis, DVOL, stablecoins, sentiment, chain) | co31 to co35, co24, LT26 | weak to medium; co31 first | 0 | low | medium (non-commercial clauses) | decision on "non-commercial" |
| 5 | Dividend payment dates (Massive) | ev60 / LT02, index dividend days | medium, small effect | USD 29, one month | low | medium (delete after cancel) | payment |
| 6 | Filing text without sec.gov | LT19, ev18-type, avoid lists | medium-low | 0 | medium (LM file) to high (full text) | low to unstated | nothing |
| 7 | Gilt, Bund and JGB auction calendars | out-of-country test of `ev20`, a portfolio sleeve | low-medium | 0 | low | low (JGB); others unread | nothing |
| 8 | SEC filing events (deals, tenders, spin-offs) | ev01, ev26, ev27, ev28, ev31 | medium for ev27 (tiny money), low otherwise | 0 | high (parsing) | contact address required | a decision the owner has so far refused |

## The top eight and their first screen

Every screen: development only (stocks and funds to 2021-12-31, coins to 2024-12-31), lag 1, three variants at most,
fixed before looking.

### 1. US stocks with dead companies, 1998 to 2015

**Route A, QuantConnect cloud (free).**
- US equities from January 1998, about 27,500 symbols with splits, dividends, delistings, mergers and ticker changes;
  Morningstar US fundamentals from January 1998 (S). The page says fundamentals come from new feeds since 23 September
  2026 for the whole history (S). Daily and minute bars.
- Free plan (R, [pricing](https://www.quantconnect.com/pricing)): equity data and fundamentals, 1 backtest node, 1
  research node, **10 KB of log per backtest**, no API, no local coding, 200 projects.
- Terms (R, [terms](https://www.quantconnect.com/terms)): "Data provided through QuantConnect may only be used inside the
  QuantConnect platform." Export by any means, AI agents included, is prohibited; own code and summary results may be
  taken out. Robots are barred outside official interfaces. So: code is written here, **the owner pastes and runs it**,
  and monthly returns come back. No data ever reaches this machine or the AI.
- Point in time: universe selection per day is what the platform is built for (M). Unverified: how delisting returns
  are booked (likely the last traded price, so failures look too mild), and whether index members can be had before the
  fund-constituent data begin (M: around 2009). A "largest 500 or 1000 by market value" universe replaces the index.
- **First screen:** (a) the momentum half as written, on the largest 500, 1998 to 2015: excess over the equal weight and
  SPY; (b) the same behind the filter of `pf_stagger`; (c) US23 c's rule on ranks 1001 to 3000. This answers the
  portfolio draft's break-even question (does momentum earn 1.5 to 2.6 points over the market?) on years no setting was
  chosen on. 2000-02 and 2008-09 are both inside.

**Route B, Sharadar (paid, local files).**
- Prices from December 1997 and point-in-time fundamentals from January 1998, dead companies included, S&P 500 history
  from 1998 (D, `paid_sources.json`, read 22 December). Bundle full history USD 499 a year, prices alone USD 299 (R,
  [subscribe](https://sharadar.com/subscribe)). Size est. 1 to 3 GB.
- Terms (R, [terms](https://sharadar.com/terms)): natural persons, personal use. A hosted AI tool may see only excerpts,
  "never a full table, the full history of a security, or a bulk file", and only if it does not train on them and deletes
  them within thirty days. After cancelling, data may be kept if paid annually or for twelve months.
- So: scripts must run locally and print statistics only. That is how the desk works already, but the clause has to be
  written into every agent brief.

**Not recommended: Norgate** (Platinum USD 630 a year, from 1990, index constituents including S&P 500 from 1957, about
25,000 delisted names; R). Its licence (R, [EULA](https://norgatedata.com/subscribe/eula.php)) bars any use of a public
AI service on a personal account that can access the content, directly or indirectly, training off or not; data must be
deleted when the subscription ends; the updater runs on Windows only (S). The free trial gives only two years (S).

**Also looked at:** EODHD (delisted before 2018 end of day only; EUR 199.90 a year; S), FirstRate (EUR 499.95 once, from
2000; D), Massive (10 years on USD 79 a month, so not before 2016; D), CRSP (institutions only; D). No free bulk set with
dead names before 2016 was found. The DoltHub set the store holds has none before 2018 (D).

### 2. First prints of unemployment abroad

- **Dallas Fed real-time OECD data** (R, [page](https://www.dallasfed.org/research/international/oecd)): unemployment
  rate among 13 variables, 26 countries, quarterly vintages 1962 to 1998, one Excel file per country and variable,
  provided "as is". Coverage is uneven.
- **OECD original release and revisions database** (S): monthly vintages from January 1999, spliced to the above.
  OECD content since July 2024 is by default CC BY 4.0; API free, 20 to 60 downloads an hour (S). **Unverified:** that the
  dataset is still served in Data Explorer, and under which dataflow name.
- Also: ECB real-time database, euro area only, vintages from 2001 (S). National real-time files (Bundesbank, ONS,
  Japan): not checked.
- Size: a few MB. Point in time: yes, that is its purpose.
- **First screen:** the frozen `pf_lt05` form, own-country key: (a) countries with monthly first prints from 1999; (b)
  1975 to 1998 with quarterly vintages, lagged a full quarter; (c) the plain 10-month filter beside both. Claim: smaller
  loss than the plain filter at the same return. LT28 found the US key useless abroad, so this is the fair test.

### 3. Goyal, Welch and Zafirov predictor file

- Free spreadsheets and CSV on [Amit Goyal's page](https://sites.google.com/view/agoyal145) (R): monthly predictors
  updated to 2025. No terms stated on the page.
- LT44 cites this paper's re-test of aggregate short interest (Rapach, Ringgenberg, Zhou; from 1973). **Unverified:** that
  the file holds that series and to which year (the page does not say).
- Not point in time: some inputs are revised and the series is detrended over the sample; detrend again with past data only.
- **First screen:** (a) price filter gated by short interest above its past trend; (b) the sign rule alone; (c) none.
  Published evidence: the coefficient has faded (t -1.8). Expect little. Do not mine the other predictors: each is a look.
- **Single-stock short interest (US20)** is a different matter. FINRA's Query API offers public credentials for
  non-commercial use (S, [equity data terms](https://developer.finra.org/sites/default/files/2022-12/Developer%20API%20-%20Specific%20Terms%20-%20Equity%20Data%20%2812-2022%29%5B10%5D.pdf));
  the general API terms of 2026 could not be read; finra.org's site terms forbid robots and building a database (D).
  And exchange-listed stocks may appear in FINRA's free files only from about 2021 (M, unverified), which would leave
  almost no development period. **Check that first; if so, US20 is dead.**
- SEC fails-to-deliver: free, twice a month, February 2004 to now, pipe-delimited (R). A weak proxy (the SEC says fails
  are not evidence of short selling). sec.gov needs a declared contact for scripts; a manual download does not.
- Securities lending: SEC rule 10c-1a reporting now 28 September 2028, publication March 2029 (S). Nothing there.

### 4. Crypto additions

Terms and sources are in `areas/crypto_other.md` ("Data scout"); checked again here only for DefiLlama and Coin Metrics.

| Data | Source, history | Terms |
|---|---|---|
| Dated futures (co31, co32) | Binance archive, BTC and ETH quarterlies from 2020-09; under 20 MB | non-commercial plus own-money trading, automated download allowed (D) |
| Implied volatility (co33) | Deribit DVOL, from March 2021; under 1 MB | personal use (scout) |
| Stablecoin supply (co24) | DefiLlama API; few MB; may be restated | "personal, non-commercial"; only the official API, no robots on the site (R, [terms](https://defillama.com/terms)) |
| Sentiment (co34) | alternative.me, from 2018-02 | attribution (scout) |
| Chain activity (co35, LT26) | Coin Metrics community, daily; some metrics being retired (S) | CC BY-NC 4.0 (S) |

- **Unlock schedules (LT38):** DefiLlama's unlocks are paid (third party: USD 300 a month), and no source of dated,
  unedited past schedules was found. Stays blocked.
- **Other venues' books:** Tardis gives the first day of each month free (S); too thin for anything but checks.
- **First screen:** co31 as written in the area file (basis in its top fifth, next 28 days' worst fall beyond trend and
  volatility); then co33. Four to five years of history: at best a risk rule.

### 5. Dividend payment dates

- Massive (formerly Polygon) dividends: records from 15 January 2000 with `pay_date`; free plan only the last two years,
  every paid plan all history (S). Stocks Starter USD 29 a month (D). Size est. under 200 MB.
- Terms (R, [market data terms](https://massive.com/legal/market-data-terms-of-service)): personal, non-commercial;
  no model training; delete within thirty days after the licence ends. So the screen must run inside the paid month and
  only summary results stay. **Unverified:** how complete early years and delisted names are, and whether a kept daily
  total of payments would count as the vendor's data.
- **First screen:** the published rule (market on days when that day's or the day before's payments rank among the top 50
  of the past 252), 2001 to 2021, against SPY at the same exposure; (b) top 5 days; (c) as an overlay on the momentum
  book's idle cash. Published effect 4.8 bp a day against 2 to 4 bp costs: an overlay at most.

### 6. Filing text, without touching sec.gov

- **Loughran-McDonald 10-X summaries** (R, [page](https://sraf.nd.edu/sec-edgar-data/lm_10x_summaries/)): one row per
  10-K or 10-Q filing, 1993 to 2025, 188 MB: word counts, tone counts (negative, uncertainty, litigious, constraining),
  complexity, file statistics, filing date, CIK. **No licence on that page**; the dictionary page says free for academic
  research, commercial use by licence (S). Point in time by filing date; the word list itself was built later.
- **EDGAR-CORPUS** (R, [card](https://huggingface.co/datasets/eloukas/edgar-corpus)): 10-K text split by section, 1993 to
  2020, about 220,000 filings, 40.7 GB, tagged Apache-2.0.
- **Earnings calls:** no free set with clear terms was found (not searched deeply; scraped transcript dumps are not usable).
- **Peers from text (LT18):** published by the authors, terms still unchecked.
- **First screen:** summaries file only: (a) avoid the fifth with the largest rise in negative and uncertainty share
  against the firm's last filing of the same type; (b) the largest change in length; (c) with US23 c. S&P 500 from 2010
  and small caps from 2016, or 1998 on through route 1A if the file may be uploaded (not checked). True "lazy prices"
  similarity needs the full text, 2016 to 2020 only on the local panel.

### 7. Government auction calendars outside the US

- Japan: Ministry of Finance, every JGB auction since April 1979 in Excel, Public Data License 1.0 (S,
  [page](https://www.mof.go.jp/english/policy/jgbs/auction/past_auction_results/index.html)). UK (DMO) and Germany
  (Finanzagentur) publish theirs (M, pages and terms not read). The store already has computed gilt, Bund and JGB returns.
- **Prior is lowered by what I found:** a San Francisco Fed paper is summarised as saying the post-auction yield fall is
  peculiar to US Treasuries, and a study finds only limited evidence of an auction cycle in Germany (both S, not opened).
- **First screen:** `ev20` unchanged (longest-bond auction to month end) on (a) JGB, (b) gilts, (c) Bunds, each with the
  month-end part alone beside it. A null would cost `ev20` some belief; a positive would be the first evidence outside
  the sample it was found in. Computed curve returns: no traded price.

### 8. Corporate events from SEC filings

- Free: full index from 1993, full-text search from 2001 (S). Deal terms (8-K, DEFM14A), tender offers (SC TO-I), 13D,
  spin-offs (Form 10). Point in time by acceptance time. Size depends on the selection (est. tens of GB for documents).
- Access (S, [SEC](https://www.sec.gov/os/accessing-edgar-data)): 10 requests a second at most and a **declared user
  agent with contact details**; undeclared tools are refused. The owner ruled out sending a contact address (D,
  `DECISION.md` section 8), and that holds until he says otherwise.
- **First screen, if allowed:** ev27 first (count odd-lot tenders since 2016 and their premium; no return model needed),
  then ev26 (cash mergers, spread against the stated price).

## Looked at and not ranked

| Source | What it is | Why not |
|---|---|---|
| Cboe site data (VVIX, SKEW, term structure, put/call) | most of it in the store | (R, [terms](https://www.cboe.com/terms), 16 November 2022) one personal copy; no storage "in an electronic retrieval system", no derived works, no use to verify other data without consent. Automated access not mentioned. Narrower than a research store; the owner allowed local use on 22 December |
| OCC volume by symbol | daily calls and puts per underlying, scriptable batch query (S) | terms page answered 403; no area flagged an idea that needs it |
| VIX and CME futures | VX in store; CME Globex from 2010 at Databento, usage priced, USD 125 starting credit (S) | term-structure ideas were not flagged as blocked, except co23 and futures-hours versions of IN24, which is "not new". Daily bars would cost little (est.). AI and retention clauses not found |
| Imbalance messages (IN24) | Databento exchange feeds, paid | the signal is already the desk's 15:40 book |
| ETF shares outstanding and flows | issuer files; N-PORT from 2019 (D) | issuer terms on automated access not found; no idea flagged |
| Closed-end fund discounts | CEFConnect and fund files | the store's set has living funds only (D); no dead-fund source found |
| European stocks with dead names (LT39, LT40) | EODHD EUR 199.90 a year | non-US history mostly the last 6 to 7 years (S): useless before 2019. No affordable source to 1995 found |
| German index ranking and free float (LT43) | STOXX selection lists, monthly, public (S); yearly ranking files 2010 on (S) | the legacy page and the terms page answered 403; search summaries of the conditions of use say robots are barred and, for DAX, downloading and saving too. Only with written permission |
| Single preferred shares, headlines, German squeeze-outs | LT25, LT22, LT41 | no free source with clear terms looked for in depth |

## What needs the owner

1. **QuantConnect:** open a free account, paste code and run it (nothing leaves but summary numbers). Or **pay Sharadar**
   (USD 499 a year) and accept the clause about AI tools.
2. **USD 29** for one month of Massive, if the dividend-day overlay is wanted.
3. **"Non-commercial":** is trading his own money covered for CC BY-NC data (Coin Metrics)? Binance's terms say yes for its
   own archive only. Also: check that model training is off in the AI account (required by Binance and by several vendors).
4. **SEC contact address:** stays refused unless he changes it; without it, number 8 is off.

Numbers 2, 3, 6 (the summaries file) and 7 are free and need no account; each still needs the lead's go to download.
