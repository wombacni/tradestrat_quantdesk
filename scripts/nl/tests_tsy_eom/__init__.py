"""Candidate tsy_eom (long Treasury duration over the last sessions of each month), team T1."""

from pathlib import Path

import yaml

CANDIDATE = "tsy_eom"
HYPOTHESIS = "H1"

# constants of the frozen rule that are not numbers in the pre-registration's front matter
PARAMS_FILE = Path(__file__).resolve().parents[3] / "config" / "research" / "tsy_eom.yaml"
PARAMS = yaml.safe_load(PARAMS_FILE.read_text())
