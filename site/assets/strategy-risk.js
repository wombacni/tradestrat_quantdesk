// Tab "Risk": deepest drawdowns, regimes, tail risk.
import { esc } from "./util.js";
import { isNum, fNum, fPct, fSgnPct, dir, dShort, dLong, yr, dur, isExcess, figStrip, table, card, none, pairBars, whyNoDaily } from "./lab-kit.js";

/** Return beyond the market for a period, measured above the T-bill wherever the record allows it: without that,
 * interest on idle cash would look like skill. Headline and holdout come from the summary (Newey-West t). */
export function alphaOf(info, p, pk, headline) {
  const rel = p.relative || {};
  if (!isExcess(info)) return { ann: rel.alpha_ann, t: rel.alpha_t, why: "" };
  const src = pk === headline ? info : pk === "holdout" ? info.holdout : null;
  if (src) return { ann: src.alpha_ann, t: src.alpha_t, why: "" };
  return rel.alpha_basis === "excess" ? { ann: rel.alpha_ann, t: rel.alpha_t, why: "" } : { ann: null, t: null, why: "only for the headline and holdout periods" };
}

const range = (x) => `<small class="sv-sub">${dShort(x.start)} ${yr(x.start)} to ${dShort(x.end)} ${yr(x.end)}</small>`;

export function render(root, t, { P, pk, bmName, info, signal }) {
  const dds = t.tables?.drawdowns || [], rg = t.regimes;
  const s = P.strategy || {}, b = P.benchmark || null, r = P.relative || null;
  const nb = "no benchmark prices", al = alphaOf(info, P, pk, t.headline_block);
  const figs = [
    { k: "VaR 95% (daily)", v: fPct(s.var95_daily, 2), s: b ? `${esc(bmName)} ${fPct(b.var95_daily, 2)}` : "", info: "Value at risk: on 19 days out of 20 the loss was smaller than this; on the worst 1 day in 20 it was at least this big." },
    { k: "CVaR 95% (daily)", v: fPct(s.cvar95_daily, 2), s: b ? `${esc(bmName)} ${fPct(b.cvar95_daily, 2)}` : "", info: "Expected shortfall: the average loss on those worst 1-in-20 days. It looks at how bad the bad days are, not just where they start." },
    { k: "Up capture", v: r ? fNum(r.up_capture, 2) : "–", s: r ? "of the benchmark's up days" : nb, info: "How much of the benchmark's gain the strategy kept on days the benchmark rose. 1 is all of it, 0 none, above 1 more than all." },
    { k: "Down capture", v: r ? fNum(r.down_capture, 2) : "–", s: r ? "of the benchmark's down days" : nb, info: "How much of the benchmark's loss the strategy took on days the benchmark fell. Below 1 it cushioned the fall; below 0 it made money while the benchmark lost." },
    { k: "Beta", v: r ? fNum(r.beta, 2) : "–", s: r ? `correlation ${fNum(r.correlation, 2)}` : nb, info: "How much the strategy moves when the benchmark moves 1%. 1 moves in step, 0 is independent of it." },
    { k: "Tracking error", v: r ? fPct(r.tracking_error_ann) : "–", s: r ? "yearly, versus the benchmark" : nb, info: "How much the strategy's returns differ from the benchmark's, as a yearly standard deviation. Low means it behaves like the benchmark." },
    { k: "Alpha beyond the market", v: isNum(al.ann) ? fSgnPct(al.ann) : "–", klass: isNum(al.t) && Math.abs(al.t) >= 2 ? dir(al.ann) : "", s: isNum(al.t) ? `t-stat ${fNum(al.t, 1)}` : al.why || nb, info: "The yearly return not explained by the benchmark's moves. A t-statistic of 2 or more means it is unlikely to be chance." },
    { k: "Months beating it", v: r ? fPct(r.months_beating_share, 0) : "–", s: r ? `${r.n_months} months` : nb, info: "Share of calendar months in which the strategy beat the benchmark." },
  ];
  const drawdowns = dds.length ? table({
    head: ["Depth", "Peak", "Trough", "Recovered", "Length", "To trough", "To recover"],
    cls: "stick1",
    fold: { 2: 1, 5: 1, 4: 0, 6: 3 },
    rows: dds.map((d) => ({ cells: [`<span class="down">${fPct(d.depth)}</span>`, dLong(d.start), dLong(d.trough), d.recovered ? dLong(d.recovery) : `<span class="note">not yet</span>`, dur(d.length_days), dur(d.days_to_trough), d.recovered ? dur(d.days_to_recover) : "–"] })),
  }) : none("No drawdown table in this record.");
  const regimes = rg
    ? `<div class="seg sv-rk-sel" role="group" aria-label="Regimes"><button type="button" data-k="direction" aria-pressed="true"><span>Market up or down</span></button><button type="button" data-k="volatility" aria-pressed="false"><span>Calm or stormy</span></button><button type="button" data-k="stress" aria-pressed="false"><span>Stress periods</span></button></div><div class="sv-rk-body"></div>`
    : none(`Regimes need benchmark prices and at least 60 days in the headline period. ${t.benchmark?.available === false ? t.benchmark.reason || "" : ""}`); // none() escapes
  root.innerHTML = `
    ${card("Deepest drawdowns", drawdowns, { meta: `${dds.length} deepest`, info: "The five worst episodes from a peak to the trough and back to the old high, over the whole file. Length runs from the peak to the recovery, or to the last date when it has not recovered." })}
    ${card("Regimes", regimes, { meta: "headline period", info: "How the strategy behaved when the market was in a particular state, on the headline period whatever period is selected above. A strategy that only works when the market rises is a market bet, not an edge.<p class='sv-rknote'></p>" })}
    ${card("Tail risk and market sensitivity", figStrip("sv-risk", figs, "k4"), { meta: P.label || "", info: "Figures for the period chosen at the top. Tap an (i) for what each one means." })}`;
  if (!rg) return;

  const show = (k) => {
    const box = root.querySelector(".sv-rk-body"), note = (text) => { const n = root.querySelector(".sv-rknote"); if (n) n.textContent = text; };
    note("");
    if (k === "stress") {
      if (t.daily_withheld) { box.innerHTML = none(whyNoDaily(t, "No stress windows: ")); return; }
      const st = rg.stress || [];
      const cov = st.filter((x) => x.covered);
      const max = Math.max(0.05, ...cov.flatMap((x) => [Math.abs(x.strategy_return ?? 0), Math.abs(x.benchmark_return ?? 0)]));
      box.innerHTML = table({
        head: ["Window", "Strategy", esc(bmName), "Strategy worst dip", `${esc(bmName)} worst dip`, ""],
        fold: { 2: 1, 4: 3, 5: null },
        rows: st.map((x) => x.covered
          ? { cells: [`${esc(x.window)}${range(x)}`, `<span class="${dir(x.strategy_return)}">${fSgnPct(x.strategy_return)}</span>`, `<span class="${dir(x.benchmark_return)}">${fSgnPct(x.benchmark_return)}</span>`, fPct(x.strategy_max_drawdown), fPct(x.benchmark_max_drawdown), pairBars(x.strategy_return, x.benchmark_return, max)] }
          : { cls: "dimrow", cells: [`${esc(x.window)}${range(x)}`, `<span class="sec sv-nocover">not covered by this record's period</span>`, "", "", "", ""] }),
        cls: "stick1 regime",
      });
      if (!cov.length) note("None of the named stress windows lies inside the headline period of this record.");
      return;
    }
    const rows = rg[k] || [];
    const max = Math.max(0.05, ...rows.flatMap((x) => [Math.abs(x.strategy_ann_return ?? 0), Math.abs(x.benchmark_ann_return ?? 0)]));
    box.innerHTML = table({
      head: ["", "Months", "Strategy, a year", `${esc(bmName)}, a year`, "Hit rate", ""],
      fold: { 1: [0, (n) => `${n} months`], 3: 2, 5: null },
      rows: rows.map((x) => ({ cells: [esc(x.regime), String(x.n_months), `<span class="${dir(x.strategy_ann_return)}">${fSgnPct(x.strategy_ann_return)}</span>`, `<span class="${dir(x.benchmark_ann_return)}">${fSgnPct(x.benchmark_ann_return)}</span>`, `${fPct(x.strategy_hit_rate, 0)} <span class="sec">/ ${fPct(x.benchmark_hit_rate, 0)}</span>`, pairBars(x.strategy_ann_return, x.benchmark_ann_return, max)] })),
      cls: "stick1 regime",
    });
    note(`Annual returns compound the monthly ones. Hit rate: share of months above zero, strategy / benchmark.${k === "volatility" && isNum(rg.volatility_median_ann) ? ` The split is the median benchmark volatility, ${fPct(rg.volatility_median_ann, 0)} a year.` : ""} Bars: strategy (blue) and benchmark (grey) on one scale.`);
  };
  show("direction");
  const sel = root.querySelector(".sv-rk-sel");
  sel.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    sel.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    show(b.dataset.k);
  }, { signal });
}
