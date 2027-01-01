# ruff: noqa: E501
"""events_flow-r12: which coins share a theme, by a list written down by somebody else.

Source: CoinPaprika's public tags (`ext/ef_coin_themes/`, read on 1 January 2027, free plan, private use, never
committed). The choice of tags below and the weighting were written before any return was read. The list is of today:
a coin may have got a tag after 2024, so the map holds some hindsight about what a coin BECAME, none about a price.

Likeness of two coins = cosine of their tags, a rare tag counting more (log of coins over coins with the tag). Tags
that say nothing about the business (chain, mining, where it trades, who owns it, "community") are left out."""
import json
import os
import re
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
WHERE = Path(os.environ.get("QUANTDESK_STORE", "")) / "ext/ef_coin_themes"
# several tags of one thing are one theme
THEMES = {
    "lending and yield": ["defi", "lending", "loans", "yield-farming", "insurance"],
    "exchange on chain": ["decentralized-exchange-dex", "automated-market-makers-amm", "derivative", "perpetuals"],
    "staked ether": ["liquid-staking-tokens-lst", "liquid-staking-derivatives-lsd", "restaking", "liquid-restaking-tokens", "staking"],
    "games": ["gaming", "play-to-earn-p2e", "mmorpg", "rpg", "move-to-earn", "casino-gambling"],
    "virtual worlds": ["metaverse", "virtual-reality", "vr"],
    "pictures": ["nft-tokens", "collectibles", "art-music", "marketplace"],
    "machines": ["artificial-intelligence", "ai-agents", "machine-learning"],
    "computing": ["computing-cloud-infrastructure", "distributed-computing", "depin", "internet-of-things", "iot"],
    "storage and data": ["big-data-data-storage", "filesharing", "oracles"],
    "jokes": ["meme-coin", "dog-meme-coin", "cat-meme-coin", "frog-meme-coin", "president-meme-coin"],
    "base chain": ["layer-1-l1", "layer-0-l0", "platform", "smart-contracts"],
    "second layer": ["layer-2-l2", "layer-3-l3", "zero-knowledge-zk", "sidechains"],
    "bridges": ["cross-chain", "bridge", "interoperability"],
    "privacy": ["privacy", "privacy-security", "cybersecurity", "identity-verification"],
    "payments": ["payments", "finance-banking", "e-commerce", "card"],
    "exchange house": ["centralized-exchange-cex", "exchange", "launchpad"],
    "people and media": ["social-network", "media-publishing", "events-entertainment", "communication", "commerce-advertising", "marketing"],
    "sports": ["sports"],
    "real goods": ["real-world-assets-rwa", "real-estate", "supply-logistics", "energy-utilities", "gold-backed"],
    "old coins": ["proof-of-work", "scrypt", "sha256", "cryptocurrency"],
}
# where the ticker alone leads to a wrong or dead entry
BY_HAND = {
    "1000BTTCUSDT": "bttc-bittorrent-chain", "BTTUSDT": "btt-bittorrent", "BEAMXUSDT": "beam-beam-eth", "DODOXUSDT": "dodo-dodo", "LUNA2USDT": "luna-terra-v2", "LUNAUSDT": "luna-terra",
    "RNDRUSDT": "rndr-render-token", "RAYSOLUSDT": "ray-raydium", "NEIROETHUSDT": "neiro-neiro", "TOMOUSDT": "tomo-tomochain", "VELODROMEUSDT": "velo-velodrome-finance", "TONUSDT": "toncoin-the-open-network",
    "COCOSUSDT": "cocos-cocos-bcx", "FXSUSDT": "fxs-frax-share", "1000LUNCUSDT": "luna-terra", "COMBOUSDT": "cocos-cocos-bcx",
}


# The open list names no theme for these. The source's page for a single coin asked for payment (402) on 1 January
# 2027, so nothing more was asked there. Written by hand from what the projects do, before any return was read.
MINE = {
    "lending and yield": "ANCUSDT BZRXUSDT TRUUSDT KMNOUSDT HIFIUSDT FXSUSDT OMUSDT",
    "exchange on chain": "JOEUSDT HFTUSDT SYNUSDT",
    "staked ether": "LDOUSDT RPLUSDT SSVUSDT JTOUSDT",
    "games": "GMTUSDT BEAMXUSDT RONINUSDT COCOSUSDT COMBOUSDT SUPERUSDT",
    "pictures": "DEGOUSDT SUPERUSDT",
    "machines": "FETUSDT AGIXUSDT PHBUSDT RNDRUSDT RENDERUSDT CGPTUSDT",
    "computing": "RNDRUSDT RENDERUSDT FLUXUSDT ARPAUSDT",
    "jokes": "PEOPLEUSDT WIFUSDT ACTUSDT BANUSDT 1000LUNCUSDT",
    "base chain": "LUNAUSDT LUNA2USDT EGLDUSDT ICXUSDT ONEUSDT NULSUSDT SYSUSDT KSMUSDT IOTAUSDT BNBUSDT AMBUSDT DYMUSDT VANRYUSDT TOMOUSDT NTRNUSDT",
    "bridges": "STGUSDT AXLUSDT SYNUSDT",
    "privacy": "KEEPUSDT NUUSDT TUSDT IDUSDT",
    "second layer": "ORBSUSDT RIFUSDT",
    "storage and data": "VIDTUSDT",
    "payments": "SXPUSDT",
    "exchange house": "BNBUSDT SFPUSDT TWTUSDT",
    "people and media": "RADUSDT GTCUSDT STMXUSDT 1000BTTCUSDT 1000XUSDT BANUSDT",
}


def bare(symbol: str) -> str:
    return re.sub(r"^(1000000|1000|1M)(?=[A-Z])", "", symbol.replace("SETTLED", "").removesuffix("USDT"))


@cache
def ids() -> dict[str, str]:
    """Ticker -> id of the best placed coin of that ticker."""
    c = pd.DataFrame(json.loads((WHERE / "coins.json").read_text()))
    c["big"] = c.symbol.str.upper()
    c["place"] = c["rank"].where(c["rank"] > 0, 99_999)
    c = c.sort_values("place", kind="stable").drop_duplicates("big")
    return dict(zip(c.big, c.id, strict=True))


def entry(symbol: str) -> str:
    return BY_HAND.get(symbol) or ids().get(bare(symbol), "")


@cache
def tags() -> dict[str, set]:
    out: dict[str, set] = {}
    for t in json.loads((WHERE / "tags.json").read_text()):
        for x in t.get("coins") or []:
            out.setdefault(x, set()).add(t["id"])
    return out


def themes(symbols: list[str]) -> pd.DataFrame:
    """Coin x theme, 1 where the coin carries one of the theme's tags."""
    out = pd.DataFrame(0.0, symbols, list(THEMES))
    for s in symbols:
        have = tags().get(entry(s), set())
        for name, which in THEMES.items():
            out.at[s, name] = float(bool(have & set(which)))
    empty = set(out.index[out.sum(axis=1) == 0])
    for name, which in MINE.items():
        out.loc[sorted(empty & set(which.split())), name] = 1.0
    return out


def likeness(symbols: list[str]) -> pd.DataFrame:
    x = themes(symbols)
    n = x.sum()
    w = np.log(len(x) / n.where(n > 0))
    v = (x * w.fillna(0)).to_numpy()
    length = np.linalg.norm(v, axis=1, keepdims=True)
    v = np.divide(v, length, out=np.zeros_like(v), where=length > 0)
    s = v @ v.T
    np.fill_diagonal(s, 0)
    return pd.DataFrame(s, symbols, symbols)


if __name__ == "__main__":
    c = pd.read_csv(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev/coins.csv").query("market == 'um'")
    names = sorted(c.symbol.unique())
    t = themes(names)
    print("perpetuals", len(t), "| with at least one theme", int((t.sum(axis=1) > 0).sum()), "| themes a coin, mean", round(float(t.sum(axis=1).mean()), 1))
    print(t.sum().astype(int).to_string())
    print("without a theme:", " ".join(t.index[t.sum(axis=1) == 0]))
