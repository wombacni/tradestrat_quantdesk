"""models-r12: which coins pay whoever locks them, written down before any funding was looked at.

``pays``: the network pays lockers; takes part only where the rates table has a rate. ``chain``: a
coin with a chain of its own that pays nobody for locking, the fair comparison. ``joke`` and
``app``: coins that pay nobody but have other buyers; for the placebo. All else is ``unclear``
(fees, farming, programmes of a shop, doubtful) and takes no part.
By the lead's knowledge, ``notes/models-r12_rates.md`` and the skeptic's corrections (note
``models-r12_skeptic_plan1.md``), 1 January 2027, before the lot was opened.
"""

from __future__ import annotations

PAYS = set(
    "ADA ALGO APT ARK ASTR ATOM AUDIO AVAX AXL BAND CELO CFX CKB CTK CTSI DOT DYM EGLD ETH FET "
    "FIO FLOW GLMR GRT HBAR ICP ICX INJ IOST IOTX KAVA KSM LPT LSK LUNA2 LUNA_CLASSIC LUNC MINA "
    "MOVR NEAR NULS ONE POL POLYX REEF REI RONIN ROSE S SAGA SEI SKL SOL STRAX STRK SUI SXP "
    "TAO TIA TOMO TON TRX WAXP XTZ ZETA ZIL".split()
)
CHAIN = set("BTC BCH BSV LTC DOGE ETC ETHW ZEC XMR XRP XLM KAS KDA RVN SC DGB XVG AR".split())
JOKE = set(
    "PEPE WIF BOME MEW MYRO POPCAT TURBO BRETT RATS SATS ORDI NEIRO NEIROETH NOT DOGS PEOPLE "
    "HMSTR".split()
)
APP = set(
    "UNI LDO OP ARB ENS MANA OMG MTL SNT BAT COMP DENT HOT STORJ WLD W ZK ZRO ARKM AGLD TNSR GTC "
    "JASMY BICO RLC TWT ONDO".split()
)
NO_LOCK_UNTIL = {"LINK": "2022Q3"}  # an application until its own lock opened in December 2022
PAYS_FROM = {"STRK": "2025Q1", "HBAR": "2022Q3"}

assert not (PAYS & CHAIN or PAYS & JOKE or PAYS & APP or CHAIN & JOKE or CHAIN & APP or JOKE & APP)


def kind(asset: str, quarter: str) -> str:
    """``quarter`` like 2022Q3."""
    if asset in PAYS:
        return "pays" if quarter >= PAYS_FROM.get(asset, "") else "unclear"
    if quarter <= NO_LOCK_UNTIL.get(asset, ""):
        return "app"
    for name, group in (("chain", CHAIN), ("joke", JOKE), ("app", APP)):
        if asset in group:
            return name
    return "unclear"
