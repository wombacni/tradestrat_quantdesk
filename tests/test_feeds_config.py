import yaml

from quantdesk.feeds import config


def test_every_market_id_has_a_source_entry():
    src = config.load()
    mk = yaml.safe_load(open("config/market.yaml"))
    ids = [t for g in mk["groups"].values() for t in g]
    for items in mk["world"].values():
        for k, m in items.items():
            if "yield" in m:
                assert k in src.yields, k
            else:
                ids.append(k)
    missing = sorted(set(ids) - set(src.assets))
    assert not missing, missing


def test_td_symbols_are_basic_whitelisted_or_marked_grow():
    src = config.load()
    white = set(src["basic_symbols"])
    for a in src.assets.values():
        if a.td:
            assert a.td in white or a.plan in ("grow", "pro"), a.id


def test_display_switch_default_on_and_headroom():
    src = config.load()
    td = src.td
    assert td["display"] is True
    assert td["bucket_per_min"] <= td["per_min"] * (1 - td["headroom"]) + 1      # 6 of 8
    assert td["daily_cap"] <= td["per_day"] * (1 - td["headroom"])
    td_assets = src.td_assets()
    assert len([a for a in td_assets if a.cls == "etf"]) == 27
    assert len([a for a in td_assets if a.cls == "fx"]) == 3
    qqq = src.assets["QQQ"].spec("twelvedata")
    assert qqq.mic == "XNMS" and src.assets["SPY"].spec("twelvedata").mic == "ARCX"
    assert src.assets["EURUSD=X"].spec("twelvedata").symbol == "EUR/USD"
