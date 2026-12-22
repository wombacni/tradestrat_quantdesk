# Department review, December 2026

Start with `DECISION.md`: verdicts on the strategies, the owner's decision of 22 Dec 2026 and the research lines
that follow from it. The report for reading is `QuantDesk-Department-Review-2026-12-22.pdf`.

## Contents

| Path | What it is |
|---|---|
| `DECISION.md` | The record. Read this first. |
| `QuantDesk-Department-Review-2026-12-22.pdf` | The 13-page report. |
| `teams/BRIEF.md` | The rules every team worked under. |
| `teams/A_evidence` | Statistical evidence for the eight best records, power, paper-book rules. |
| `teams/B_programme` | Autopsy of the 13 pre-registered December ideas and of the pass criteria. |
| `teams/C_execution` | Timing, costs and execution of the reversal, the momentum books and the DAX rule. |
| `teams/D_portfolio` | Market exposure of the core book, 32 fixed-rule books, drawdown risk. |
| `teams/E_vol_carry` | Option selling, VIX roll, carry (exploratory, data to 2021). |
| `teams/E2_cboe_rerun` | The same work rerun on the Cboe indices and VIX futures after the owner released them. |
| `teams/F_sessions` | Overnight, intraday and calendar effects (exploratory, data to 2021). |
| `teams/G_scan` | Scored scan of 17 areas, published factor themes, market access. |
| `teams/H_redteam` | Red team on direction and process; kill criteria it proposed (not adopted as a whole). |
| `report/` | The script that built the PDF from the teams' chart files. |

Each team folder holds `REPORT.md`, `figures.json` (every number with its source), chart data and the scripts.

## Status of these files

- **Exploratory.** Nothing here is a pre-registered result and nothing here enters the trial register. A number
  from these folders may motivate a pre-registration; it is never the evidence for a strategy.
- **Scripts are a record, not a tool.** They ran outside the repository against the local store. Absolute
  paths were replaced by `<repo>`, `<teams>` and `<scratch>`, so they do not run as they are. They are excluded
  from the lint check (`pyproject.toml`).
- **Checked by the lead:** Team A's key figures. See `DECISION.md` section 6 for everything that was not.
