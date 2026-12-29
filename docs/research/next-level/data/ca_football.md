# ca_football: matches of the ten football clubs with a coin on Binance

Loaded 29 December 2026 for request `ca_football` (department cross_asset). Store: `data/store/ext/ca_football/` (15 MB): `raw/` the text files of six openfootball repositories, `clean/matches.csv`, `provenance.jsonl` with the state of each repository.
Code: `scripts/research/center/cross_asset/club_matches.py` (reads the text), `club_count.py` (checks and counts). Licence CC0 1.0, public domain. Copied with `git clone`, the way the project's own pages name; the pages barred by GitHub's robots.txt were not opened.

**Verdict: limits. Good for league and European matches 2021 to 2024 of these ten clubs; not for "what was announced when", and not complete for national cups.**

| Check | Result |
|---|---|
| Matches | 3,292 from August 2020 to the fixtures of spring 2027; to the end of 2024 2,226 |
| League matches a club and season | 38 in every season, 34 in Portugal and in France from 2023/24: complete |
| Without a kick-off time | 210, all from October 2026 on |
| Two matches of a club within 48 hours | none |
| Missing | national cups of France, Portugal and Brazil before 2024/25, Santos' state championship, super cups, club world cups |
| Put off matches | the date played is given; the first date is not. A rule that enters two days before therefore knows a little too much |

**Time zone, stated nowhere, settled in three ways.** (1) Reading: European cups in Central European time, all else in the local time of the league.
(2) Ten matches whose kick-off the lead knew beforehand (from memory), one or more for each of the seven zones and cups: all ten agree. (3) The clocks are the same in summer and winter, so they are local and not UTC; and the coins' own trading volume is highest in the first three hours from the kick-off as read for eight of ten clubs in league
matches and five of nine in Europe, and falls off after the third. The peak is clear for PSG, CITY, BAR, ACM and JUV in Europe and faint in most leagues; for PORTO and SANTOS there is none. There the reading rests on (1) and (2).
