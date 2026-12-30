# events_flow-r06 sources: Deribit 08:00 UTC expiry and reversal (scout, 30 Dec 2026)

## Answer
**The size is not public in anything we may read.** No basis points, per cent, t value, mean or median was found for the move before or after 08:00 UTC. The study exists, is peer reviewed and claims a "statistically and economically significant" reversal. It is open access (CC BY), but the only open location found is ScienceDirect, which answered 403. No after-cost trading result was found anywhere. Under "size in the source first", the source gives no size.

## A. Weiss, Gaudiosi, Zhou, Webb (2026), "Bitcoin option expiration, gamma exposure, and intraday price reversals", FRL 107, 110340, https://doi.org/10.1016/j.frl.2026.110340
How read: **abstract** (OpenAlex, rebuilt and paraphrased by the fetch tool), Crossref record with reference list, Semantic Scholar record (no abstract), press article https://www.securities.io/bitcoin-options-expiration-spot-price-reversals/ (read in full; secondary). Full paper: **not read**.

| Question | What is known | Source |
|---|---|---|
| 1. Size, error, mean/median | not public | - |
| Money figure | about USD 50 million a year moved from option buyers/writers; not convertible to bp from what is shown | abstract |
| 2. Window | fall starts about 1 hour before expiry; price reverses and settles within next 90 min "around the initial 7 am price level" (time zone not stated) | press |
| 2. Condition | "concentrated on days with sufficiently large at-the-money open interest", above the 90th percentile. How near is at the money, decile over whole sample or trailing, time of the open interest: unknown | press |
| 2. Gamma | stronger when cumulative gamma exposure is negative (dealers net short). How signed (trade sides?): not public. They use Deribit option transaction data | abstract, press |
| 3. Direction | press: **downward** before, then back, for the top decile. Abstract says only "return reversal". Whether it is conditioned on the sign of the first move: unknown | press, abstract |
| 4. Fridays/month ends | not public | - |
| 4. Coin, venues | Bitcoin only (no Ether seen); Deribit perpetual plus the index's spot venues (Binance, Bitfinex, Bitstamp, Bittrex, Coinbase, FTX, Gemini, HTX, Kraken, OKX) | press |
| 4. After costs | nothing found | - |
| Sample | 1 Jan 2021 to 31 Dec 2023, 1,059 days, 5-minute returns. Expiring open interest about USD 500 million a day; about 14,000 contracts, of which at the money about 891 calls and 715 puts | press (it also says "two years", which is wrong for 2021-2023) |

Earlier paper, same first three authors: "0DTE Gambits: Delta Hedging and Endogenous Market Manipulation at Bitcoin Options Expiry", 2024, https://doi.org/10.2139/ssrn.5012508. **Read: title, authors, dates only** (Crossref). SSRN page 403. A third-party Scribd copy exists and was not opened. No conference version or author copy found. The title suggests the authors first framed it as manipulation (inference).

Note on the rule: with a mean over 07:30-08:00 as settlement, "fall before 08:00" partly overlaps the settlement window; the exact entry minute decides and is not public.

## B. Other studies
| Study | Years, market | Size | Condition | Read |
|---|---|---|---|---|
| For, US shares: Ni, Pearson, Poteshman 2005, JFE 78:49; 2004 version https://optionmetrics.com/?p=1084 | optioned US shares, years not read | returns altered by at least **16.5 bp** on average on expiry date (working-paper abstract; about USD 9 bn) | expiry day, clustering at strikes; dealer hedging and firm traders | abstract of 2004 version |
| For, index: Baltussen, Da, Lammers, Martens 2021, JFE 142:377, https://academicweb.nd.edu/~zda/intramom.pdf | 60+ futures, 1974-2020 | equity-index timing on the last 30 min: 6.86% a year, Sharpe 1.73, before costs (about 2.7 bp a day, my division); reverts over the next days | only clear on negative dealer gamma days (S&P, 1996-2020). This is momentum, not reversal | authors' PDF, excerpts |
| For, S&P futures: Golez, Jackwerth 2012, JFE 106:566, https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:566-585 | S&P 500 futures, to about 2009 | notional shift at least USD 115 million per expiry day; no bp seen | pull to at-the-money strike; push away before index option expiry | abstract |
| Against (later data): "Does Options Open Interest Pin the Underlying?" 2026, https://doi.org/10.5281/zenodo.19540115, not peer reviewed | SPY/E-mini, 2016-2025, 2,294 days | **no pinning**; top at-the-money open interest days have 16% wider ranges | author reads it as a regime change | abstract (paraphrase) |
| Partly for, futures: Blasco, Corredor, Satrustegui 2023, IREF 85:647, https://doi.org/10.1016/j.iref.2023.02.013 | Bitcoin, CME monthly futures expiry (16:00 London), not options | significant changes in volume, volatility, returns; no size in abstract | nearer to maturity, stronger | abstract (paraphrase) |
| Against: Plastun, Khomutenko, Bashlai 2022, JRFM 15:92, https://doi.org/10.3390/jrfm15020092 | Bitcoin, daily and weekly, 2018-2021 | expiry days: no significant difference; expiry weeks positive about 65% | futures/option expiry calendar; daily data cannot see an intraday effect | abstract (paraphrase) |

Vendor notes, weak, search summary only: "Cayo Largo" (1,224 Deribit settlements, Mar-Sep 2026, six coins): volatility 12 h after/before settlement was 1.31 (median) for Fridays with large and with small expiring gamma alike (about volatility, not direction; original not found). Max pain: basischarts says Bitcoin ended closer to it in 36% of cases (Sep-Nov 2026). https://swolecharts.com/options/max-pain-record (read, excerpt): 180 days, BTC within 1% of max pain an hour before expiry 62%; no price path around 08:00.

## C. The case against
- **Every day is an expiry day** on Deribit, so there is no clean "no expiry" control; only low versus high open interest at the same hour. Whether the paper controls for the hour beyond that split: unknown.
- **Nobody found** showing the same fall-and-turn at 08:00 UTC on small-expiry days, or any basis-point event study of the 08:00 funding stamp. Not found is not evidence of absence.
- Hansen, Kim, Wimbrough, https://arxiv.org/abs/2109.12142 (abstract): Bitcoin and Ether volume and volatility show regular hour and minute patterns tied to algorithms and funding times. Activity, not returns: a volume jump at 08:00 does not need options.
- Baur, Cahill, Godfrey, Liu 2019, FRL 31:78, https://ideas.repec.org/a/eee/finlet/v31y2019icp78-92.html (abstract): seven exchanges, hour-of-day return anomalies exist but **do not persist**. Years not in the abstract.
- https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/ (excerpt): Gemini hourly, Oct 2015-Feb 2022, no statistically negative hour; weakest 03-04 UTC, strongest 22-23 UTC. No figures given for 07-09 UTC.
- Practitioner claims that reversals cluster near the 08:00 and 16:00 funding stamps: no method, search summary only. A GitHub event-study log (https://github.com/jienotas/funding-rate-event-study, search summary) says settlement cannot be separated from the clock hour.
- Selection: three years (2021-2023), one coin, top tenth (about 106 days), dealer sign estimated; a short letter. Our data after 2023 are a true later test. Daily expiries grew since; whether the effect survived is unknown.

## D. SMU thesis (risk reversal)
Search summary only; library page not opened. Neo Meng Hwee, PhD, 2026: Deribit daily, Apr 2021-Dec 2025, 1,723 observations; 25-delta 90-day risk reversal forecasts Bitcoin return, significant at 1% in a 13-variable regression (Newey-West), mostly day one, no reversal through day six. **No size and no trading result seen.**

## Closed or not opened
- sciencedirect.com: 403, one try. papers.ssrn.com: 403, one try. ink.library.smu.edu.sg and cryptoslate.com: closed before, not opened.
- Not opened on purpose: Scribd copy, ResearchGate, OpenAlex's stored PDF, news sites that may republish cryptoslate.
- No page carried instructions to act on (one Semantic Scholar notice asks for an e-mail on another service; not used).
