"""Build ``rates.parquet``: the reward rate of a locker by asset and month, 2021 to 2024.

From the raw answers of `r12_rates_load.py`, from ``cr_coinmetrics`` (ETH, AVAX) and from the hand
table ``models-r12_rates_hand.csv`` (rough, one value a quarter, in the quarter's middle month).
Rates are gross: before validator commission, fees to users and slashing.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data" / "store"))
OUT = STORE / "ext" / "ml_staking_rates"
RAW = OUT / "raw"
HAND = ROOT / "docs/research/center/departments/models/notes/models-r12_rates_hand.csv"
UTC = dt.UTC
MONTHS = [dt.datetime(y, m, 15, 12, tzinfo=UTC) for y in range(2021, 2025) for m in range(1, 13)]
COLUMNS = ["asset", "month", "supply", "locked", "issued_per_year_to_lockers", "reward_pct_gross",
           "locked_share_pct", "lock_days", "exactness", "source", "basis"]
# Days until a locker can sell again (network pages, see the data sheet). ETH had no exit before
# 12 April 2023 and a queue after it.
LOCK = {"ADA": 0, "XTZ": 0, "KAVA": 21, "DOT": 28, "KSM": 7, "AVAX": 14, "SOL": 2.5, "POL": 2,
        "TIA": 21, "INJ": 21, "APT": 14, "SUI": 1, "FTM": 7, "ALGO": 0, "ATOM": 21, "NEAR": 2,
        "TRX": np.nan, "ICP": 180, "MINA": 0}


def row(asset, when, supply, locked, issued, reward, exactness, source, share=None,
        basis="chain"):
    if share is None and supply and locked is not None:
        share = locked / supply * 100
    return [asset, f"{when:%Y-%m}", supply, locked, issued, reward, share,
            LOCK.get(asset, np.nan), exactness, source, basis]


def load(source: str, name: str):
    return json.loads((RAW / source / f"{name}.json").read_text())


def ada() -> list:
    epochs = load("koios", "epoch_info")
    totals = {t["epoch_no"]: t for t in load("koios", "totals")}
    rows = []
    for when in MONTHS:
        ts = when.timestamp()
        e = next(e for e in epochs if e["start_time"] <= ts < e["end_time"])
        locked = int(e["active_stake"]) / 1e6
        issued = int(e["total_rewards"]) / 1e6 * 365.25 / 5
        supply = int(totals[e["epoch_no"]]["supply"]) / 1e6
        rows.append(row("ADA", when, supply, locked, issued, issued / locked * 100, "good",
                        "koios"))
    return rows


def xtz() -> list:
    days = {d["date"][:10]: d for d in load("tzkt", "daily")}
    stake = ["totalOwnStaked", "totalExternalStaked", "totalOwnDelegated",
             "totalExternalDelegated"]
    rows = []
    for when in MONTHS:
        before = (when.replace(day=1) - dt.timedelta(days=1)).replace(day=15)
        now, old = days[f"{when:%Y-%m-%d}"], days[f"{before:%Y-%m-%d}"]
        issued = ((now["totalCreated"] - old["totalCreated"]) / 1e6
                  * 365.25 / (when - before).days)
        locked = sum(now[k] for k in stake) / 1e6
        # From the Paris upgrade (June 2024) stakers earn more than delegators: an average then.
        exact = "good" if when < dt.datetime(2024, 6, 1, tzinfo=UTC) else "rough"
        rows.append(row("XTZ", when, now["totalSupply"] / 1e6, locked, issued,
                        issued / locked * 100, exact, "tzkt"))
    return rows


def substrate(asset: str, source: str, unit: float, eras_a_year: float) -> list:
    rows = []
    for when in MONTHS:
        month = f"{when:%Y-%m}"
        turns = [t for t in range(3) if (RAW / source / f"{month}_{t}_state.json").exists()]
        if not turns or not (RAW / source / f"{month}_era.json").exists():
            continue
        state = load(source, f"{month}_{turns[-1]}_state")["result"][0]["changes"]
        era = load(source, f"{month}_era")["result"][0]["changes"]

        def value(changes, prefix):
            hit = next(v for k, v in changes if k.startswith(prefix))
            return int.from_bytes(bytes.fromhex(hit[2:]), "little")

        # twox128("Balances"), twox128("Staking") + twox128(item)
        supply = value(state, "0xc2261276cc9d1f8598ea4b6a74b15c2f") / unit
        keys = {k[:66]: int.from_bytes(bytes.fromhex(v[2:]), "little") / unit for k, v in era}
        assert len(keys) == 2, keys
        import r12_rates_load as loader

        reward = keys[loader.storage_key("Staking", "ErasValidatorReward", 0)[:66]]
        locked = keys[loader.storage_key("Staking", "ErasTotalStake", 0)[:66]]
        issued = reward * eras_a_year
        rows.append(row(asset, when, supply, locked, issued, issued / locked * 100, "good",
                        source))
    return rows


def kava() -> list:
    rows = []
    for when in MONTHS:
        month = f"{when:%Y-%m}"
        folder = RAW / "kava"
        if not (folder / f"{month}_validators.json").exists():
            continue
        vals = sorted(load("kava", f"{month}_validators")["validators"],
                      key=lambda v: -int(v["tokens"]))
        locked = sum(int(v["tokens"]) for v in vals) / 1e6
        supply = int(load("kava", f"{month}_supply")["amount"]["amount"]) / 1e6

        def stamp(name):
            text = load("kava", name)["block"]["header"]["time"][:19]
            return dt.datetime.fromisoformat(text)

        turns = [t for t in range(3) if (folder / f"{month}_{t}_block.json").exists()]
        seconds = (stamp(f"{month}_end") - stamp(f"{month}_{turns[-1]}_block")).total_seconds()
        rates = []
        for rank in range(3):
            if not (folder / f"{month}_pot{rank}_1.json").exists():
                continue
            pots = [sum(float(c["amount"]) for c in
                        load("kava", f"{month}_pot{rank}_{s}")["rewards"]["rewards"]
                        if c["denom"] == "ukava") for s in (0, 1)]
            rates.append((pots[1] - pots[0]) / seconds * 31557600 / int(vals[rank]["tokens"]))
        # A withdrawal inside the window shrinks a gain, never raises it: the largest counts.
        rate = max(rates, default=0)
        if rate <= 0:
            continue
        rows.append(row("KAVA", when, supply, locked, rate * locked, rate * 100, "good", "kava"))
    return rows


def coinmetrics() -> list:
    cm = pd.read_parquet(STORE / "ext/cr_coinmetrics/daily.parquet",
                         columns=["asset", "day", "SplyCur", "IssTotNtv"])
    cm["day"] = pd.to_datetime(cm["day"].astype(str).str[:10])
    rows = []
    eth = cm[cm.asset == "eth"].set_index("day").sort_index()
    # consensus issuance a year = 64 * epochs a year * sqrt(staked gwei), in ETH
    factor = 64 * 31556952 / 384 * np.sqrt(1e9) / 1e9
    for when in MONTHS:
        day = pd.Timestamp(when.date())
        if day >= pd.Timestamp("2022-10-01"):
            issued = eth.loc[day - pd.Timedelta(days=29):day, "IssTotNtv"].mean() * 365.25
            locked = (issued / factor) ** 2
            rows.append(row("ETH", when, eth.loc[day, "SplyCur"], locked, issued,
                            issued / locked * 100, "good", "coinmetrics+rule (no tips, no MEV)",
                            basis="rule"))
        parts = cm[(cm.day == day) & cm.asset.isin(["avaxc", "avaxp", "avaxx"])]
        supply = float(parts["SplyCur"].sum())
        # consumption rate 10 to 12% by length of stake; 11% taken
        rows.append(row("AVAX", when, supply, None, None,
                        (720e6 - supply) / supply * 11.0, "rough", "coinmetrics+rule",
                        basis="rule"))
    return rows


def atom() -> list:
    """ATOM without an archive node: growth of the implied supply over 91 days, after community
    tax, over the locked share of three published points (held flat outside them)."""
    cm = pd.read_parquet(STORE / "ext/cr_coinmetrics/daily.parquet",
                         columns=["asset", "day", "CapMrktEstUSD", "PriceUSD"])
    cm = cm[cm.asset == "atom"].copy()
    cm["day"] = pd.to_datetime(cm["day"].astype(str).str[:10])
    cm = cm.set_index("day").sort_index()
    supply = cm.CapMrktEstUSD.where(cm.CapMrktEstUSD > 0) / cm.PriceUSD.where(cm.PriceUSD > 0)
    points = pd.Series({"2022-07-15": 63.58, "2022-09-15": 66.4, "2023-03-31": 66.23})
    points.index = pd.to_datetime(points.index)
    rows = []
    # 2021 is not used: the series stands still and then jumps by 15% in a day.
    for when in [t for t in MONTHS if t.year >= 2022]:
        day = pd.Timestamp(when.date())
        growth = (supply[day] / supply[day - pd.Timedelta(days=91)] - 1) * 365.25 / 91 * 100
        share = float(np.interp(day.value, points.index.as_unit("ns").asi8, points.to_numpy()))
        tax = 0.02 if day < pd.Timestamp("2022-12-01") else 0.10
        reward = growth * (1 - tax) / share * 100
        rows.append(row("ATOM", when, supply[day], supply[day] * share / 100,
                        supply[day] * growth / 100 * (1 - tax), reward, "rough",
                        "coinmetrics supply growth + published share (everstake, pstake summaries)",
                        share=share, basis="rule"))
    return rows


def hand() -> list:
    table = pd.read_csv(HAND)
    rows = []
    for r in table[table.asset != "ATOM"].itertuples():
        year, q = int(r.quarter[:4]), int(r.quarter[-1])
        when = dt.datetime(year, 3 * q - 1, 15, tzinfo=UTC)
        rows.append(row(r.asset, when, None, None, None, r.reward_pct_gross, "rough",
                        f"hand: {r.how} ({r.read})", share=r.locked_share_pct, basis=r.basis))
    return rows


def main() -> None:
    rows = (ada() + xtz() + substrate("DOT", "polkadot", 1e10, 365.25)
            + substrate("KSM", "kusama", 1e12, 1461.0) + kava() + coinmetrics() + atom() + hand())
    out = pd.DataFrame(rows, columns=COLUMNS)
    assert not out.duplicated(["asset", "month"]).any()
    assert out["month"].between("2021-01", "2024-12").all()
    out = out.sort_values(["asset", "month"]).reset_index(drop=True)
    out.to_parquet(OUT / "rates.parquet", index=False)
    print(out.groupby(["asset", "exactness"]).agg(
        months=("month", "size"), with_rate=("reward_pct_gross", "count"),
        first=("month", "min"), last=("month", "max"), low=("reward_pct_gross", "min"),
        high=("reward_pct_gross", "max")).round(2).to_string())


if __name__ == "__main__":
    main()
