# alpaca_auctions: opening and closing auction prints of US stocks, 2017 to 2021

Store: `data/store/ext/alpaca_auctions/`. Status: **loaded and checked, limits, 28 Dec 2026**; the official print is chosen by the final rule below (846 of 851 units, 5,472,736 prints, 1,903 names, 2017-01-03 to 2021-12-31, 88 MB). **Never in git, never on the site.**
Request: `docs/research/center/data_requests/ef_open_auctions.yaml` (approved by the owner). Using the owner's Alpaca access is **his
exception of 28 December 2026 to protocol section 8** ("do not use the owner's API keys"), **for this set only**.

Load: the owner starts `scripts/research/center/events_flow/auctions_pull.py` (no arguments) in his own terminal; the key comes from the
environment or is typed, and is written nowhere. Then `auctions_final.py` and `auctions_sound.py` (no key, no network; `auctions_check*.py` are
the earlier rounds). Tests: `auctions_test.py`, `auctions_check_test.py` (made-up data).

## Source and terms
Alpaca market-data host, `/v2/stocks/auctions`, consolidated tape (`feed=sip`). Terms as noted in `docs/DATA.md` for the other Alpaca sets
(personal use, no redistribution); **not read again** for this set.

## Condition codes and exchange letters (read 28 Dec 2026)

| code | meaning | where read |
|---|---|---|
| `O` | market center opening trade (UTP: "opening prints") | Alpaca FAQ; CTS spec; UTP spec |
| `Q` | market center official open: "the market center generated opening price" | the same |
| `6` | market center closing trade (UTP: "closing prints") | the same |
| `M` | market center official close: "the market center generated closing price" | the same |
| `5` | market center reopening trade | Alpaca FAQ; CTS spec |

Exchange letters (CTS, participant ID): `A` NYSE American, `N` NYSE, `P` NYSE Arca, `T` Nasdaq, `Z` Cboe BZX, `B` Nasdaq BX, `K`/`J` Cboe EDGX/EDGA,
`V` IEX, `D` FINRA. The UTP spec gives `Q` for Nasdaq (tape C). "Market center" means any exchange that runs an opening, so a stock can carry `O` and `Q`
from more than its listing exchange. **Neither specification says which exchanges send which code**; counted in the data (final rule below).

Pages read: [Alpaca market-data FAQ](https://docs.alpaca.markets/us/docs/market-data-faq) (table "How are bars aggregated"),
[historical auctions](https://docs.alpaca.markets/us/reference/stockauctions-1) ("every price / exchange / condition triplet is only shown once, with its
earliest timestamp"; the condition and exchange lists themselves are API calls that need a key and were not made),
[CTS Pillar output specification](https://www.ctaplan.com/publicdocs/ctaplan/CTS_Pillar_Output_Specification.pdf) (v2.11b, 29 Jan 2026),
[UTP binary specification](https://utpplan.com/DOC/UtpBinaryOutputSpec.pdf) (v4.1, Sep 2026). robots.txt: docs.alpaca.markets and ctaplan.com allow
these paths; utpplan.com has none. Terms: [Alpaca Terms and Conditions](https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf): personal,
non-commercial use; no copying or distribution for publication without written consent. The two plan sites show no terms link on the pages read.

## What it will hold
| file | content |
|---|---|
| `raw/<unit>.parquet` | one row per print: `label symbol date side t x p s c extra`; every print of every answer |
| `state/`, `plan.json`, `manifest.csv`, `provenance.jsonl` | units of names, counts, checksums, refused names |
| `sample.json`, `estimate.json` | the measured sample and the projection from it |

Names: members of the day of the S&P 500, 400, 600 and Nasdaq-100, under the symbols and `asof` of the desk's minute and daily loaders.

## Final rule and its checks (plan `ef_gap_auction`, section 4; `auctions_final.py`, `auctions_sound.py`; 28 Dec 2026)

- **Official opening:** the largest `O` print of the day of **any** exchange; if none, the largest `Q`. **Official close:** the largest `6`, else
  the largest `M`, else the raw daily close.
- **Listing exchange of the day:** the exchange that sent the official opening (`N` = NYSE; `T` and `Q` = Nasdaq). It only sorts cases.
- **Unsound:** the print's minute is not the largest of 9:30 to 9:44 **and** the print is under a quarter of that largest minute's volume.

| check | result |
|---|---|
| Nasdaq-100, days without a gap, against the Databento opening cross | 0 of 91,894 differ by more than 0.5 bp (upper 95% bound 0.003%); no day on which only one of the two shows a gap |
| closing against the Databento closing cross | 0 of 114,156 over 0.5 bp |
| `O` and `Q` of the same exchange | 255,817 days, price and size identical on all; `Q` comes from the listing exchange only from late 2020 on |
| NYSE: second exchange with an `O` over half as large | 88 of 1.14 million days |
| unsound, days without a gap | Nasdaq 6.6% (all false alarms: the print is proven true), NYSE 4.7% |
| unsound, order days | Nasdaq 4.3%, NYSE 2.6%. The draft bar of 2% on the NYSE is **missed by the letter**; whether it is replaced is the head's decision |
| close against the raw daily close | NYSE equal 99.22%, over 1% apart 0.02%; Nasdaq 97.63%, 0.00%; others 83.68%, 0.63% |

Source of the figures: `docs/research/center/departments/events_flow/notes/events_flow-r01_final_print.txt` and `_soundness.txt`, and the plan.

## Earlier rounds and protocol checks (`auctions_check.py`, `auctions_check2.py`, `auctions_check3.py`)

**The two rules tried first are void** and their tables stay in `ef_r01/auc_*.csv` for the record. (1) Listing exchange taken from the `M` print of
D-1: wrong exchange on 17% of order days (other exchanges send `M` too). (2) "Sound" as at least half of the print's own minute: in the minute bars
a Nasdaq auction is counted twice (the print is at most 50.00% of its minute), so "and" threw out 91% of the Nasdaq and 18% of the NYSE days
without a gap. The double counting is inferred from these shares, not from a vendor statement.

The rows below were measured with the earlier choice of print (listing exchange = largest closing trade of the 20 days before, `Q` else `O`); they
were not recomputed with the final rule.

| protocol check | result |
|---|---|
| duplicates | 0 exact doubles; same code twice for one label, day and listing exchange: 104,378 openings, 100,972 closings (mostly the same Nasdaq auction sent as `T` and `Q` from April 2021); the larger taken |
| gaps | member-days **with minute bars** 1,842,122: official opening 1,839,728, none on the listing exchange 2,382, day absent 12. Not loaded (December 2021 of RAVN, UFS, MDP, DSPG, HRC, KSU; 5 units): 101 member-days, "no auction data", none with bars, no order day |
| names without a row | 271 names of units (256 of unknown exchange, 9 Nasdaq, 4 NYSE, 2 OTC; by year in `auc_empty.csv`): 14,704 member-days of 219 names fall inside such a window; none has minute bars, so none is an order day |
| zero and negative | prices 0, sizes 0 |
| jumps | official opening over 40% from the last close: 97 of 1,869,696 label-days; official close over 40% from the one before: 292 of 1,870,956 (split days out; not looked up one by one) |
| time zone | `t` is UTC; official openings before 9:30 New York: 0; after 9:35: 4,857; after 15:30: 0 |
| vanished names | member-days with bars of companies that later vanished: 377,865, of them 431 without an official opening, 11 without data |
| 50 values against the second source | Nasdaq-100 opening (days without a gap) 50/50 and closing 50/50 equal to the Databento cross |
| one published figure rebuilt | **not done**: the free exchange totals are market-wide and the set holds index members only |
| close against the raw daily close | NYSE equal 99.95%, over 1% apart 0.02%; Nasdaq 99.39%, 0.00%; NYSE American 92.7%, 0.55%; Cboe BZX (816 days) 40%, 0.99% |

**Last weeks of a company:** 271 order days (0.47%) in the 60 sessions before a company's last day: stock merger 86, good standing 91, deal pattern 55,
cash merger 36, other 3.

## Known limits
No NYSE official price exists elsewhere in the store, so for NYSE names nothing independent confirms the print: the soundness check shows no sign
of false NYSE prints and cannot prove there are none. The vendor shows each price, exchange and code once with its earliest time stamp. Later
corrections in the vendor's history: not checked.

## Verdict
**Limits.** Good for the official opening of Nasdaq-100 names (equal to the exchange cross) and for closes. NYSE openings are usable with the final
rule and the soundness repair, but are not independently confirmed (2.6% of order days unsound). Do not use the two earlier rules (listing exchange
from `M`; "half of its own minute"). Never for anything from 2022 on (not asked for).
