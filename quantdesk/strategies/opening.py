"""Opening strategies: read the first minutes of the US or European session, trade the bias.

Two variants, both evaluated on 5-minute bars in the exchange's local time:

``intraday_momentum`` (Gao, Han, Li & Zhou 2018; Li, Sakkas & Urquhart 2022)
    The return from the previous close to the end of the first ``first_minutes`` predicts the
    direction of the last half hour. Trade that direction from ``last_minutes`` before the close
    to the close. Optional ``min_move``: skip days with a tiny opening move.

``orb`` - opening range breakout (Zarattini, Barbon & Aziz 2024)
    The first ``or_minutes`` define the range and the bias (range candle up = long only, down =
    short only). Enter on a break of the range high/low in the bias direction, stop at
    ``stop_atr`` x the 14-day ATR, optional profit target at ``target_r`` x the risk, otherwise
    exit at the close.

Every decision uses only bars that are complete at that moment. One unlevered position per day,
``cost_bps`` charged on entry and exit. Daily P&L is returned directly (no overnight risk).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .base import StrategyOutput

INTRADAY = True

SESSIONS = {  # local exchange time
    "US": {"tz": "America/New_York", "open": "09:30", "close": "16:00", "label": "US cash open"},
    "EU": {"tz": "Europe/Berlin", "open": "09:00", "close": "17:30", "label": "Xetra open"},
}

SUMMARY = {
    "intraday_momentum": ("Measures the move from yesterday's close to the end of the first "
                          "30 minutes. "
                          "The last 30 minutes of the day are traded in that direction, because "
                          "late traders tend to follow the opening information."),
    "orb": ("The first minutes set an opening range and a bias. A break of the range in the bias "
            "direction is traded with a tight ATR stop and closed by the end of the day."),
}

REFERENCES = [
    {"authors": "Gao, Han, Li & Zhou", "year": 2018, "venue": "Journal of Financial Economics",
     "title": "Market Intraday Momentum", "url": "https://doi.org/10.1016/j.jfineco.2018.05.009",
     "takeaway": "On SPY the first half-hour return (from the prior close) predicts the last "
                 "half-hour return; stronger on volatile and news days."},
    {"authors": "Li, Sakkas & Urquhart", "year": 2022, "venue": "Journal of Financial Markets",
     "title": "Intraday Time Series Momentum: Global Evidence and Links to Market Characteristics",
     "url": "https://doi.org/10.1016/j.finmar.2021.100619",
     "takeaway": "Holds in 12 of 16 developed markets; Germany, France and the UK show Sharpe "
                 "ratios of about 0.9-1.2, larger in crises and on illiquid days."},
    {"authors": "Zarattini, Barbon & Aziz", "year": 2024, "venue": "SSRN 4729284",
     "title": "A Profitable Day Trading Strategy for the U.S. Equity Market",
     "url": "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4729284",
     "takeaway": "5-minute ORB on the 20 'stocks in play' (highest opening relative volume) "
                 "with a 10% ATR stop: Sharpe 2.8 (2016-23). Without the relative-volume filter "
                 "it falls to 0.5, and 30-minute ranges were weak."},
    {"authors": "Zarattini, Aziz & Barbon", "year": 2024, "venue": "SSRN",
     "title": "Beat the Market: An Effective Intraday Momentum Strategy for S&P500 ETF (SPY)",
     "url": "https://www.researchgate.net/publication/380582442",
     "takeaway": "Trading SPY breakouts beyond volatility-scaled 'noise' bands around the open."},
    {"authors": "Crabel", "year": 1990, "venue": "Traders Press (book)",
     "title": "Day Trading with Short Term Price Patterns and Opening Range Breakout",
     "url": "https://openlibrary.org/search?q=crabel+opening+range+breakout",
     "takeaway": "Practitioner origin of the opening range breakout."},
]


def tickers(params: dict) -> list[str]:
    return []          # intraday strategies use bars, not daily closes


def intraday_tickers(params: dict) -> list[str]:
    return [params["ticker"]]


def rules(params: dict) -> list[dict]:
    p = params
    sess = SESSIONS[p["market"]]
    if p["mode"] == "intraday_momentum":
        return [
            {"step": "Market", "label": f"{p.get('label', p['ticker'])} · {sess['label']}",
             "value": f"{sess['open']}-{sess['close']} local"},
            {"step": "Bias", "label": f"Prior close → first {p['first_minutes']} min",
             "value": "sign = direction"},
            {"step": "Filter", "label": "Minimum opening move",
             "value": f"|move| ≥ {p.get('min_move', 0):.2%}"},
            {"step": "Entry", "label": f"{p['last_minutes']} min before the close",
             "value": "in bias direction"},
            {"step": "Exit", "label": "At the close", "value": "no overnight"},
            {"step": "Costs", "label": "Per side", "value": f"{p.get('cost_bps', 1)} bps"},
        ]
    return [
        {"step": "Market", "label": f"{p.get('label', p['ticker'])} · {sess['label']}",
         "value": f"{sess['open']}-{sess['close']} local"},
        {"step": "Range", "label": f"First {p['or_minutes']} minutes",
         "value": "candle up = long · down = short"},
        {"step": "Entry", "label": "Break of range high / low", "value": "bias direction only"},
        {"step": "Stop", "label": "Distance from entry",
         "value": f"{p['stop_atr']:.0%} of 14-day ATR"},
        {"step": "Exit", "label": "Target or close",
         "value": f"{p['target_r']}R target" if p.get("target_r") else "at the close"},
        {"step": "Costs", "label": "Per side", "value": f"{p.get('cost_bps', 1)} bps"},
    ]


def _sessions(bars: pd.DataFrame, market: str) -> list[tuple[pd.Timestamp, pd.DataFrame]]:
    s = SESSIONS[market]
    b = bars.between_time(s["open"], s["close"], inclusive="left").dropna(subset=["close"])
    return [(pd.Timestamp(d), g) for d, g in b.groupby(b.index.normalize()) if len(g) >= 12]


def _daily_atr(days: list[tuple[pd.Timestamp, pd.DataFrame]], n: int = 14) -> dict:
    rows = [{"d": d, "h": g["high"].max(), "l": g["low"].min(), "c": g["close"].iloc[-1]}
            for d, g in days]
    df = pd.DataFrame(rows).set_index("d")
    pc = df["c"].shift(1)
    tr = pd.concat(
        [df["h"] - df["l"], (df["h"] - pc).abs(), (df["l"] - pc).abs()], axis=1
    ).max(axis=1)
    return tr.rolling(n).mean().shift(1).to_dict()   # ATR known before the session starts


def _bar_minutes(g: pd.DataFrame) -> int:
    d = g.index.to_series().diff().dropna()
    return int(d.mode().iloc[0].total_seconds() // 60) if len(d) else 5


def run_intraday(bars: pd.DataFrame, params: dict) -> StrategyOutput:
    p = params
    days = _sessions(bars, p["market"])
    cost = p.get("cost_bps", 1) / 1e4
    rows = []
    prev_close = None
    atr = _daily_atr(days) if p["mode"] == "orb" else {}
    for d, g in days:
        step = _bar_minutes(g)
        o = g["open"].iloc[0]
        rec = {"date": d.strftime("%Y-%m-%d"), "ret": 0.0, "side": 0}
        if p["mode"] == "intraday_momentum":
            k = p["first_minutes"] // step
            j = p["last_minutes"] // step
            if prev_close is not None and len(g) > k + j:
                first_px = g["close"].iloc[k - 1]
                r1 = first_px / prev_close - 1
                rest = g["close"].iloc[-1] / first_px - 1
                entry = g["close"].iloc[-j - 1]
                last = g["close"].iloc[-1] / entry - 1
                side = int(np.sign(r1)) if abs(r1) >= p.get("min_move", 0.0) else 0
                rec.update(first=r1, rest=rest, side=side,
                           ret=side * last - (2 * cost if side else 0.0))
        else:
            k = max(1, p["or_minutes"] // step)
            rng = g.iloc[:k]
            hi, lo, c_or = rng["high"].max(), rng["low"].min(), rng["close"].iloc[-1]
            bias = int(np.sign(c_or - o))
            a = atr.get(d)
            rec.update(first=c_or / o - 1, rest=g["close"].iloc[-1] / c_or - 1, bias=bias)
            if bias and a and np.isfinite(a):
                after = g.iloc[k:]
                lvl = hi if bias > 0 else lo
                hit = after["high"] >= lvl if bias > 0 else after["low"] <= lvl
                if hit.any():
                    i0 = int(np.argmax(hit.values))
                    bar = after.iloc[i0]
                    entry = max(bar["open"], lvl) if bias > 0 else min(bar["open"], lvl)
                    risk = p["stop_atr"] * a
                    stop = entry - bias * risk
                    tgt = entry + bias * p["target_r"] * risk if p.get("target_r") else None
                    exit_px = after["close"].iloc[-1]
                    for _, b in after.iloc[i0:].iterrows():
                        if (bias > 0 and b["low"] <= stop) or (bias < 0 and b["high"] >= stop):
                            exit_px = stop
                            break
                        if tgt is not None and ((bias > 0 and b["high"] >= tgt)
                                                or (bias < 0 and b["low"] <= tgt)):
                            exit_px = tgt
                            break
                    rec.update(side=bias, entry=float(entry), exit=float(exit_px),
                               ret=bias * (exit_px / entry - 1) - 2 * cost)
        rows.append(rec)
        prev_close = g["close"].iloc[-1]

    df = pd.DataFrame(rows)
    if df.empty:
        return StrategyOutput(weights=pd.DataFrame(), returns=pd.Series(dtype=float),
                              extras={"kind": "opening", "sessions": [], "stats": {}})
    rets = pd.Series(df["ret"].values, index=pd.to_datetime(df["date"]))
    traded = df[df["side"] != 0]
    wins, losses = traded[traded["ret"] > 0]["ret"], traded[traded["ret"] <= 0]["ret"]
    have = df.dropna(subset=["first", "rest"]) if "first" in df else df.iloc[0:0]
    holds = have[np.sign(have["first"]) != 0]
    t_stat = (traded["ret"].mean() / traded["ret"].std() * np.sqrt(len(traded))
              if len(traded) > 2 and traded["ret"].std() > 0 else None)
    stats = {
        "sessions": int(len(df)), "trades": int(len(traded)),
        "hit_rate": float((traded["ret"] > 0).mean()) if len(traded) else None,
        "avg_win": float(wins.mean()) if len(wins) else None,
        "avg_loss": float(losses.mean()) if len(losses) else None,
        "profit_factor": (float(wins.sum() / -losses.sum())
                          if len(losses) and losses.sum() < 0 else None),
        "t_stat": float(t_stat) if t_stat is not None else None,
        # how often the opening direction also wins the rest of the day
        "bias_holds": float((np.sign(holds["first"]) == np.sign(holds["rest"])).mean())
        if len(holds) else None,
        "first_date": df["date"].iloc[0], "last_date": df["date"].iloc[-1],
    }
    keep = ["date", "side", "first", "rest", "ret"]
    recent = df[[c for c in keep if c in df]].tail(20).iloc[::-1]
    return StrategyOutput(
        weights=pd.DataFrame(), returns=rets,
        extras={"kind": "opening", "mode": p["mode"], "market": p["market"],
                "sessions": recent.replace({np.nan: None}).to_dict("records"), "stats": stats},
    )
