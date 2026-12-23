# Adding a record of this batch: four steps

For each `history/snapshots/local-2026-12-23/<id>/`:

**1. `config/audit_verdicts.yaml`**, under `strategies:` (lead's advice, not the audit's; `retire` also needs `stage: retired` in the record):

```yaml
  <id>: {verdict: improve, by: lead, date: "2026-12-23", reason: "Lead's advice after the test, not the audit's: <one sentence from RESULT.md>."}
```

**2. The record's `summary.json`** must carry the same entry:

```json
"audit": {"date": "2026-12-23", "verdict": "improve", "by": "lead", "reason": "<same text>"}
```

In the same edit add to `caveats` what the page would otherwise drop (tier, ranks, replication, later months); only `caveats`, `verdict_text` and `meta.known_biases` show free text. Rewriting a record with its script drops hand edits.

**3. `site/assets/strategy-notes.js`**, inside `NOTES` (no result figures; never write "read once" or "untouched", a test bans them):

```js
  <id>: {
    summary: "What it holds, and why it was tested.",
    steps: ["Rule and timing.", "Costs.", "Compared with ...", "Periods: ...", "Full result: docs/research/next-level/results/<id>/RESULT.md."],
    why: "Mechanism and source.",
    risks: "Main limits.",
  },
```

**4. `docs/research/knowledge_base.yaml`**: one entry with id `<id>` (copy `tech_energy_barbell`), then `python scripts/knowledge_base.py render`.

At the end of the batch the lead runs `python -m quantdesk.lab record` once (rows in `history/lab_log.csv` for the page's log), then `ruff check . && pytest -q && python -m quantdesk.pipeline --source synthetic`.
