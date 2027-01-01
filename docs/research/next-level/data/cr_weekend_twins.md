# cr_weekend_twins: minute bars of currencies and gold against USDT, Binance spot

**Verdict (1 Jan 2027): good for weekend and night questions on twelve pairs, 2020 to 2024. It holds trades, no quotes; thin pairs have many empty minutes.**

Request `docs/research/center/data_requests/cr_weekend_twins.yaml`. Used by `crypto-r11`. Store: `data/store/ext/cr_weekend_twins/` (`raw/` zips as published, `ledger.jsonl` with checksums), 0.65 GB, 593 files. In `scripts/research/center/crypto/`: loader `r11_load.py`,
checks `r11_quality.py` ([output](../../center/departments/crypto/notes/crypto-r11_quality.txt)). Terms and origin as in [crypto_archive](crypto_archive.md): private use, never in git, never on the site.

- **Holds:** PAXG, EUR, GBP (to 2023), AUD (to June 2023), TRY, BRL, ZAR, PLN, RON, MXN, CZK, COP; USDC, BUSD, DAI; ARS; UAH only to August 2021. Not loaded: RUB, NGN, IDRT, BIDR, BKRW, BVND and the BUSD pairs (the loader lists them and goes on where it stopped; its stop time and the head's word come first).
- **Direction:** `USDTTRY` and the like are money per dollar coin; PAXG, EUR, GBP, AUD, USDC, BUSD are the other way round. `r11_bill.py` turns all to dollar coins for one unit.
- **Checks:** checksum of every file; no bar twice, none with a high under its close or buyers' volume over the whole. Holes: ZAR May 2021 to May 2023, USDC October 2022 to February 2023, else at most six hours.
- **Second source:** Kraken, same hour: middle difference 0.11 to 0.12% for euro, Australian dollar and gold, 0.17% for the pound, with Kraken's bounce in it. Bank rate of the day, Tuesday to Thursday: euro 0.12%, real 0.62%, lira 0.61%, **rand 2.3%** (middle).
- **Trap:** the pound of 2021 and 2023 and the euro of 2021 stand 1% and more from Kraken and the bank rate for long stretches, also in the week. The cause was not looked at; such a stretch is no weekend gap.
- **When known:** a bar when it ends. **Ended pairs** stay in the archive.
- **Read so far:** sizes of gaps within a weekend, spreads, dollars. **No price after a Sunday 20:00 UTC was set against an earlier one; whether gaps close is unread in all years.**
