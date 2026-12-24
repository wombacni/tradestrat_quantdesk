// Tab "Overview": growth of $1, test conditions, drawdown, calendar years, side by side.
// Also the line chart with its readout and legend used by "Returns".
import { esc } from "./util.js";
import { linesChart, legendToggles } from "./charts.js";
import { barsChart, readoutHtml } from "./charts-lab.js";
import { isNum, fNum, fPct, fSgnPct, dir, dLong, yr, disclose, table, card, none, whyNoDaily } from "./lab-kit.js";

export const C = { strategy: "var(--s1)", bm: "var(--s8)", ew: "var(--s2)" }; // as the explanations name them
const lagText = (lag) => (!isNum(lag) ? "" : lag === 0 ? "Lag 0: signal and fill on the same day." : `Lag ${lag}: the fill comes after the data the decision uses.`);

/** Keys under a chart; `toggle` makes them buttons that hide and show their line. */
export const legend = (series, toggle = false) => `<div class="lg">${series.map((s) => {
  const key = `<i class="${s.dash ? "dash" : ""}" style="background:${s.color}" aria-hidden="true"></i>`;
  return toggle ? `<button type="button" data-line="${esc(s.name)}" aria-pressed="true">${key}${esc(s.name)}</button>` : `<span>${key}${esc(s.name)}</span>`;
}).join("")}</div>`;

/** Readout (also at rest: the latest day), chart and legend. opts: what linesChart takes, plus cls of the plot. */
export function lineBlock(box, { x, series, fmt, signal, label, cls = "", ...opts }) {
  box.innerHTML = `<div class="readout sv-read"></div><div class="sv-plot ${cls}"></div>${series.length > 1 ? legend(series, true) : ""}`;
  const read = box.querySelector(".readout");
  const show = (i) => {
    const at = i ?? x.length - 1;
    read.innerHTML = readoutHtml([["Date", dLong(x[at])], ...series.map((s) => [s.name, fmt(s.values?.[at])])]);
  };
  show(null);
  const chart = linesChart(box.querySelector(".sv-plot"), { x, series, fmt, signal, label, onRead: show, ...opts });
  if (series.length > 1) legendToggles(box, chart, { signal });
}

const STAT_ROWS = [
  ["Total return", "total_return", fPct, "Growth over the whole period, compounded."],
  ["CAGR", "cagr", fPct, "Compound annual growth rate."],
  ["Volatility", "vol_ann", fPct, "Annualised standard deviation of daily returns: how bumpy the ride is."],
  ["Sharpe above T-bill", "sharpe_excess", fNum, "Return beyond cash in T-bills, per unit of risk."],
  ["Sharpe, total return", "sharpe", fNum, "Return per unit of risk with no T-bill rate taken off. A book that is mostly in cash can score high here from interest alone."],
  ["Sortino, total return", "sortino", fNum, "Like the total-return Sharpe, but only downside swings count as risk."],
  ["Max drawdown", "max_drawdown", fPct, "Worst fall from a peak to a later trough."],
  ["Calmar ratio", "calmar", fNum, "CAGR divided by the size of the worst drawdown."],
  ["Best month", "best_month", fPct, null],
  ["Worst month", "worst_month", fPct, null],
  ["Positive months", "positive_months_share", (v) => fPct(v, 0), "Share of calendar months with a gain."],
  ["Time in market", "time_in_market", (v) => fPct(v, 0), "Share of days with a position open."],
  ["Average exposure", "avg_exposure", (v) => fPct(v, 0), "Average gross exposure: 100% is fully invested."],
  ["Skew (daily)", "skew_daily", fNum, "Negative: occasional large losses; positive: occasional large gains."],
  ["Excess kurtosis (daily)", "excess_kurtosis_daily", (v) => fNum(v, 1), "How fat the tails are compared with a normal distribution; high means rare extreme days."],
];

function spansOf(t) {
  const w = t.windows || {}, out = [];
  if (w.oos) out.push({ from: w.oos[0], to: w.oos[1], label: t.info?.in_sample ? "In sample" : "Out of sample", color: "var(--sec)", opacity: 0.055 });
  if (w.holdout) out.push({ from: w.holdout[0], to: w.holdout[1], label: "Holdout", color: "var(--note)", opacity: 0.1 });
  return out;
}

export function render(root, t, { P, bmName, info, signal }) {
  const c = t.curves || {}, g = c.growth || {};
  const hasEw = !!g.bench_ew, hasBm = !!g.benchmark, held = !!t.daily_withheld;
  const conds = [
    info.out_of_sample ? disclose("What was unseen", `<p>${esc(info.out_of_sample)}</p>`) : "",
    info.execution ? disclose("When it trades", `<p>${esc(`${info.execution} ${lagText(info.lag)}`.trim())}</p>`) : "",
  ].join("");
  root.innerHTML = `
    ${card("Growth of $1", `<div class="sv-growth"></div>`, { meta: "log scale", info: `What $1 invested at the start of the file would have become, after costs. The scale is logarithmic, so equal vertical steps are equal percentage gains. Shaded: the years behind the headline figure and the holdout. Dashed: the same strategy at double trading cost${hasEw ? "; teal: holding every stock of the same universe in equal weight, which shows how much comes from the universe alone" : ""}.<p class="sv-gnote"></p>` })}
    ${conds ? card("Test conditions", conds, { cls: "sv-cond" }) : ""}
    <div class="sv-pair">
      ${card("Drawdown", `<div class="sv-dd"></div>`, { meta: "underwater", info: "How far below its previous high the strategy (and the benchmark) stood on each day. The deeper and longer the dip, the harder it was to hold on." })}
      ${card("Calendar years", `<div class="sv-years"></div>`, { meta: `<span class="sv-ymeta">strategy vs benchmark</span>`, info: "Return in each calendar year, strategy against benchmark. Lighter bars are partial years (a file that starts or ends mid-year)." })}
    </div>
    ${card("Side by side", `<div class="sv-stats"></div>`, { meta: esc(P.label || ""), info: "The same statistics for the strategy, its benchmark and (where the record has it) an equal-weight holding of the same universe, over the period chosen above. Tap the (i) of a row for what it means." })}`;
  const $ = (s) => root.querySelector(s);

  if (!c.dates?.length || !g.strategy) $(".sv-growth").innerHTML = none(held ? whyNoDaily(t) : "No growth curve in this record.");
  else {
    lineBlock($(".sv-growth"), {
      x: c.dates, log: true, spans: spansOf(t), fmt: (v) => (isNum(v) ? `${+v.toPrecision(3)}×` : "–"), signal, cls: "tall", label: "Growth of $1",
      series: [
        { name: "Strategy", values: g.strategy, color: C.strategy, width: 2 },
        ...(hasBm ? [{ name: bmName, values: g.benchmark, color: C.bm, width: 1.5 }] : []),
        ...(hasEw ? [{ name: "Equal-weight universe", values: g.bench_ew, color: C.ew, width: 1.5 }] : []),
        ...(g.strategy_2x_cost ? [{ name: "Double cost", values: g.strategy_2x_cost, color: C.strategy, width: 1.25, dash: "4 4" }] : []),
        ...(g.strategy_gross ? [{ name: "Before costs", values: g.strategy_gross, color: "var(--s5)", width: 1.25 }] : []),
      ],
    });
    const w = t.windows || {};
    $(".sv-gnote").textContent = w.oos
      ? `Shaded: ${info.in_sample ? "in sample" : "out of sample"} ${yr(w.oos[0])} to ${yr(w.oos[1])}${w.holdout ? `, holdout ${yr(w.holdout[0])} to ${yr(w.holdout[1])}` : ""}.${hasBm ? "" : " No benchmark line: its prices are not in this build."}`
      : "No days are flagged as out of sample in this record, so every figure covers the whole file.";
  }

  const dd = c.drawdown;
  if (!c.dates?.length || !dd?.strategy) $(".sv-dd").innerHTML = none(held ? whyNoDaily(t, "No drawdown curve: ") : "No drawdown curve in this record.");
  else {
    lineBlock($(".sv-dd"), { x: c.dates, zero: true, fmt: (v) => fPct(v, 0), signal, label: "Drawdown", series: [
      { name: "Strategy", values: dd.strategy, color: C.strategy, area: true, width: 1.5 },
      ...(dd.benchmark ? [{ name: bmName, values: dd.benchmark, color: C.bm, width: 1.25 }] : []),
    ] });
  }

  const cy = t.tables?.calendar_years || [];
  if (!cy.length) $(".sv-years").innerHTML = none("No calendar-year table in this record.");
  else {
    const anyBm = cy.some((r) => isNum(r.benchmark));
    const series = [{ name: "Strategy", values: cy.map((r) => r.strategy), color: C.strategy }, ...(anyBm ? [{ name: bmName, values: cy.map((r) => r.benchmark), color: C.bm }] : [])];
    const box = $(".sv-years");
    box.innerHTML = `<div class="readout sv-read"></div><div class="sv-plot"></div>${legend(series)}`;
    const show = (i) => {
      const r = cy[i ?? cy.length - 1];
      box.querySelector(".readout").innerHTML = readoutHtml([
        ["Year", `${r.year}${r.partial ? " (partial year)" : ""}`],
        ["Strategy", fPct(r.strategy), dir(r.strategy)],
        ...(anyBm ? [[bmName, fPct(r.benchmark)]] : []),
        ...(isNum(r.excess_vs_benchmark) ? [["Excess", fSgnPct(r.excess_vs_benchmark), dir(r.excess_vs_benchmark)]] : []),
      ]);
    };
    show(null);
    barsChart(box.querySelector(".sv-plot"), {
      cats: cy.map((r) => String(r.year)), catLabel: (i) => String(cy[i].year).slice(2), fmt: (v) => fPct(v, 0), series,
      dim: new Set(cy.map((r, i) => (r.partial ? i : -1)).filter((i) => i >= 0)), signal, label: "Calendar years", onRead: show,
    });
    const beat = cy.filter((r) => isNum(r.excess_vs_benchmark));
    if (beat.length) $(".sv-ymeta").textContent = `${beat.filter((r) => r.excess_vs_benchmark > 0).length} of ${beat.length} years ahead of ${bmName}`;
  }

  const s = P.strategy, b = P.benchmark, e = P.bench_ew;
  if (!s) { $(".sv-stats").innerHTML = none("This period has fewer than 20 days."); return; }
  const rows = STAT_ROWS.filter(([, k]) => [s, b, e].some((o) => o && isNum(o[k]))).map(([label, k, f, why]) => ({
    cells: [label, f(s[k]), b ? f(b[k]) : "–", ...(e ? [f(e[k])] : [])], info: why ? esc(why) : null,
  }));
  $(".sv-stats").innerHTML = table({ head: ["", "Strategy", esc(bmName), ...(e ? ["Equal-weight universe"] : [])], rows, cls: "cmp" });
}
