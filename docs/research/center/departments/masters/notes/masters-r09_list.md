# masters-r09: public registers, the list

66 rows. Written on 31 December 2026 from the lead's knowledge; twelve rows belong to the ten registers the scout looked up ([sources](masters-r09_sources.md), marked S), three were sampled by hand ([sample](masters-r09_sample.md), marked H), and four more had their robots.txt asked (marked R). **Everything not marked is memory and a guess.**
"Cases" = entries a year that touch a US-listed company with 5 million dollars of trade a day (2,285 to 2,985 such companies a year, [counted](masters-r09_count.txt)). "Kept" = is the day on which the public first saw it in the data, unchanged. "Measured" = studies with data after 2010 where known. Last column: the FIRST reason to fall.

**66 rows: none passes with a measured size. One passes the first five points at the edge, with its size unknown (row 18). 15 fall on the date, 22 on the number of cases, 14 on access or terms, 11 on size, 1 on the reader (somebody else was first), 2 were walked.**

| # | What, by whom | First seen, kept? | Cases | Tie to a share | From; access | Measured | Falls by |
|---|---|---|---|---|---|---|---|
| | **Products** | | | | | | |
| 1 | Vehicle recalls (NHTSA) S | day of the report to the office, public day unclear | 200 to 350, few dozen makers | maker's name | 1990s; site refused | 1996 to 2012, four makers: no drift on average to day 63 | access |
| 2 | Vehicle complaints and investigations (NHTSA) S | as row 1 | many, same makers | maker | as row 1 | more complaints, lower return after the recall (t -2.5), scale looks ahead | access |
| 3 | Drug, device and food recalls (FDA weekly report) S | posted day only from October 2022 | 200 to 500 | firm's name, subsidiaries | 2004; interface refused, web pages open | device recalls 2002 to 2005: nothing on the whole | date |
| 4 | Device clearances 510(k), PMA (FDA) S | decision day; posting follows days to weeks later | several hundred | firm's name | 1976; open by night only | none found | date |
| 5 | Generic and other drug approvals by day (FDA) S | day | several hundred, 15 makers | good | open by night only | none found; the firm tells first | size |
| 6 | Reports of injuries by devices (MAUDE) | month | many, 60 makers | good | 1990s | none known | date |
| 7 | Side effects of drugs (FAERS) | quarter | 4 dates | product to maker | 2004 | mixed | cases |
| 8 | Warning letters (FDA) | posted day kept, Tuesdays | 20 to 40 | good | 2005; open | falls on the day, small firms | cases |
| 9 | Inspections of plants (FDA) | rewritten file | 200 | plant to firm | key | none | date |
| 10 | Import refusals and alerts (FDA) | month | few, mostly foreign firms | poor | open | none | cases |
| 11 | Drug shortages (FDA) | day, partly rewritten | under 100 | product to maker | 2012 | none | cases |
| 12 | First challenge to a drug patent (FDA list) | fortnight | about 100, drug names only | product to maker | 2004 | none | cases |
| 13 | Consumer goods recalls (CPSC) | day kept, press release | 50 to 80 | brand to firm | 1973; open | small falls | cases |
| 14 | Meat and poultry recalls (USDA) | day kept, press release | under 20 | brand | open | small | cases |
| 15 | Orphan drug status (FDA) | grant day, posting later | 200, small | good | 1983; open | firm tells first | date |
| 16 | Drug prices to pharmacies by week (CMS) | week kept | 52 dates, 8 makers | poor | 2013; open | none | cases |
| | **Courts and patents** | | | | | | |
| 17 | New federal suits (court dockets) S | filing day; feeds keep no history | thousands | names, many subsidiaries | database barred, others refused | mostly class actions, first day | access |
| **18** | **Patent decisions of the Federal Circuit** S H | **day kept, posted about 8:30 to 11:00** | **217 by the sample (155 to 280); 63 (30 to 120) that could matter** | names, half are subsidiaries or private | **2004; open** | none after 2010, no drift known | **at the edge, size unknown** |
| 19 | Patent office trials (PTAB) S | day | 500 or more | as row 18 | 2012; account and bot check | early ones strong, later none | access |
| 20 | Patent grants | Tuesday | thousands | good | walked (`cross_asset-r02`) | - | walked |
| 21 | Trade mark applications | days after filing | thousands | good | account | yearly only | access |
| 22 | Import bans (ITC, section 337) | day | 50 to 100 | good | account for papers | Chinese firms only | cases |
| 23 | Class actions of shareholders | day | 200 to 400 | good | account | the fall comes before the suit | access |
| 24 | Mass suits (JPML list) | month | 12 dates | poor | open | none | cases |
| 25 | Creditor lists in bankruptcies | day | 100 to 300 | good | fees, sites with terms | -1.9% in five days, 1999 to 2005 | access |
| 26 | Supreme Court, tax court, Delaware | day kept | under 30 | good | open | - | cases |
| 27 | Bid protests (GAO) R | day | 100 to 150 | good | site refused | - | access |
| | **Consumers, work, environment** | | | | | | |
| 28 | Complaints on banks (CFPB) S | published after answer or 15 days, that day not kept | about 100 firms | good | 2011; open | two studies: 0.000 to day 180 | date |
| 29 | Work accidents and fines (OSHA) | rewritten daily, no first day | 1,000 | site to firm | 1972 | none | date |
| 30 | Severe injury reports (OSHA) | months late | 500 | site to firm | 2015 | none | date |
| 31 | Mines: violations (MSHA) | week, rewritten | many, 10 firms | mine to firm | 2000 | falls when reports repeat them | cases |
| 32 | Environment: violations and fines (EPA) | rewritten, no first day | 500 | plant to firm | 1970s | none | date |
| 33 | Emissions by plant (EPA) | year | 1 date | plant | 1987 | falls on the day, 1989 | cases |
| 34 | Union petitions and elections (NLRB) R | filing day, shown a day or two later | 200 to 300 | site to firm | 2010; open | -10% in two years after a union win, 1961 to 1999; about 40 bp in 20 days at most | size |
| 35 | Strikes | day | 20 to 60 | good | open | known by press | cases |
| 36 | Mass layoffs (WARN) S | received day, posting day not kept | several hundred | site to firm | 1990s; largest state refused | layoff only: nothing in a year | date |
| 37 | Visas for skilled staff (Labor) | quarter | 4 dates | good | 2008 | - | cases |
| 38 | Petitions for help after layoffs through trade (Labor, in row 58) H | hour kept | 200 | good | 2000; open | none | size |
| 39 | Data breaches (states, HHS) | report day, posting later | 50 to 100 | good | 2009 | small, shrinking | date |
| | **Money, states, trade** | | | | | | |
| 40 | Defence contracts by day, 17:00 R | hour, kept | 1,000 | subsidiaries | 1994; site refused | none | access |
| 41 | Federal awards (USAspending) | up to 90 days late | thousands | good | walked (`cross_asset-r02`) | small | walked |
| 42 | Tenders of states and cities | hundreds of sites | unknown | poor | mixed | none | date |
| 43 | Tenders of the EU (TED) | day kept | thousands, European shares | names | 2011; open | none; no European prices with vanished firms | access |
| 44 | Research grants (NIH, defence) | award day, posting later | 200, mostly too small | good | 1985; open | none | date |
| 45 | Bank reports (FFIEC) | day of filing not kept | 600 | good | 2001; account for bulk | reaction on the day, near results | access |
| 46 | Fines on banks (Fed, FDIC, OCC) | month | under 50 | good | open | small | cases |
| 47 | Bank mergers (Fed, weekly) | week | 100 | good | open | deal is known | size |
| 48 | Merger clearances (FTC) | day; stopped 2021 to 2025 | 1,000 | good | open | deal is known | size |
| 49 | Dumping and subsidy cases (Commerce) | day kept, hour in row 58 | 50 to 100 | petitioners named | open | petitioners rise at the filing | cases |
| 50 | Shipping papers of imports | paid | thousands | good | paid | - | access |
| 51 | Sanctions and export lists | day kept, press | under 50 | foreign firms | open | on the day | cases |
| 52 | Insurance rate filings | day | hundreds, 10 firms | good | terms to accept | none | access |
| 53 | Casino takings by state | known month days | 10 firms | good | open | everyone waits for them | cases |
| | **Politics** | | | | | | |
| 54 | Lobbying reports | four days a year | 4 dates | good | 1999; open | yearly, large firms | cases |
| 55 | Share trades of members of Congress | day of the report | 5,000 trades | tickers | 2012; Senate asks for a click on terms | after 2012 no lead (Belmont and others 2022) | size |
| 56 | Coverage decisions of Medicare | day | 10, local ones 100 | product to firm | terms to accept | - | cases |
| 57 | Party money | month | many | good | open | none | size |
| 58 | **Federal Register, printed edition** S H | **hour of first view in the text ("Filed 3-9-18; 8:45 am")** | 2,300 names a year, **0 of 28 of weight** | 28 of 44 machine ties true | 2000; open at the printer (govinfo.gov) | none found | size |
| | **Transport, power, networks** | | | | | | |
| 59 | Orders on aircraft (FAA) | hour, in row 58 | 300, five makers | good | 1994; open | small | cases |
| 60 | Delays and stops of flights | no history kept | 10 airlines | good | open | known at once | date |
| 61 | Nuclear plants: output and events by day (NRC) R | day kept | 50 to 100 stops, 15 firms | plant to firm | 1999; site refused | none | access |
| 62 | Power cuts | annual or paid | 40 firms | good | - | none | date |
| 63 | Orders and notices on power and gas (FERC) | day, partly in row 58 | thousands | good | open | tariffs, no news | size |
| 64 | New radio devices (FCC) | grant day | thousands, 40 firms | code to firm | 1990s | none; product known soon | size |
| 65 | Drilling permits and wells by state | day, partly rewritten | thousands, 40 firms | good | mixed | none; oil price rules | size |
| 66 | Security holes in software (CVE list, NVD) S H | time stamp kept, but the maker was first in 19 of 24 | thousands, 40 firms | 26 of 49 by hand | 1999; open | -0.6% on the day 1999 to 2004, later nothing | reader |

Rows 1 to 66 name registers, not rules. Private bodies with open data (app ranks, downloads of software, page visits) are left out where no history is kept; page views, news feeds, weather, trials and company filings were closed before this round.
