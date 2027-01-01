# ruff: noqa: E501
"""crypto-r11: checks of ext/cr_weekend_twins. Counts only, no price printed."""
import json
import zipfile

import pandas as pd
import r11_bill as r

led = [json.loads(x) for x in open(r.STORE / "ext/cr_weekend_twins/ledger.jsonl")]
print("files", sum(x["state"] == "done" for x in led), "missing in the archive", [x["key"][-24:] for x in led if x["state"] == "missing"], f"{sum(x.get('bytes', 0) for x in led) / 1e9:.2f} GB")
assert not [x["key"] for x in led if x["key"][-11:-4] >= "2025"]
print(f"{'pair':9s} {'from':10s} {'to':10s} {'months':>6s} {'rows':>9s} {'twice':>6s} {'bad':>4s} {'no trade':>8s} {'hole h':>7s}")
for d in sorted(r.RAW.iterdir()):
    parts = []
    for f in sorted((d / "1m").glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            parts.append(pd.read_csv(z.open(z.namelist()[0]), header=None, names=r.COLS))
    x = pd.concat(parts)
    t = pd.to_datetime(x.t, unit="ms")
    bad = (x.lo <= 0) | (x.h < x[["o", "c"]].max(axis=1)) | (x.lo > x[["o", "c"]].min(axis=1)) | (x.buy_vol > x.vol * 1.000001) | (x.buy_quote > x.quote * 1.000001)
    hole = t.sort_values().diff().max() / pd.Timedelta("1h")
    print(f"{d.name:9s} {t.min():%Y-%m-%d} {t.max():%Y-%m-%d} {len(parts):6d} {len(x):9d} {int(x.t.duplicated().sum()):6d} {int(bad.sum()):4d} {(x.n == 0).mean():8.0%} {hole:7.1f}")
