"""European fund prices from the repository's Yahoo provider: fetch, repair, daily returns in euro.
Raw prices stay in ``$QUANTDESK_STORE/ext/eu_funds``
(sheet: docs/research/next-level/data/eu_funds.md).

``fetch_development`` ends at 2021-12-31 in the call. ``fetch_judged`` is the only path to later
days; only ``run.py --stage run`` calls it, inside the guard, after the read is logged."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CFG = yaml.safe_load((ROOT / "config/research/europe_smallcap_filter.yaml").read_text())
CORE = (CFG["signal"], CFG["fund"], CFG["cash"])
DEV_END = pd.Timestamp("2021-12-31")
START = "2000-01-01"


def store() -> Path:
    where = os.environ.get("QUANTDESK_STORE")
    if not where:
        raise SystemExit("set QUANTDESK_STORE")
    return Path(where) / "ext"


def _download(end: str, folder: Path) -> None:
    from quantdesk.providers.yahoo import YahooProvider

    folder.mkdir(parents=True, exist_ok=True)
    provider = YahooProvider(max_retries=3)
    for ticker, frame in provider.daily(list(CFG["funds"]), START, end):
        if frame.index.max() >= pd.Timestamp(end):  # the provider's end is exclusive
            raise RuntimeError(f"{ticker}: a day on or after {end} was served")
        frame.to_parquet(folder / f"{ticker}.parquet")
    if set(provider.errors) & set(CORE):
        raise RuntimeError(f"not served: {provider.errors}")


def fetch_development(folder: Path | None = None) -> None:
    _download("2021-12-31", folder or store() / "eu_funds" / "dev")


def fetch_judged(end) -> Path:
    """History and the judged years to ``end`` included. Run stage only."""
    folder = store() / "eu_funds" / "judged"
    _download(str((pd.Timestamp(end) + pd.Timedelta(1, "D")).date()), folder)
    return folder


def raw(folder: Path, end) -> dict[str, pd.Series]:
    """Closes with distributions, as served. A file that reaches past ``end`` is refused."""
    out = {}
    for ticker in CFG["funds"]:
        path = folder / f"{ticker}.parquet"
        if not path.exists() and ticker not in CORE:
            continue  # a secondary line that is not served
        x = pd.read_parquet(path, columns=["close"])["close"].dropna().astype(float)
        if x.index.max() > pd.Timestamp(end):
            raise RuntimeError(f"{path.name} reaches past {pd.Timestamp(end).date()}")
        out[ticker] = x
    return out


def check_files() -> None:
    """The development files are the pinned ones (hashes of bytes, no value shown)."""
    for ticker, one in CFG["funds"].items():
        path = store() / "eu_funds" / "dev" / f"{ticker}.parquet"
        if hashlib.sha256(path.read_bytes()).hexdigest() != one["sha256"]:
            raise SystemExit(f"{path.name} is not the version of the pre-registration")


def dollars(end) -> pd.Series:
    """US dollars per euro, ECB."""
    x = pd.read_parquet(store() / "fx_rates/clean/ecb_eur.parquet", columns=["USD"])["USD"]
    x.index = pd.to_datetime(x.index)
    return x[x.index <= pd.Timestamp(end)].dropna().astype(float)


def bad_prints(price: pd.Series, check: pd.Series, limit: float, days: int) -> pd.Series:
    """True where the ratio to the check fund is far off its trailing median (day itself left out),
    so nothing later than the day decides. A shift that lasts is accepted after about ten days."""
    both = pd.concat([price, check], axis=1, keys=["p", "c"], sort=True).ffill()
    ratio = np.log(both["p"] / both["c"]).reindex(price.index)
    usual = ratio.rolling(days, min_periods=5).median().shift(1)
    return (ratio - usual).abs() > limit


def repaired(prices: dict, usd: pd.Series) -> tuple[pd.DataFrame, dict]:
    """Euro prices on the signal fund's days (the last one stands where a line has none), and the
    dropped prints by fund. The check fund is itself in euro but not cleaned first."""
    euro = {}
    for ticker, x in prices.items():
        until = CFG["funds"][ticker].get("dollars_until")
        if until:  # served in dollars up to that day
            rate = usd.reindex(usd.index.union(x.index)).ffill().reindex(x.index)
            x = x / rate.where(x.index <= pd.Timestamp(until), 1.0)
        euro[ticker] = x
    dropped, clean = {}, {}
    for ticker, x in euro.items():
        other = euro.get(CFG["funds"][ticker].get("check"))
        bad = (
            pd.Series(False, x.index) if other is None else bad_prints(x, other, **CFG["bad_print"])
        )
        dropped[ticker] = list(x.index[bad])
        clean[ticker] = x[~bad]
    days = clean[CFG["signal"]].index
    table = pd.concat(clean, axis=1, sort=True).ffill().reindex(days)
    return table, dropped


def published(end) -> pd.DataFrame:
    """The reconstructed series of areas/europe_momentum.md in euro: second size fifth, market,
    cash, daily from February 1999 (before the funds' charges). Never after 2021."""
    if pd.Timestamp(end) > DEV_END:
        raise ValueError("the published portfolios are read to 2021 only")

    def table(name):
        x = pd.read_parquet(
            store() / f"french/clean/{name}.parquet", filters=[("date", "<=", pd.Timestamp(end))]
        )
        return x.set_index("series", append=True)["value"].unstack().astype(float)

    cells = [f"ME2 PRIOR{j}" for j in range(1, 6)]
    x = table("europe_25_portfolios_me_prior_250_20_daily__vw_returns_daily")[cells]
    monthly = "europe_25_portfolios_me_prior_12_2__"
    w = table(monthly + "n_firms_monthly")[cells] * table(monthly + "avg_firm_size_monthly")[cells]
    w.index = w.index.to_period("M")
    w = w.reindex(x.index.to_period("M")).set_axis(x.index).where(x.notna())
    f = table("europe_3_factors_daily__factors_daily")
    d = pd.DataFrame(
        {"small": (x * w).sum(axis=1) / w.sum(axis=1), "market": f["Mkt-RF"] + f["RF"]}
    )
    usd = dollars(end)
    d = d.dropna()
    usd = usd.reindex(usd.index.union(d.index)).ffill().reindex(d.index)
    d = ((1 + d).div(1 + usd.pct_change(fill_method=None), axis=0) - 1).loc["1999-02-01":]
    r = pd.read_parquet(store() / "fx_rates/clean/fred.parquet")
    r = r[(r["series"] == "IRSTCI01EZM156N") & (r.index <= pd.Timestamp(end))]["value"]
    r = r.dropna().sort_index()
    d["cash"] = r.reindex(r.index.union(d.index)).ffill().bfill().reindex(d.index) / 25200
    return d


def signal(r: pd.DataFrame, sister: str | None = None) -> pd.DataFrame:
    """What the filters read: the European market fund and the money fund, with the published market
    and the overnight rate in front of their first day (from February 1999: the counting forms start
    there). ``r``: daily returns of the fund table; ``sister``: another fund on the same index, from
    its first day on."""
    market = r[CFG["signal"]] if sister is None else r[sister].fillna(r[CFG["signal"]])
    now = pd.concat([market, r[CFG["cash"]]], axis=1, keys=["market", "cash"]).dropna()
    before = published(DEV_END)[["market", "cash"]]
    return pd.concat([before[before.index < now.index[0]], now])


def development() -> tuple[pd.DataFrame, dict]:
    return repaired(raw(store() / "eu_funds" / "dev", DEV_END), dollars(DEV_END))
