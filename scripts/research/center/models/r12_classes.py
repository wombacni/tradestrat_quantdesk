"""models-r12: which coins pay whoever locks them, written down before any funding was looked at.

``pays``: the network prints coins for lockers; needs a rate from the rates table, else left out.
``zero``: nobody is paid for locking the coin (proof of work, jokes, tokens without a programme).
Everything else is ``unclear`` (fees, farming, programmes of a shop) and takes no part.
By the lead's knowledge and ``notes/models-r12_rates.md``, 1 January 2027; errors are possible in
single small coins and make the two groups look more alike than they are.
"""

from __future__ import annotations

PAYS = set(
    "ADA ALGO ANKR APT ARK ASTR ATOM AUDIO AVAX AXL BAND BNB CELO CFX CKB CTK CTSI DASH DOT DYM "
    "EGLD ETH FET FIO FLOW GLMR GRT HBAR ICP ICX INJ IOST IOTX KAVA KLAY KSM LPT LSK LUNA2 "
    "LUNA_CLASSIC LUNC MINA MOVR NEAR NKN NU NULS OMNI ONE ONT POL POLYX REEF REI RONIN ROSE RUNE "
    "S SAGA SEI SKL SOL STRAX STRK SUI SXP TAO TIA TOMO TON TRX WAVES WAXP XEM XTZ ZETA ZIL".split()
)
ZERO = set(
    "AGLD AR ARB ARKM BABYDOGE BAT BCH BICO BOME BONK BRETT BSV BTC BTTC COMP CYBER DENT DGB DOGE "
    "DOGS ENS ETC ETHW GMT GTC HMSTR HOT JASMY JTO KAS KDA LDO LRC LTC MANA MASK MEME MEW MTL "
    "MYRO NEIRO NEIROETH NOT OMG ONDO OP ORDI PEOPLE PEPE POPCAT RATS RLC RVN SAND SATS SC SHIB "
    "SLP SNT STORJ TNSR TURBO TWT UNI W WIF WLD XLM XMR XRP XVG ZEC ZK ZRO".split()
)
ZERO_UNTIL = {"LINK": "2022Q3"}  # its own staking opened in December 2022

assert not PAYS & ZERO


def kind(asset: str, quarter: str) -> str:
    """``quarter`` like 2022Q3."""
    if asset in PAYS:
        return "pays"
    if asset in ZERO or quarter <= ZERO_UNTIL.get(asset, ""):
        return "zero"
    return "unclear"
