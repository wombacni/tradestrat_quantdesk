"""The check on 2022 to 2024 with the second person's engine: four forms, their figures and their
ledgers."""

import json
import sys

import numpy as np
import pandas as pd
from ck_common import SCRATCH, wr_inputs, wr_settings
from ck_engine import Book, Data, Rules
from crypto_base import tables

FORMS = {
    "stakes": Rules(),
    "stress": Rules(maintenance=0.10),
    "cap": Rules(cap=0.04),
    "dearer": Rules(netted=False),
}
FIRST, LAST = pd.Timestamp("2022-01-08"), pd.Timestamp("2024-12-31")


def load():
    o = np.load(SCRATCH / "orders.npz")
    cfg = wr_settings.config()
    um = wr_inputs.filled(cfg)
    times = tables.grid("um", 60)
    r0 = int(o["rows"][0])
    cut = {
        k: np.ascontiguousarray(np.asarray(um[k])[:, r0:].T)
        for k in ("open", "high", "low", "close", "trades", "hs", "funding")
    }
    mark = pd.DataFrame(cut["close"]).ffill().to_numpy()
    data = Data(
        cut["open"],
        cut["high"],
        cut["low"],
        mark,
        np.nan_to_num(cut["trades"]) > 0,
        cut["hs"],
        np.nan_to_num(cut["funding"]),
    )
    top = np.split(o["top"], np.cumsum(o["n_top"])[:-1])
    low = np.split(o["low"], np.cumsum(o["n_low"])[:-1])
    orders = {int(r) - r0: (x, y) for r, x, y in zip(o["rows"], top, low, strict=True)}
    return data, orders, times[r0:], list(wr_inputs.coins("um")["coin"])


def figures(daily: pd.DataFrame) -> dict:
    r = daily["ret"]
    ann = float(r.mean() * 365)
    vol = float(r.std() * 365**0.5)
    eq = np.r_[1.0, np.cumprod(1 + r.to_numpy())]
    dd = float(np.max(1 - eq / np.maximum.accumulate(eq)))
    return {
        "days": len(r),
        "return": ann,
        "volatility": vol,
        "sharpe": ann / vol,
        "largest_loss": dd,
        "before_costs": float((r + daily["cost"] / daily["e0"]).mean() * 365),
        "cost": float((daily["cost"] / daily["e0"]).mean() * 365),
        "funding_paid": float((daily["funding"] / daily["e0"]).mean() * 365),
        "traded_a_day": float((daily["traded"] / daily["e0"]).mean()),
    }


def main(forms):
    data, orders, times, names = load()
    midnight = np.asarray(times.hour == 0)
    out = {}
    for name in forms:
        book = Book(data, orders, FORMS[name])
        days, hours = book.run(0, midnight)
        day = times[days[:, 0].astype(int)] - pd.Timedelta(days=1)
        daily = pd.DataFrame(
            days[:, 1:], index=day, columns=["e0", "e1", "cost", "funding", "traded"]
        )
        daily["ret"] = daily["e1"] / daily["e0"] - 1
        h = pd.DataFrame(hours, columns=["row", "equity", "stake", "free"])
        stamp = times[h["row"].astype(int)]
        h.index = stamp
        h["day"] = (stamp - pd.Timedelta(hours=1)).normalize()
        stake_day = h.groupby("day")["stake"].mean()
        daily["stake"] = stake_day.reindex(daily.index)
        j = daily.loc[FIRST:LAST]
        inh = h[(h["day"] >= FIRST) & (h["day"] <= LAST)]
        f = figures(j)
        f["by_year"] = {
            int(y): {k: figures(g)[k] for k in ("return", "sharpe", "largest_loss", "days")}
            for y, g in j.groupby(j.index.year)
        }
        f["stakes_over_equity"] = {
            "mean": float((inh["stake"] / inh["equity"]).mean()),
            "largest": float((inh["stake"] / inh["equity"]).max()),
        }
        f["return_at_stake"] = float(365 * (j["e1"] - j["e0"]).mean() / j["stake"].mean())
        f["return_over_mean_stake_share"] = float(
            365 * j["ret"].mean() / (inh["stake"] / inh["equity"]).mean()
        )
        lost = pd.DataFrame(
            book.lost,
            columns=["coin_no", "row", "side", "money", "money_at_open", "stake", "where"],
        )
        lost.insert(0, "coin", [names[c] for c in lost["coin_no"]])
        lost.insert(1, "bar_end", times[lost["row"].astype(int)])
        lost["equity"] = h["equity"].to_numpy()[np.maximum(lost["row"].to_numpy(int) - 1, 0)]
        lost["day"] = (lost["bar_end"] - pd.Timedelta(hours=1)).dt.normalize()
        judged = lost[(lost["day"] >= FIRST) & (lost["day"] <= LAST)]
        f["lost"] = {
            "all": len(lost),
            "judged": len(judged),
            "short": int((lost["side"] == "short").sum()),
            "long": int((lost["side"] == "long").sum()),
            "at_open": int((lost["where"] == "open").sum()),
            "opened": int(book.opened),
            "share": len(lost) / book.opened,
            "money_of_start_equity": float(lost["money"].sum()),
            "money_over_equity_sum": float((lost["money"] / lost["equity"]).sum()),
            "money_over_equity_a_year_judged": float(
                (judged["money"] / judged["equity"]).sum() / (len(j) / 365)
            ),
            "stake_of_start_equity": float(lost["stake"].sum()),
        }
        sc = pd.DataFrame(book.scaled, columns=["row", "share"])
        intended = dict(book.intended)
        all_money = sum(intended.values())
        left = sum((1 - s) * intended[t] for t, s in book.scaled)
        f["scaled"] = {
            "days": int(
                (times[sc["row"].to_numpy(int)] - pd.Timedelta(hours=1)).normalize().nunique()
            ),
            "parts": len(sc),
            "mean_share_left_out": float((1 - sc["share"]).mean()) if len(sc) else 0.0,
            "none_at_all": int((sc["share"] == 0).sum()),
            "left_out_of_all_money": left / all_money,
        }
        f["free_below_zero"] = {
            "cases": len(book.below),
            "largest_of_equity": max((x[2] for x in book.below), default=0.0),
            "over_1_percent": sum(x[2] > 0.01 for x in book.below),
            "list": [(str(times[t]), a, b) for t, a, b in book.below[:20]],
        }
        f["funding_capped"] = book.funding_capped
        f["closed_at_open_below_zero"] = book.gap_beyond
        f["ledger_largest_error"] = book.largest_error
        f["smallest_free_over_equity"] = float((h["free"] / h["equity"]).min())
        f["end_equity"] = float(j["e1"].iloc[-1])
        out[name] = f
        daily.to_parquet(SCRATCH / f"daily_{name}.parquet")
        lost.to_csv(SCRATCH / f"lost_{name}.csv", index=False)
        print(name, json.dumps(f, indent=1, default=float), flush=True)
    (SCRATCH / "figures.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1:] or list(FORMS))
