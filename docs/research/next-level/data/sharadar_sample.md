# sharadar_sample: the free part of Sharadar, loaded to judge the paid set

Loaded 29 December 2026 on the owner's order, before anything is bought. Store: `data/store/ext/sharadar_sample/raw/` (41 MB), `provenance.jsonl` (file, rows, sum). Code: `scripts/research/sharadar/sample_load.py`, `sample_check.py`. **Never in git, never on the site.** No strategy was tested.

## What is free
By the vendor's pages (`sample`, `docs/faqs`, `llms.txt`, read 29 December 2026), with the sample key printed there for everybody, no account:
- **Whole:** list of all securities with the vanished ones (74,987 rows), S&P 500 members with all changes and quarterly lists, data dictionary.
- **Last five years only:** every other table for the 30 Dow Jones companies, SPY.

**Terms** (`terms`, read whole): natural persons, personal use; no passing on; results that cannot rebuild the data may be kept and shown. A hosted AI service may see "limited excerpts only", never a full table, the full history of a security or a bulk file, and only if it does not train on them and deletes them within thirty days. So programs print counts and differences, no tables.
robots.txt of the site allows everything; the one of the interface names no ban.

## What was found (`sample_check.py`)

**Prices: they agree with ours.** 30 companies, 37,260 days since January 2022: the daily return differs by more than 0.1% on 7 days, by more than 1% on one. All but Apple's three days in February 2022 lie at a dividend or a spin-off. Over the whole span the middle company differs by 0.01%.
- Honeywell, 29 June 2026 (spin-off and reverse split): -3.4% there, -6.4% in `us_panel`. **Not settled which is right; one to look up at the next check of the data layer.**
- Honeywell, November 2022: their dividend stands a day later than ours. Dates of dividends deserve a check before any test that lives on them.

**Vanished companies: there.** 14,844 of 21,107 shares are delisted ones. US common shares listed at year end: 7,428 in 1998, 5,642 in 2005, 4,573 in 2015. Each year 5 to 12 in 100 vanish (more in 2022 to 2024). Of our own 2,172 vanished companies since 2016 their list knows 99.8% by symbol, 90% with the same last day within a week.
- 1998 has half as many vanished companies as 1999 (442 against 871): **the first year may be thin; begin tests in 1999.**
- Company accounts exist for 96 to 99 in 100 of those that vanished from 1998 to 2020, for only 60 to 73 in 100 from 2021 to 2024.

**S&P 500 members:** every member of every year since 1998 has a price span there. In our store of 14 December 2026 it was 51% of the members of 2000, 58% of 2005, 69% of 2010, 78% of 2015 (`mom_rot_sp500/coverage.csv`; later sets filled gaps mainly from 2011 on).

## What the sample cannot say
Whether the prices of vanished and of small companies are good: the sample holds only the largest living ones. Whether spans have holes. What a delisting paid (table `actions`, paid). All of it is the first check after a purchase, before any test.

## Plans, 29 December 2026
Everything, full history: USD 69 a month or 499 a year. Prices and actions alone: 39 or 299. After a month's plan the files are deleted within 30 days of its end, results stay; after a paid year the files may be kept.

**Bought by the owner on 29 December 2026:** "Prices", full history, monthly. He goes on paying, so the files stay in the store while the subscription runs. If it ends before twelve paid months, they are deleted within 30 days; after twelve they may be kept (terms, section 10).
