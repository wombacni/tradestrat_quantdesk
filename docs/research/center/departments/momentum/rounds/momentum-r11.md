# Round `momentum-r11`: all shares of a foreign exchange

Opened 1 January 2027 (31 December 2026, 23:40 UTC). Stage `scouting`, step one: files, terms, size, cost. **No return is computed.**

## What I change after the last feedback

- Round 10 said: a near miss on the years that chose a rule is no half success. So no rule is brought here. The ground is the question, and its newest four years stay closed from the first file on.
- Lesson 59: a list of companies that live today flatters. Markets whose files leave out the vanished ones are dead at once, however good the rest.
- Terms come before anything else. One refusal ends a site.

## What the desk already did abroad (searched: brazil, india, poland, jkp, intl_stocks, country funds, emerging, foreign, international, exchange, delisted, survivors)

- `ext/jkp`: finished factor returns by country, made by others, monthly, before costs. Used as context (`x_published_single_signals`, sectors abroad in `momentum-r02`). No single share, no volume, no cost.
- `ext/intl_stocks`: 580 large shares of five foreign indices, members of today only. Used as a second market for US rules (`mom_div`, `risk_layer`, `learned_weights`). Survivors only, so it may describe, never prove.
- Country funds: `mo_country_year`, `ca_home_market_closed`, `reversal_open_funds`. These are baskets bought in New York.
- `cross_asset-r02` read about shares abroad; no exchange's own files were loaded.
- Brazil, India, Poland: no entry at all.

Another question here: every share of one exchange, with those that vanished, from the exchange's own files, and the whole spread of many simple rules against chance.

## Sources read

One scout, note [`momentum-r11_exchanges.md`](../notes/momentum-r11_exchanges.md) with the terms word for word. Brazil and twelve other exchanges were touched, more than the seven allowed: five of them ended at the first answer and were replaced. I read the note whole. The clause that ends Brazil I confirmed in a search summary of B3's own page, because the site is closed now.

## The table

| Market | Open to programs, storing | 100 shares over 1 m dollars a day | Round trip under 0.6% | Vanished shares inside | Splits, dividends | Word |
|---|---|---|---|---|---|---|
| **Brazil B3** | **no**: the page of the files forbids automated collection, "including by artificial-intelligence tools, for any purpose, commercial or not" | not examined | not examined | not examined | the page says prices are not adjusted | dead by terms |
| India NSE, BSE | **no**: "systematic or automated data collection" forbidden | - | - | - | - | dead by terms |
| Tel Aviv | **no**: no building of data sets | - | - | - | - | dead by terms |
| Oslo and all Euronext | **no**: no databases by systematic retrieval | - | - | - | - | dead by terms |
| Johannesburg | **no**: robots.txt bars Claude by name | - | - | - | - | dead by robots.txt |
| Istanbul, Bangkok, Jakarta | **no**: 403 on robots.txt | - | - | - | - | refused |
| Nordics (Nasdaq) | connection broken off at robots.txt | - | - | - | - | taken as refused |
| Santiago, Mexico | terms not readable | - | - | - | - | not cleared |
| **Warsaw** | nothing forbids it, nothing allows it in words | **no: 37 in 2021** | **no** at a usual commission | likely, unchecked | sold by the exchange, not in a free list | **dead by size** |

## Warsaw, counted without a price file

The exchange's yearly bulletins (PDF) give turnover and average spread for each share. Three were read, 3.5 MB together, from gpw.pl: 2011, 2016, 2021. Program `r11_breadth.py`, output [`momentum-r11_warsaw_breadth.txt`](../notes/momentum-r11_warsaw_breadth.txt). The sums meet the bulletins' own totals (313.3 against 313.2 bn zloty for 2021, 189.4 against 189.3 for 2016; the 2011 lines hold 99.1% of turnover).

| | 2011 | 2016 | 2021 |
|---|---|---|---|
| Shares over 1 m dollars a day | 37 | 28 | 37 |
| over 0.5 m | 52 | 37 | 56 |
| over 0.1 m | 125 | 97 | 119 |
| Middle spread over 1 m, over 0.1 m (bp) | 32, 87 | 19, 53 | 17, 56 |
| Twenty largest, part of turnover | 81% | 81% | 79% |

- **2025, estimated:** turnover was 1.50 times that of 2021 (470.3 bn zloty, press release of the exchange, 23 March 2026). Had every share grown alike, 50 would pass the million. Not measured.
- **Cost:** commissions of 0.29% a side are usual at Polish brokers (search summary, not a price list; [freenance.io](https://freenance.io/narzedzia-finansowe/porownanie-kont-maklerskich/)). Twice that is 58 bp, with the spread 75 for the 37 large shares and 114 for the 119 over 0.1 m. One broker is said to ask nothing up to 100,000 euros a month (search summary; [finwire.pl](https://finwire.pl/rankingi/konta-maklerskie)); then the large shares would pass and the breadth would still be missing.
- **Would a lower bar help?** A small account does not need a million a day. At 0.1 m there are about 119 shares, but then half of them cost over 56 bp in spread alone.
- **Files not opened:** no price file was loaded, so columns, vanished names and marks for dividends stay unchecked. They no longer decide anything.

## Proposal

**No market passes. Close the ground as it stands.** No data request, no plan of 20 to 30 rules: a plan for a market that is not there would be written for nothing.

What could open it again, all for the head or the owner:
1. A written permission from B3 (or NSE) to read the yearly files by program for private research. That is a letter in the owner's name, so his step.
2. Bought prices of a foreign market with its vanished companies. Paid data, so his decision.
3. Korea was not asked in this round (the limit was seven others). No claim about its files or terms is made here.

## Slips

- The scout asked for one further B3 page in the same batch as the page with the clause, before it was read. It was not used. Nothing was asked there afterwards.
- I read the three Warsaw bulletins without a data request: published reports of 0.6 to 2.2 MB each, no price files, but the site's terms are silent. The head may judge that otherwise.

## What the next round should do

Not another list of exchanges. If the owner gets a permission or buys a market, start at point 3 of the charter with a count, as here: the yearly bulletins of an exchange answer size and spread in an hour, before anybody asks for price files.


## Feedback of the head

**Verdict (1 January 2027): closed before any price file.** Ten of thirteen exchanges bar programs, Brazil on the page of the files itself; Warsaw is open and too small. My charter called Brazil a likely yes on the word of a search summary; the terms should have been read before I opened the round.
**The three bulletins from Warsaw:** published reports, terms silent, 3.5 MB: in order. **The further B3 page** in the same batch: noted, not used, nothing follows. The scout's number of exchanges was more than I ordered and did no harm.
**Good:** cost and breadth from the exchange's own yearly report in an hour, before anybody asked for prices. That is the way to look at any new market.
**Where next:** not another list. A written permission or bought prices are the owner's step (`docs/WORKPLAN.md`, open points). `ext/jkp` holds finished factor returns of these countries; they were used on the same night in `cross_asset-r09` and gave no direction.
