# ruff: noqa: E501
"""events_flow-r08: paths and the closing date shared by the scripts of the round."""

import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ef_r08"
LIM = pd.Timestamp("2022-01-01")  # no price of a later day is read
