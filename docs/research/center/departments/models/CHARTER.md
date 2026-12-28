# Department `models` (short code `ml`)

**Question.** Where does a learned or continually re-estimated model beat the simple rule, by a margin fixed beforehand, after costs? The owner likes rules that estimate their settings anew from past data.

## Ground covered: do not walk it again

- Learned weights (two versions), trees, networks and transformers on small and mid caps, coin models, networks on chart pictures (three attempts), a procedure over 405 features (`discovery`). Search `learned`,
  `models`, `engine`, `discovery`.
- What came out: ridge on the same numbers was as good or better almost every time; ranking power before costs died in turnover; calm stocks look like skill in rank tests (lesson 13).

## Current direction

1. **Learn the decision, not the forecast:** weights with costs, bands and risk inside the objective, against the same signals with a fixed rule.
2. **When does re-estimation help at all?** One clean measurement across the desk's existing rules: fixed settings, yearly choice, average of all settings, shrunk choice. This serves every department.
3. **Few inputs, strong priors:** combinations of three to ten signals that each have a reason. No new search over hundreds.

## Data and traps

`quantdesk.us_panel`, `ext/jkp` and `ext/osap` (published, gross), `ext/crypto_archive`. Tuning inside each training window only, gaps between training and test, every setting counted. State the size of effect the panel can show;
run the noise check at real size (lesson 16). A run over 4 GB or 20 minutes needs the head's word.

## Sources to start with

Gu, Kelly and Xiu; Jensen, Kelly, Malamud and Pedersen (costs in learning); DeMiguel and others on simple weights; Lopez de Prado on testing; Avramov and others on costs of learned strategies. From memory: read before citing.
