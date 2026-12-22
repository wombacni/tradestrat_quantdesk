// The tearsheet: #/s/<id>/<tab> for every strategy with a research record (data/lab/<id>.json, schema in docs/DASHBOARD.md).
// Tabs render only when opened; the file is fetched when the page opens. A missing figure is a dash or a plain sentence.
import { $, $$, getJSON, esc, head, tip, clamp, dotRange, heatStyle } from "./util.js";
import { lineChart, barChart, xyChart, heatTable, bindHeat, cssVar } from "./charts.js";
import {
  isNum, fNum, fSg, fPct, fSgnPct, dir, MONTHS, dShort, dLong, yr, dur, thousands, VLABEL, METRIC,
  pill, stagePill, famLabel, figStrip, table, more, capCls, disclose, pairBars, copyText,
  auditTag, DSR_EXPLAIN, dsrHot, isExcess, sharpeName, metricName, NO_CURVE,
} from "./lab-kit.js";
import { icon } from "./icons.js";
import { NOTES } from "./strategy-notes.js";

const PERIODS = [["oos", "Out of sample"], ["holdout", "Holdout"], ["since_2010", "Since 2010"], ["full", "Full period"]];
const periodPick = {}; // remembered per strategy while the page stays open
const card = (title, body, o = {}) => `<section class="card ${o.cls || ""}">${head(title, { meta: o.meta, info: o.info, right: o.right })}${body}</section>`;
const col = (n) => cssVar(`--s${n}`);
const trunc = (s, n) => (String(s).length > n ? `${String(s).slice(0, n - 1)}…` : String(s));
const pv = (v) => (v == null ? "none" : typeof v === "number" ? String(+v.toFixed(4)) : String(v).replace(/_/g, " ")); // null: the setting is off
const samep = (a, b) => !!a && !!b && Object.keys(a).length === Object.keys(b).length && Object.keys(a).every((k) => a[k] === b[k]);
const none = (msg) => `<div class="empty">${msg}</div>`;
// "Test result: " is read out but not shown on a phone, so the chips fit one line
const resultPill = (v) => pill(v, `<span class="ts-pre">Test result: </span>`);
// a warning: its bold part always shows; on a phone the rest is cut to two lines
const banner = (lead, rest) => `<div class="banner ts-banner">${clamp(`<b>${lead}</b> ${rest}`, { lines: 2, cls: "bn" })}</div>`;
const cap = (x) => (x ? x.charAt(0).toUpperCase() + x.slice(1) : "");
const lagText = (lag) => (!isNum(lag) ? "" : lag === 0 ? "Lag 0: signal and fill on the same day." : `Lag ${lag}: the fill comes after the data the decision uses.`);

export async function tearsheet(view, id, tab, ctx) {
  const idx = await getJSON("data/lab.json").catch(() => ({ strategies: [] }));
  const row = (idx.strategies || []).find((s) => s.id === id);
  let t = null, err = null;
  try { t = await getJSON(`data/lab/${id}.json`); } catch (e) { err = row?.tearsheet_error || "The tearsheet file is not in this build."; }
  if (!t) { head404(view, row, err, ctx); return; }

  const info = t.info || {}, bm = t.benchmark || {}, bmName = bm.label || bm.id || "benchmark";
  const avail = PERIODS.filter(([k]) => t.periods?.[k]?.available).map(([k, l]) => [k, t.periods[k].label || l]); // "In sample" comes from the record
  const headline = t.headline_block && t.periods?.[t.headline_block]?.available ? t.headline_block : avail[0]?.[0] || "full";
  let pk = periodPick[id] && t.periods?.[periodPick[id]]?.available ? periodPick[id] : headline;
  const hasTrades = !!(t.trades && t.trades.n_trades);
  const live = !!ctx.hasLive(id);
  const TABS = [["overview", "Overview"], ["returns", "Returns"], ["risk", "Risk"], ["robustness", "Robustness"], ...(hasTrades ? [["trades", "Trades"]] : []), ["history", "History"], ["method", "Method"], ...(live ? [["live", "Live build"]] : [])];
  const [tabKey, sub] = String(tab || "").split("/");
  let cur = TABS.some(([k]) => k === tabKey) ? tabKey : "overview";
  const hp = t.windows?.headline_period || info.period;
  const P = () => t.periods[pk] || {};
  const paper = id === "meanrev_etf_opt" && (idx.strategies || []).some((s) => s.id === "meanrev_etf_opt_1540");

  const universe = String(info.universe || (Array.isArray(t.meta?.universe) ? t.meta.universe.join(", ") : t.meta?.universe) || "not stated");
  const corr = correctionLine(info), upper = upperLine(info);
  const foots = [
    corr ? disclose(`<span class="hot">${info.supersedes && isNum(info.supersedes.point) ? "Corrected on" : "New record,"} ${dLong(info.run_date)}</span>`, `<p class="foot-note">${corr}</p>`) : "",
    disclose("Notes", `${upper ? `<p class="foot-note">${upper}</p>` : ""}<p class="foot-note" id="ts-pnote"></p>`),
  ].join("");

  // laptop: the grid of fields; phone: one line, the fields behind "Details"
  const bmNote = `${bm.is_default ? ` <span class="mu">(assumed)</span>` : ""}${bm.available === false ? ` <span class="mu">(no prices)</span>` : ""}`;
  const runDate = dLong(info.run_date || (t.meta?.run_date) || t.runs?.at(-1)?.run_date);
  const facts = (uni) => `<dl class="ts-facts">
        <div><dt>Universe</dt><dd>${uni}</dd></div>
        <div><dt>Benchmark</dt><dd>${esc(bmName)}${bmNote}</dd></div>
        <div><dt>${info.in_sample ? `<span class="hot">In sample</span>` : "Out of sample"}</dt><dd class="n">${hp ? `<span class="nw">${dLong(hp[0])} to</span> <span class="nw">${dLong(hp[1])}</span>` : "–"}</dd></div>
        <div><dt>Run</dt><dd class="n">${runDate}</dd></div>
      </dl>`;
  const factLine = `vs ${esc(bmName)}${bmNote} · ${info.in_sample ? `<span class="hot">In sample</span> ` : ""}${hp ? `${yr(hp[0])} to ${yr(hp[1])}` : "–"} · run ${runDate}`;

  view.innerHTML = `
    <div class="say ts-head">
      <div class="crumb"><a href="#/strategies">Strategies</a> / ${esc(famLabel(info.family))}</div>
      <h1 class="wide">${esc(info.name || id)}</h1>
      <div class="ts-pills">${resultPill(info.verdict)}${auditTag(info.audit)}${info.stage && info.stage !== "retired" ? stagePill(info.stage) : ""}</div>
      ${info.verdict_text ? clamp(esc(info.verdict_text), { cls: "lede" }) : ""}
      ${paper ? `<p class="foot-note">The paper account does not trade this rule but its 15:40 form: <a class="linkb" href="#/s/meanrev_etf_opt_1540">see that record</a>.</p>` : ""}
      <div class="ts-facts-wide">${facts(universe.length > 40 ? tip(universe, `<span class="ts-uni">${esc(universe)}</span>`, { title: "Universe", cls: "plain ts-unib" }) : esc(universe))}</div>
      <div class="ts-facts-line"><p>${factLine}</p>${disclose("Details", facts(esc(universe)))}</div>
    </div>
    ${info.tradable === false ? banner("Not tradable as tested.", `${esc(info.not_tradable_reason || "")} No headline figure is shown.`) : ""}
    ${bm.synthetic ? banner("Synthetic benchmark.", `${esc(bmName)} prices are synthetic in this build, so excess returns, information ratio and every comparison with the benchmark are not real.`) : ""}
    ${bm.available === false ? banner("No benchmark.", `${esc(bm.reason || "Benchmark prices are not in this build.")} Figures relative to it are left out.`) : ""}
    <section class="pane ts-strip" aria-label="Key figures">
      <div class="ph"><h2>Key figures</h2>${avail.length > 1 ? `<div class="r periodsel"><span class="mu">Period</span><div class="tabs sm" id="ts-period" role="group" aria-label="Period">${avail.map(([k, l]) => `<button data-k="${k}" class="${k === pk ? "on" : ""}" aria-pressed="${k === pk}">${l}</button>`).join("")}</div></div>` : `<span class="r">${esc(avail[0]?.[1] || "")}</span>`}</div>
      <div id="ts-figs"></div>
      <div class="ts-base">${baseBlock(info)}</div>
      <div class="ts-foots">${foots}</div>
    </section>
    <div class="tabs page ts-tabs" id="ts-tabs" role="tablist">${TABS.map(([k, l]) => `<button role="tab" data-k="${k}" class="${k === cur ? "on" : ""}" aria-selected="${k === cur}">${l}</button>`).join("")}</div>
    <div id="ts-body" class="ts-body" role="tabpanel"></div>`;

  // a change of period swaps the tiles only, so "All figures" and the notes stay as the reader left them
  const drawFigs = () => {
    const box = $("#ts-figs"), old = box.querySelector(".kfs");
    const html = figStrip("kf-main", keyFigures(t, P(), pk, bmName), "k4", { cap: 4 });
    if (!old) box.innerHTML = html;
    else {
      const tpl = document.createElement("template");
      tpl.innerHTML = html;
      const next = tpl.content.querySelector(".kfs");
      if (box.querySelector('[data-more][aria-expanded="true"]')) next.querySelectorAll(".hid-p").forEach((n) => { n.dataset.cut = "hid-p"; n.classList.remove("hid-p"); });
      old.replaceWith(next);
    }
    const p = P();
    const note = p.note && p.note !== info.out_of_sample ? ` ${cap(String(p.note).replace(/\.$/, ""))}.` : ""; // that sentence has its own card
    $("#ts-pnote").textContent = `${p.label || ""}: ${dLong(p.start)} to ${dLong(p.end)}, ${thousands(p.n_days)} trading days.${note}`.replace(/^: /, "");
  };
  drawFigs();
  $("#ts-period")?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || b.dataset.k === pk) return;
    pk = periodPick[id] = b.dataset.k;
    $$("#ts-period button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); });
    drawFigs();
    if (["overview", "returns", "risk"].includes(cur)) render();
  });

  const root = $("#ts-body");
  const RENDER = { overview, returns, risk, robustness, trades, history: historyTab, method };
  function render() {
    root.innerHTML = "";
    if (cur === "live") { root.innerHTML = `<div id="live-root"></div>`; ctx.liveInto($("#live-root"), id, sub); return; }
    RENDER[cur](root, t, { P: P(), pk, bmName, info, id });
  }
  $("#ts-tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || b.dataset.k === cur) return;
    cur = b.dataset.k;
    $$("#ts-tabs button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); });
    history.replaceState(null, "", `#/s/${id}/${cur}`);
    render();
  });
  render();
}

/** A strategy whose tearsheet is missing: the index row still says where it stands. */
function head404(view, row, err, ctx) {
  view.innerHTML = `<div class="say"><div class="crumb"><a href="#/strategies">Strategies</a></div><h1 class="wide">${esc(row?.name || "Strategy")}</h1>
    ${row ? `<div class="ts-pills">${resultPill(row.verdict)}${auditTag(row.audit)}</div>${row.verdict_text ? clamp(esc(row.verdict_text), { cls: "lede" }) : ""}` : ""}</div>
    <div class="note">The full tearsheet is not available: ${esc(err)} The leaderboard figures are shown on the Strategies page.</div>`;
}

// ------------------------------------------------------------------ key figures
/** Return beyond the market for a period, measured above the T-bill wherever the record allows it: without that,
 * interest on idle cash would look like skill. Headline and holdout come from the summary (Newey-West t). */
function alphaOf(info, p, pk, headline) {
  const rel = p.relative || {};
  if (!isExcess(info)) return { ann: rel.alpha_ann, t: rel.alpha_t, why: "" };
  const src = pk === headline ? info : pk === "holdout" ? info.holdout : null;
  if (src) return { ann: src.alpha_ann, t: src.alpha_t, why: "" };
  return rel.alpha_basis === "excess" ? { ann: rel.alpha_ann, t: rel.alpha_t, why: "" } : { ann: null, t: null, why: "only for the headline and holdout periods" };
}

function keyFigures(t, p, pk, bm) {
  const info = t.info || {}, s = p.strategy || {}, b = p.benchmark || null, r = p.relative || null;
  const nb = "no benchmark prices in this build";
  const main = pk === t.headline_block, ir = info.metric === "information_ratio";
  const excess = isNum(s.sharpe_excess);
  const dsr = info.deflated_sharpe;
  const a = alphaOf(info, p, pk, t.headline_block);
  const dbl = main ? info.double_cost : pk === "holdout" ? info.holdout?.double_cost : null;
  const range = (lo, hi, f) => (isNum(lo) ? `95% range ${f(lo)} to ${f(hi)}` : "range not computed");
  const items = [
    { k: sharpeName(excess), v: fNum(excess ? s.sharpe_excess : s.sharpe), s: excess ? range(s.sharpe_excess_lo95, s.sharpe_excess_hi95, fNum) : range(s.sharpe_lo95, s.sharpe_hi95, fNum), s2: excess ? `total return ${fNum(s.sharpe)}` : "",
      info: `Return per unit of risk, after costs${excess ? ", beyond what cash in T-bills would have earned. The total-return figure also counts that interest" : ". This record has no figure above the T-bill, so interest is not taken off"}. About 0.5 is decent, 1 is strong, 0 is no gain. The 95% range is a bootstrap interval: how far luck alone could move the figure. If it crosses zero, luck explains the result as well as skill.` },
    { k: "CAGR", v: fPct(s.cagr), klass: dir(s.cagr), s: b ? `${esc(bm)} ${fPct(b.cagr)}` : nb,
      info: "Compound annual growth rate: the steady yearly return that would give the same end result." },
    { k: "Excess return", v: r ? fSgnPct(r.excess_cagr) : "–", klass: r ? dir(r.excess_cagr) : "", s: r ? `a year versus ${esc(bm)}` : nb,
      info: `CAGR minus ${esc(bm)}'s over the same days. Positive: it beat simply holding ${esc(bm)}. Negative: holding it would have done better, however good the strategy looks on its own.` },
    { k: "Max drawdown", v: fPct(s.max_drawdown), s: b ? `${esc(bm)} ${fPct(b.max_drawdown)}` : nb,
      info: "The worst fall from a peak to a later trough. At −20% you would, at the worst moment, have been down a fifth from your best." },
    { k: "Information ratio", v: r ? fSg(r.information_ratio) : "–", s: (r && isNum(r.information_ratio_lo95) ? `95% range ${fSg(r.information_ratio_lo95)} to ${fSg(r.information_ratio_hi95)}` : r ? "range not computed" : nb), s2: ir && main ? "the headline figure" : "",
      info: `Return beyond ${esc(bm)} per unit of the risk taken to get it (the Sharpe ratio of the daily difference). Zero means no better than the benchmark; above about 0.5 is good.` },
    { k: "Alpha beyond the market", v: isNum(a.ann) ? fSgnPct(a.ann) : "–", klass: isNum(a.t) && Math.abs(a.t) >= 2 ? dir(a.ann) : "", s: isNum(a.t) ? `t = ${fNum(a.t, 1)}, against ${esc(bm)}` : a.why || nb,
      info: `The yearly return not explained by ${esc(bm)}'s moves. A t-statistic of 2 or more means it is unlikely to be chance; below that, treat it as zero.` },
    { k: "At double cost", v: fSg(dbl), s: isNum(dbl) ? esc(metricName(info)) : "only for the headline and holdout periods",
      info: "The same figure if trading costs were twice as high." },
    { k: "Deflated Sharpe", v: dsr == null ? "–" : dsr < 0.005 ? "&lt;0.01" : fNum(dsr), klass: dsrHot(info) ? "hot" : "", s: isNum(info.n_trials) ? `${thousands(info.n_trials)} variants tried` : "variants tried: not recorded",
      info: `${DSR_EXPLAIN} It does not change with the period chosen above.` },
  ];
  if (info.tradable === false) return items.map((it) => ({ ...it, v: "–", klass: "", s: "not tradable" }));
  // a second sub-line shows on a laptop; on a phone it is in the tile's (i), under the explanation
  return items.map(({ s2, ...it }) => (s2 ? { ...it, s: `${it.s}<span class="ks2"><br>${s2}</span>`, info: `${it.info}<p class="ks2-i">${cap(s2)}.</p>` } : it));
}

/** The same-close figure is only ever this secondary line. */
function upperLine(info) {
  const u = info.upper_bound;
  if (!u || !isNum(u.point)) return "";
  const what = u.metric === "information_ratio" ? "Information ratio" : sharpeName(u.basis === "excess");
  return `If it could trade at the price that gives the signal (impossible): ${fNum(u.point)}${isNum(u.holdout) ? `, holdout ${fNum(u.holdout)}` : ""}. ${what}.`;
}

/** What changed when the record was recomputed: old figure, new figure, reason. */
function correctionLine(info) {
  if (!info.correction) return "";
  const s = info.supersedes, when = dLong(info.run_date);
  if (!s || !isNum(s.point)) return `<b>New record, ${when}.</b> ${esc(info.correction)}`;
  const m0 = s.metric || info.metric;
  const name = (m, excess) => (m === "information_ratio" ? "information ratio" : sharpeName(excess));
  const fig = (v, m) => (m === "information_ratio" ? fSg(v) : fNum(v));
  const was = name(m0, s.sharpe_basis === "excess"), now = name(info.metric, isExcess(info));
  const test = s.verdict && s.verdict !== info.verdict ? ` Test result then: ${VLABEL[s.verdict] || s.verdict}.` : "";
  return `<b>Corrected on ${when}.</b> ${fig(s.point, m0)}${was === now ? "" : ` (${was})`} became ${fig(info.point, info.metric)} (${now}).${esc(test)} ${esc(info.correction)}`;
}

/** Tests of a change to another strategy: the figures of the unchanged one beside them. */
function baseBlock(info) {
  const b = info.against_base;
  if (!b) return "";
  const held = isNum(b.holdout_diff); // the periods are the columns: three narrow ones fit a phone
  const row = (label, main, hold) => ({ cells: [label, main, ...(held ? [hold] : [])] });
  const rows = [
    row("This test", fNum(info.point), fNum(info.holdout?.point)),
    row("Unchanged", fNum(b.base_sharpe), fNum(b.holdout_base_sharpe)),
    row("Difference", fSg(b.diff), fSg(b.holdout_diff)),
  ];
  const range = isNum(b.diff_lo) ? ` Luck alone could put the headline difference anywhere from ${fSg(b.diff_lo)} to ${fSg(b.diff_hi)} (95% range).` : "";
  const why = range ? `<button type="button" class="info-btn" data-info="ts-base-i" data-info-title="Against the unchanged strategy" aria-label="Explain">i</button>` : "";
  return `<h3>Against the unchanged strategy ${why}</h3>${range ? `<div class="info" id="ts-base-i">${range.trim()}</div>` : ""}${table({ head: ["", "Headline period", ...(held ? ["Holdout"] : [])], rows })}<p class="foot-note">${esc(cap(metricName(info)))}. <a class="linkb" href="#/s/${esc(b.id)}">Unchanged strategy</a></p>`;
}

// ------------------------------------------------------------------ overview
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
  if (w.oos) out.push({ from: w.oos[0], to: w.oos[1], label: t.info?.in_sample ? "In sample" : "Out of sample", color: cssVar("--mute"), opacity: 0.055 });
  if (w.holdout) out.push({ from: w.holdout[0], to: w.holdout[1], label: "Holdout", color: cssVar("--note"), opacity: 0.1 });
  return out;
}

function overview(root, t, { P, bmName, info }) {
  const c = t.curves || {}, g = c.growth || {};
  const hasEw = !!g.bench_ew, hasBm = !!g.benchmark, held = !!t.daily_withheld;
  const conds = [
    info.out_of_sample ? disclose("What was unseen", `<p>${esc(info.out_of_sample)}</p>`) : "",
    info.execution ? disclose("When it trades", `<p>${esc(`${info.execution} ${lagText(info.lag)}`.trim())}</p>`) : "",
  ].join("");
  root.innerHTML = `
    ${card("Growth of $1", `<div id="ov-growth"></div>`, { meta: "log scale", info: `What $1 invested at the start of the file would have become, after costs. The scale is logarithmic, so equal vertical steps are equal percentage gains. Shaded: the years behind the headline figure and the holdout. Dashed: the same strategy at double trading cost${hasEw ? "; teal: holding every stock of the same universe in equal weight, which shows how much comes from the universe alone" : ""}.<p id="ov-gnote"></p>` })}
    ${conds ? card("Test conditions", conds, { cls: "mt ts-cond" }) : ""}
    <div class="split mt ts-pair">
      ${card("Drawdown", `<div id="ov-dd"></div>`, { cls: "fillcard", meta: "underwater", info: "How far below its previous high the strategy (and the benchmark) stood on each day. The deeper and longer the dip, the harder it was to hold on." })}
      ${card("Calendar years", `<div id="ov-years"></div>`, { cls: "fillcard", meta: `<span id="ov-ymeta">strategy vs benchmark</span>`, info: "Return in each calendar year, strategy against benchmark. Lighter bars are partial years (a file that starts or ends mid-year)." })}
    </div>
    ${card("Side by side", `<div id="ov-stats"></div>`, { meta: P.label || "", info: "The same statistics for the strategy, its benchmark and (where the record has it) an equal-weight holding of the same universe, over the period chosen above. Tap the (i) of a row for what it means." })}`;
  if (!c.dates?.length || !g.strategy) { $("#ov-growth").innerHTML = none(held ? NO_CURVE : "No growth curve in this record."); }
  else {
    const spans = spansOf(t);
    lineChart($("#ov-growth"), {
      dates: c.dates, height: 350, logY: true, spans, yFormat: (v) => `${+v.toPrecision(3)}×`,
      series: [
        { name: "Strategy", values: g.strategy, color: col(1), width: 2 },
        ...(hasBm ? [{ name: bmName, values: g.benchmark, color: col(8), width: 1.5 }] : []),
        ...(hasEw ? [{ name: "Equal-weight universe", values: g.bench_ew, color: col(2), width: 1.5 }] : []),
        ...(g.strategy_2x_cost ? [{ name: "Double cost", values: g.strategy_2x_cost, color: col(1), width: 1.25, dash: "4 4" }] : []),
      ],
    });
    const w = t.windows || {};
    $("#ov-gnote").textContent = w.oos
      ? `Shaded: ${info.in_sample ? "in sample" : "out of sample"} ${yr(w.oos[0])} to ${yr(w.oos[1])}${w.holdout ? `, holdout ${yr(w.holdout[0])} to ${yr(w.holdout[1])}` : ""}.${hasBm ? "" : " No benchmark line: its prices are not in this build."}`
      : "No days are flagged as out of sample in this record, so every figure covers the whole file.";
  }
  const dd = t.curves?.drawdown;
  if (!c.dates?.length || !dd?.strategy) $("#ov-dd").innerHTML = none(held ? "No drawdown curve: no daily file is published for this record." : "No drawdown curve in this record.");
  else lineChart($("#ov-dd"), { dates: c.dates, fill: true, yFormat: (v) => fPct(v, 0), series: [
    { name: "Strategy", values: dd.strategy, color: col(1), area: true, width: 1.5 },
    ...(dd.benchmark ? [{ name: bmName, values: dd.benchmark, color: col(8), width: 1.25 }] : []),
  ] });
  const cy = t.tables?.calendar_years || [];
  if (!cy.length) $("#ov-years").innerHTML = none("No calendar-year table in this record.");
  else {
    const anyBm = cy.some((r) => isNum(r.benchmark));
    barChart($("#ov-years"), {
      cats: cy.map((r) => String(r.year)), catLabel: (i) => String(cy[i].year).slice(2), fill: true, yFormat: (v) => fPct(v, 0),
      tipTitle: (i) => `${cy[i].year}${cy[i].partial ? " (partial year)" : ""}`,
      dim: new Set(cy.map((r, i) => (r.partial ? i : -1)).filter((i) => i >= 0)),
      tipExtra: (i) => (isNum(cy[i].excess_vs_benchmark) ? `<div class="t-row"><span>Excess</span><b class="num">${fSgnPct(cy[i].excess_vs_benchmark)}</b></div>` : ""),
      series: [{ name: "Strategy", values: cy.map((r) => r.strategy), color: col(1) }, ...(anyBm ? [{ name: bmName, values: cy.map((r) => r.benchmark), color: col(8) }] : [])],
    });
    const beat = cy.filter((r) => isNum(r.excess_vs_benchmark));
    if (beat.length) $("#ov-ymeta").textContent = `${beat.filter((r) => r.excess_vs_benchmark > 0).length} of ${beat.length} years ahead of ${bmName}`;
  }
  // stats table
  const s = P.strategy, b = P.benchmark, e = P.bench_ew;
  if (!s) { $("#ov-stats").innerHTML = none("This period has fewer than 20 days."); return; }
  const rows = STAT_ROWS.filter(([, k]) => [s, b, e].some((o) => o && isNum(o[k]))).map(([label, k, f, tip]) => ({
    cells: [label, f(s[k]), b ? f(b[k]) : "–", ...(e ? [f(e[k])] : [])], info: tip ? esc(tip) : null,
  }));
  $("#ov-stats").innerHTML = table({ head: ["", "Strategy", esc(bmName), ...(e ? ["Equal-weight universe"] : [])], rows, cls: "cmp" });
}

// ------------------------------------------------------------------ returns
function returns(root, t, { bmName }) {
  const grid = t.tables?.monthly_grid, cy = t.tables?.calendar_years || [], c = t.curves || {};
  const held = !!t.daily_withheld;
  const hist = t.tables?.monthly_histogram;
  const roll = [["ret", "Return", c.rolling_return_12m, (v) => fPct(v, 0)], ["sh", "Sharpe, total return", c.rolling_sharpe_12m, (v) => fNum(v, 1)], ["ex", "Excess", c.rolling_excess_return_12m ? { strategy: c.rolling_excess_return_12m } : null, (v) => fSgnPct(v, 0)]].filter((r) => r[2] && r[2].strategy);
  root.innerHTML = `
    ${card("Monthly returns", grid?.years?.length ? `<div class="scroll-x hmw" id="rt-heat"></div><div class="readout" id="rt-read" aria-live="polite">Tap a month for its return.</div>` : none(held ? NO_CURVE : "No monthly table in this record."), { meta: "% per month", info: "Each cell is one calendar month, compounded from the daily returns; the last column is the whole year. Green is a gain, red a loss, the deeper the colour the bigger the move. Tap a cell for its value." })}
    <div class="split mt ts-pair rt-pair">
      ${card("Calendar years", cy.length ? `<div id="rt-years"></div>` : none("No calendar-year table in this record."), { meta: `${cy.length} years`, info: cy.length ? "Returns compound the daily figures." : "" })}
      ${card("Rolling 12 months", roll.length ? `<div class="tabs sm" id="rt-roll-sel">${roll.map(([k, l], i) => `<button data-k="${k}" class="${i ? "" : "on"}">${l}</button>`).join("")}</div><div id="rt-roll"></div>` : none(held ? "No rolling figures: no daily file is published for this record." : "The record is too short for a 12-month window."), { cls: "fillcard", meta: "trailing 252 days", info: "Return, total-return Sharpe or excess return over the benchmark measured over the trailing twelve months, so you can see whether the edge is steady or came in one stretch. The first year of the file has no value." })}
    </div>
    ${card("Distribution of monthly returns", hist?.bins?.length ? `<div id="rt-hist"></div>` : none(held ? "No histogram: no daily file is published for this record." : "No histogram in this record."), { meta: "number of months", info: "How many months fell in each return band. A strategy whose bars sit to the right of the benchmark's, or with a thinner left tail, has smaller bad months." , cls: "mt" })}`;
  if (grid?.years?.length) {
    const yrs = grid.years.map((y, i) => i).reverse();
    const all = grid.returns.flat().filter(isNum).map(Math.abs).sort((a, b) => a - b);
    const scale = Math.max(0.02, all[Math.floor(all.length * 0.9)] || 0.05);
    $("#rt-heat").innerHTML = heatTable({
      rows: yrs.map((i) => String(grid.years[i])), cols: grid.months || MONTHS, values: yrs.map((i) => grid.returns[i]),
      fmt: (v) => fNum(v * 100, 1), color: (v) => heatStyle(v, scale), cls: "mh",
      totals: yrs.map((i) => ({ text: fNum(grid.year_total[i] * 100, 1), style: heatStyle(grid.year_total[i], scale * 2.5) })), totalHead: "Year",
    });
    bindHeat($("#rt-heat"), (r, cc) => { const i = yrs[r]; $("#rt-read").innerHTML = `<b>${(grid.months || MONTHS)[cc]} ${grid.years[i]}</b>: <span class="n ${dir(grid.returns[i][cc])}">${fSgnPct(grid.returns[i][cc])}</span>`; });
  }
  if (cy.length) {
    const anyBm = cy.some((r) => isNum(r.benchmark)), anyEw = cy.some((r) => isNum(r.bench_ew)), top = cy.slice().reverse();
    $("#rt-years").insertAdjacentHTML("beforeend", table({
      head: ["Year", "Strategy", ...(anyBm ? [esc(bmName)] : []), ...(anyEw ? ["Equal-weight"] : []), ...(anyBm ? ["Excess"] : [])],
      rows: top.map((r, i) => ({ cls: capCls(i, 10), grp: "yrs", cells: [`${r.year}${r.partial ? "*" : ""}`, `<span class="${dir(r.strategy)}">${fPct(r.strategy)}</span>`, ...(anyBm ? [fPct(r.benchmark)] : []), ...(anyEw ? [fPct(r.bench_ew)] : []), ...(anyBm ? [`<span class="${dir(r.excess_vs_benchmark)}">${fSgnPct(r.excess_vs_benchmark)}</span>`] : [])] })),
    }));
    $("#rt-years").insertAdjacentHTML("beforeend", `<div class="more-wrap">${more("yrs", cy.length, 10)}</div>${cy.some((r) => r.partial) ? `<p class="foot-note">* partial year</p>` : ""}`);
  }
  if (roll.length) {
    const draw = (k) => {
      const [, , d, f] = roll.find((r) => r[0] === k);
      lineChart($("#rt-roll"), { dates: c.dates, fill: true, zeroLine: true, yFormat: f, series: [
        { name: "Strategy", values: d.strategy, color: col(1), width: 1.75 },
        ...(d.benchmark ? [{ name: bmName, values: d.benchmark, color: col(8), width: 1.25 }] : []),
      ] });
    };
    draw(roll[0][0]);
    $("#rt-roll-sel").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-k]");
      if (!b) return;
      $$("#rt-roll-sel button").forEach((x) => x.classList.toggle("on", x === b));
      draw(b.dataset.k);
    });
  }
  if (hist?.bins?.length) {
    const bw = hist.bin_width || 0.01, d = bw < 0.01 ? 1 : 0, bins = hist.bins;
    const anyBm = bins.some((b) => isNum(b.benchmark_count));
    barChart($("#rt-hist"), {
      cats: bins.map((b) => fPct(b.bin_lo, d)), height: 240, yFormat: (v) => String(Math.round(v)),
      tipTitle: (i) => `${fPct(bins[i].bin_lo, d)} to ${fPct(bins[i].bin_hi, d)}`,
      series: [{ name: "Strategy", values: bins.map((b) => b.strategy_count), color: col(1) }, ...(anyBm ? [{ name: bmName, values: bins.map((b) => b.benchmark_count), color: col(8) }] : [])],
    });
  }
}

// ------------------------------------------------------------------ risk
function risk(root, t, { P, pk, bmName, info }) {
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
  root.innerHTML = `
    ${card("Deepest drawdowns", dds.length ? table({
      head: ["Depth", "Peak", "Trough", "Recovered", "Length", "To trough", "To recover"],
      rows: dds.map((d) => ({ cells: [`<span class="down">${fPct(d.depth)}</span>`, dLong(d.start), dLong(d.trough), d.recovered ? dLong(d.recovery) : `<span class="hot">not yet</span>`, dur(d.length_days), dur(d.days_to_trough), d.recovered ? dur(d.days_to_recover) : "–"] })),
    }) : none("No drawdown table in this record."), { meta: `${dds.length} deepest`, info: "The five worst episodes from a peak to the trough and back to the old high, over the whole file. Length runs from the peak to the recovery, or to the last date when it has not recovered." })}
    <div class="mt">${card("Regimes", rg ? `<div class="tabs sm" id="rk-sel"><button data-k="direction" class="on">Market up or down</button><button data-k="volatility">Calm or stormy</button><button data-k="stress">Stress periods</button></div><div id="rk-body"></div>` : none(`Regimes need benchmark prices and at least 60 days in the headline period. ${t.benchmark?.available === false ? esc(t.benchmark.reason || "") : ""}`), { meta: "headline period", info: "How the strategy behaved when the market was in a particular state, on the headline period whatever period is selected above. A strategy that only works when the market rises is a market bet, not an edge.<p id='rk-note'></p>" })}</div>
    <div class="mt">${card("Tail risk and market sensitivity", `<div id="rk-figs"></div>`, { meta: P.label || "", info: "Figures for the period chosen at the top. Tap an (i) for what each one means." })}</div>`;
  $("#rk-figs").innerHTML = figStrip("kf-risk", figs, "k4");
  if (!rg) return;
  const view = (k) => {
    const box = $("#rk-body"), note = (text) => { $("#rk-note").textContent = text; };
    note("");
    if (k === "stress") {
      if (t.daily_withheld) { box.innerHTML = none("No stress windows: no daily file is published for this record."); return; }
      const st = rg.stress || [];
      const cov = st.filter((x) => x.covered);
      const max = Math.max(0.05, ...cov.flatMap((x) => [Math.abs(x.strategy_return ?? 0), Math.abs(x.benchmark_return ?? 0)]));
      box.innerHTML = table({
        head: ["Window", "Strategy", esc(bmName), "Strategy worst dip", `${esc(bmName)} worst dip`, ""],
        rows: st.map((x) => x.covered
          ? { cells: [`${esc(x.window)}<small class="sub2">${dShort(x.start)} ${yr(x.start)} to ${dShort(x.end)} ${yr(x.end)}</small>`, `<span class="${dir(x.strategy_return)}">${fSgnPct(x.strategy_return)}</span>`, `<span class="${dir(x.benchmark_return)}">${fSgnPct(x.benchmark_return)}</span>`, fPct(x.strategy_max_drawdown), fPct(x.benchmark_max_drawdown), pairBars(x.strategy_return, x.benchmark_return, max)] }
          : { cls: "dimrow", cells: [`${esc(x.window)}<small class="sub2">${dShort(x.start)} ${yr(x.start)} to ${dShort(x.end)} ${yr(x.end)}</small>`, `<span class="mu nocover">not covered by this record's period</span>`, "", "", "", ""] }),
        cls: "regime",
      });
      if (!cov.length) note("None of the named stress windows lies inside the headline period of this record.");
      return;
    }
    const rows = rg[k] || [];
    const max = Math.max(0.05, ...rows.flatMap((x) => [Math.abs(x.strategy_ann_return ?? 0), Math.abs(x.benchmark_ann_return ?? 0)]));
    box.innerHTML = table({
      head: ["", "Months", "Strategy, a year", `${esc(bmName)}, a year`, "Hit rate", ""],
      rows: rows.map((x) => ({ cells: [esc(x.regime), String(x.n_months), `<span class="${dir(x.strategy_ann_return)}">${fSgnPct(x.strategy_ann_return)}</span>`, `<span class="${dir(x.benchmark_ann_return)}">${fSgnPct(x.benchmark_ann_return)}</span>`, `${fPct(x.strategy_hit_rate, 0)} <span class="mu">/ ${fPct(x.benchmark_hit_rate, 0)}</span>`, pairBars(x.strategy_ann_return, x.benchmark_ann_return, max)] })),
      cls: "regime",
    });
    note(`Annual returns compound the monthly ones. Hit rate: share of months above zero, strategy / benchmark.${k === "volatility" && isNum(rg.volatility_median_ann) ? ` The split is the median benchmark volatility, ${fPct(rg.volatility_median_ann, 0)} a year.` : ""} Bars: strategy (blue) and benchmark (grey) on one scale.`);
  };
  view("direction");
  $("#rk-sel").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    $$("#rk-sel button").forEach((x) => x.classList.toggle("on", x === b));
    view(b.dataset.k);
  });
}

// ------------------------------------------------------------------ robustness
function robustness(root, t, { bmName }) {
  const f = t.folds, sn = t.sensitivity, co = t.costs;
  const cost = isExcess(t.info) ? "Sharpe above T-bill" : "Sharpe, total return";
  root.innerHTML = `
    ${f?.folds?.length ? card("Walk-forward folds", `<div id="rb-folds"></div>`, { meta: `${f.n_folds} folds`, info: "Walk-forward testing: for each test year the settings are chosen using only the years before it, then used on the test year, which that choice has not seen. Each row is one fold: the chosen settings (highlighted where they changed from the year before) and the metric on the training years against the test year. A big gap between the two bars is the signature of overfitting.<p id='rb-fold-sum'></p>" }) : ""}
    ${sn ? `<div class="mt">${card("Parameter sensitivity", `<div id="rb-sens"></div>`, { meta: sn.metric ? `in-sample ${esc(METRIC[sn.metric] ? sn.metric : sn.metric)}` : "", info: `Each cell is the average in-sample result for one pair of parameter values (other parameters averaged); the outlined cell is the setting that was chosen. A broad region of similar colour (a plateau) means the result does not hinge on exact values; one bright cell in a dull field means a lucky pick.<div id="rb-sens-note"></div>${sn.note ? `<p>${esc(sn.note)}</p>` : ""}` })}</div>` : ""}
    <div class="mt">${card("Choice years vs later years", `<div id="rb-scatter"></div>`, { meta: "every trial", info: "Each point is one variant that was tried: its result on the years used to choose settings (across) against its result on later years (up). On the dashed diagonal the two agree. Points below it did worse later: the shortfall is the overfitting gap. If most sit well below, the ranking on the choice years was mostly noise.<p id='rb-sc-note'></p>" })}</div>
    <div class="mt">${card("Trading costs", `<div id="rb-costs"></div>`, { meta: co?.x_label || "", info: "The result measured at several levels of trading cost. The break-even is the cost at which the result falls to zero: the further it is above the real cost, the more room there is for slippage you did not model.<p id='rb-cn'></p>" })}</div>
    <div class="mt">${dsrCard(t)}</div>`;
  if (f?.folds?.length) foldsView(t);
  if (sn) sensView(t);
  scatterView(t, bmName);
  costView(t, cost);
}

function foldsView(t) {
  const f = t.folds, fs = f.folds, metric = fs.find((x) => x.metric)?.metric || t.sensitivity?.metric || "sharpe";
  const vals = fs.flatMap((x) => [x.train_metric, x.test_metric]).filter(isNum);
  const lo = Math.min(0, ...vals), hi = Math.max(0.001, ...vals), z = (-lo / (hi - lo)) * 100;
  const bar = (v, k) => {
    if (!isNum(v)) return `<span class="fbar"><span class="mu">–</span></span>`;
    const w = (Math.abs(v) / (hi - lo)) * 100;
    return `<span class="fbar ${k}"><span class="ftr" style="--z:${z.toFixed(2)}%"><i style="${v < 0 ? `right:${(100 - z).toFixed(2)}%` : `left:${z.toFixed(2)}%`};width:${w.toFixed(2)}%"></i></span><b class="n">${fNum(v, 2)}</b></span>`;
  };
  $("#rb-fold-sum").textContent = `${esc0(metric)}: the test years average ${fNum(f.mean_test_metric)} against ${fNum(f.mean_train_metric)} in training; ${fPct(f.share_positive_test, 0)} of the test years are positive; the chosen settings changed ${f.n_param_changes ?? "–"} times.`;
  const rowsHtml = fs.map((x, i) => {
    const prev = fs[i - 1]?.params, ts = x.test || [], y0 = yr(ts[0]), y1 = yr(ts[1]);
    const chips = Object.entries(x.params || {}).map(([k, v]) => `<span class="pc ${prev && prev[k] !== v ? "best" : ""}"><em>${esc(k.replace(/_/g, " "))}</em>${esc(pv(v))}</span>`).join("");
    return `<div class="fold ${capCls(i, 10, 5)}" data-grp="folds">
      <div class="fd"><b class="n">${y0 === y1 ? y0 : `${y0}–${y1}`}</b>${x.holdout ? `<span class="tagb">holdout</span>` : ""}<small class="mu">train ${yr(x.train?.[0])}–${yr(x.train?.[1])}</small></div>
      <div class="fp pchips">${chips || `<span class="mu">no parameters</span>`}</div>
      <div class="fb">${bar(x.train_metric, "tr")}${bar(x.test_metric, "te")}</div></div>`;
  }).join("");
  $("#rb-folds").innerHTML = `<div class="fold-head"><span>Test year</span><span>Chosen settings <em class="mu">(changed ones highlighted)</em></span><span class="fkey"><i class="tr"></i>training <i class="te"></i>test</span></div>${rowsHtml}<div class="more-wrap">${more("folds", fs.length, 10, { phone: 5 })}</div>`;
}
const esc0 = (s) => esc(String(s).replace(/_/g, " "));

function sensView(t) {
  const sn = t.sensitivity, box = $("#rb-sens");
  const varying = Object.entries(sn.axes || {}).filter(([, v]) => v.length >= 2).map(([k]) => k);
  const sum = sn.is_summary;
  const summ = sum ? `<p>The chosen setting scored ${fNum(sum.chosen)} in-sample, at the ${fPct(sum.chosen_percentile, 0)} point of ${thousands(sn.n_rows)} parameter sets (lowest ${fNum(sum.min)}, median ${fNum(sum.median)}, highest ${fNum(sum.max)}); ${fPct(sum.share_positive, 0)} of them are positive. ${sum.chosen_percentile >= 0.95 && sum.median < 0.6 * sum.chosen ? "It sits at the top of a field that is mostly weaker: a sign of a picked peak." : sum.median >= 0.7 * sum.chosen ? "Most neighbouring settings do nearly as well: a plateau, not a spike." : ""}</p>` : "";
  $("#rb-sens-note").innerHTML = summ;
  if (!varying.length) { box.innerHTML = `${none("Only one parameter setting was evaluated, so there is nothing to compare.")}`; return; }
  if (varying.length === 1 || !(sn.grids || []).length) {
    const ax = varying[0], vals = sn.axes[ax];
    const m = vals.map((v) => { const xs = (sn.rows || []).filter((r) => r.params?.[ax] === v && isNum(r.is)).map((r) => r.is); return xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null; });
    box.innerHTML = `<div id="rb-sens-bar"></div>`;
    $("#rb-sens-note").insertAdjacentHTML("beforeend", `<p>Only <b>${esc0(ax)}</b> varies; mean in-sample result for each value.</p>`);
    barChart($("#rb-sens-bar"), { cats: vals.map(pv), height: 200, yFormat: (v) => fNum(v, 2), series: [{ name: "In-sample", values: m, color: col(1) }] });
    return;
  }
  const pairs = sn.grids;
  const first = pairs[0];
  let xa = first.x_axis, ya = first.y_axis;
  box.innerHTML = `<div class="sens-tools"><label class="selw"><span class="mu">Across</span><select id="sx">${varying.map((a) => `<option value="${esc(a)}" ${a === xa ? "selected" : ""}>${esc0(a)}</option>`).join("")}</select></label><label class="selw"><span class="mu">Down</span><select id="sy">${varying.map((a) => `<option value="${esc(a)}" ${a === ya ? "selected" : ""}>${esc0(a)}</option>`).join("")}</select></label></div><div class="scroll-x hmw" id="sens-grid"></div><div class="readout" id="sens-read" aria-live="polite"></div>`;
  const draw = () => {
    const g = pairs.find((q) => (q.x_axis === xa && q.y_axis === ya) || (q.x_axis === ya && q.y_axis === xa));
    const el = $("#sens-grid");
    if (xa === ya || !g) { el.innerHTML = none(xa === ya ? "Choose two different parameters." : "This pair of parameters was not varied together."); $("#sens-read").textContent = ""; return; }
    const flip = g.x_axis !== xa;
    const xv = flip ? g.y_values : g.x_values, yv = flip ? g.x_values : g.y_values;
    const m = flip ? g.x_values.map((_, j) => g.y_values.map((__, i) => g.is_mean[i][j])) : g.is_mean;
    const cx = flip ? g.chosen_y_index : g.chosen_x_index, cy = flip ? g.chosen_x_index : g.chosen_y_index;
    const flat = m.flat().filter(isNum), scale = Math.max(0.01, ...flat.map(Math.abs));
    el.innerHTML = heatTable({ rows: yv.map((v) => esc(pv(v))), cols: xv.map((v) => esc(pv(v))), values: m, fmt: (v) => fNum(v, 2), color: (v) => heatStyle(v, scale), mark: isNum(cx) && isNum(cy) ? [cy, cx] : null, cls: "sg", corner: `${esc0(ya)} ↓ / ${esc0(xa)} →` });
    $("#sens-read").innerHTML = `Outlined cell: the chosen setting${isNum(cx) ? "" : " (not on these axes)"}. Tap a cell for its value.`;
    bindHeat(el, (r, c2) => { $("#sens-read").innerHTML = `${esc0(ya)} <b>${esc(pv(yv[r]))}</b>, ${esc0(xa)} <b>${esc(pv(xv[c2]))}</b>: in-sample <span class="n">${fNum(m[r][c2])}</span> (other parameters averaged)`; });
  };
  draw();
  $("#sx").onchange = (e) => { xa = e.target.value; draw(); };
  $("#sy").onchange = (e) => { ya = e.target.value; draw(); };
}

function scatterView(t) {
  const sn = t.sensitivity, f = t.folds, box = $("#rb-scatter");
  const chosen = sn?.chosen;
  let pts = (sn?.is_vs_oos_points || []).map((p) => ({ x: p.is, y: p.oos, params: p.params, label: "" }));
  let basis = "parameter sets";
  if (!pts.length && f?.points?.length) { pts = f.points.filter((p) => isNum(p.train_metric) && isNum(p.test_metric)).map((p) => ({ x: p.train_metric, y: p.test_metric, params: p.params, label: yr(p.test_start) })); basis = "walk-forward folds"; }
  pts = pts.filter((p) => isNum(p.x) && isNum(p.y));
  if (!pts.length) {
    const sum = sn?.is_summary;
    box.innerHTML = none(`Later-year results per trial were not recorded${sum ? `; the in-sample results range from ${fNum(sum.min)} to ${fNum(sum.max)} (median ${fNum(sum.median)})` : ""}.`);
    return;
  }
  const metric = sn?.metric || f?.folds?.[0]?.metric || "sharpe";
  const points = pts.map((p) => {
    const ch = chosen && samep(p.params, chosen);
    return { x: p.x, y: p.y, label: ch ? "chosen" : p.label, color: ch ? cssVar("--note") : cssVar("--mute"), accent: ch, r: ch ? 6.5 : 4.2, hollow: false,
      tip: `<div class="t-date">${ch ? "Chosen setting" : basis === "parameter sets" ? "Parameter set" : `Fold ${esc(p.label)}`}</div>${Object.entries(p.params || {}).map(([k, v]) => `<div class="t-row"><span>${esc0(k)}</span><b class="num">${esc(pv(v))}</b></div>`).join("")}<div class="t-row"><span>In-sample</span><b class="num">${fNum(p.x)}</b></div><div class="t-row"><span>Later years</span><b class="num">${fNum(p.y)}</b></div>` };
  });
  const mean = (k) => pts.reduce((a, p) => a + p[k], 0) / pts.length;
  const gap = mean("x") - mean("y"), ch = pts.find((p) => chosen && samep(p.params, chosen));
  box.innerHTML = `<div id="rb-sc"></div><p class="foot-note">${pts.length} ${basis}</p>`;
  $("#rb-sc-note").textContent = `${pts.length} ${basis}. On average the ${String(metric).replace(/_/g, " ")} on later years is ${fNum(Math.abs(gap))} ${gap >= 0 ? "below" : "above"} the in-sample one${ch ? `; the chosen setting scored ${fNum(ch.x)} in-sample and ${fNum(ch.y)} later` : ""}.`;
  xyChart($("#rb-sc"), { points, diag: true, diagLabel: "later = in-sample", height: 340, square: true, xFormat: (v) => fNum(v, 1), yFormat: (v) => fNum(v, 1), xLabel: `in-sample ${esc0(metric)} →`, yLabel: `later years ${esc0(metric)} ↑` });
}

function costView(t, sharpeLabel) {
  const co = t.costs, box = $("#rb-costs");
  if (!co?.levels?.length) { box.innerHTML = none("No cost scenarios were recorded for this strategy."); return; }
  const xk = co.x_key, unit = xk === "bps_per_side" ? " bp" : "×", mult = xk === "cost_mult";
  const lv = co.levels.filter((l) => isNum(l[xk]));
  let metric = "sharpe";
  box.innerHTML = `<div class="tabs sm" id="rb-cm"><button data-k="sharpe" class="on">${sharpeLabel}</button><button data-k="cagr">CAGR</button></div><div id="rb-cc"></div>`;
  const draw = () => {
    const be = co[`breakeven_${metric}`];
    const pts = lv.filter((l) => isNum(l[metric])).map((l) => ({ x: l[xk], y: l[metric], r: 4.5, color: col(1), label: "",
      tip: `<div class="t-date">${fNum(l[xk], mult ? 1 : 0)}${unit}${mult && l[xk] === 1 ? " (base cost)" : ""}</div><div class="t-row"><span>${sharpeLabel}</span><b class="num">${fNum(l.sharpe)}</b></div><div class="t-row"><span>CAGR</span><b class="num">${fPct(l.cagr)}</b></div>${l.note ? `<div class="t-row"><span>${esc(l.note)}</span></div>` : ""}` }));
    const vl = be && isNum(be.breakeven) ? [{ x: be.breakeven, label: `break-even ${fNum(be.breakeven, mult ? 1 : 0)}${unit}${be.extrapolated ? " (extrapolated)" : ""}`, color: cssVar("--note") }] : [];
    const lines = [{ pts: pts.map((p) => [p.x, p.y]).sort((a, b) => a[0] - b[0]), color: col(1), width: 2 }];
    if (be && be.extrapolated && isNum(be.breakeven) && pts.length) { const last = [...pts].sort((a, b) => b.x - a.x)[0]; lines.push({ pts: [[last.x, last.y], [be.breakeven, 0]], color: col(1), width: 1.5, dash: "4 4" }); }
    xyChart($("#rb-cc"), { points: pts, lines, vlines: vl, height: 300, labels: false, xFormat: (v) => `${+v.toFixed(1)}${unit}`, yFormat: metric === "sharpe" ? (v) => fNum(v, 2) : (v) => fPct(v, 0), xLabel: co.x_label ? `${esc0(co.x_label)} →` : "", yLabel: metric === "sharpe" ? `${sharpeLabel} ↑` : "CAGR ↑" });
    $("#rb-cn").textContent = be && isNum(be.breakeven)
      ? `The ${metric === "sharpe" ? sharpeLabel : "CAGR"} reaches zero at about ${fNum(be.breakeven, mult ? 1 : 0)}${unit}${be.extrapolated ? ", extrapolated from the last two measured levels, not measured" : ""}.`
      : be?.note ? `No break-even: ${be.note}.` : "";
  };
  draw();
  $("#rb-cm").addEventListener("click", (e) => { const b = e.target.closest("button[data-k]"); if (!b) return; $$("#rb-cm button").forEach((x) => x.classList.toggle("on", x === b)); metric = b.dataset.k; draw(); });
}

/** The figure and its bar on the card; how to read it is in the (i). */
function dsrCard(t) {
  const i = t.info || {}, d = i.deflated_sharpe, n = i.n_trials, nt = t.sensitivity?.n_trials_total;
  const pos = isNum(d) ? Math.max(0, Math.min(100, d * 100)) : null;
  const two = isNum(i.deflated_sharpe_trial_spread) && isNum(i.deflated_sharpe_null_variance);
  const how = `<p>Every variant that is tried is another chance for luck: try 100 settings of a strategy with no edge and the best of them still looks good. This figure corrects for the number of variants tried (here ${isNum(n) ? `<b>${thousands(n)}</b>` : "an unrecorded number"}${isNum(nt) && nt !== n ? `, ${thousands(nt)} in the parameter search` : ""}) and for how short and fat-tailed the history is. ${DSR_EXPLAIN} A test pass needs 0.95 or more.${isNum(i.alpha_t) && i.alpha_t < 2 ? ` Here the return beyond the market is not significant (t = ${fNum(i.alpha_t, 1)}), so the figure is not highlighted.` : ""}</p>${two ? `<p>Two readings are computed: ${fNum(i.deflated_sharpe_trial_spread)} with the spread of the tried settings' results, ${fNum(i.deflated_sharpe_null_variance)} with the spread that luck alone would give. The lower one is shown.</p>` : i.deflated_sharpe_basis ? `<p>Spread assumed between trials: ${esc(i.deflated_sharpe_basis)}.</p>` : ""}`;
  return card("Deflated Sharpe and the number of trials", `
    <div class="dsr">
      <div class="dsr-fig"><span class="n big ${dsrHot(i) ? "hot" : ""}">${d == null ? "–" : d < 0.005 ? "&lt;0.01" : fNum(d)}</span><span class="mu">deflated Sharpe</span></div>
      ${pos != null ? `<div class="dsr-bar" role="img" aria-label="Deflated Sharpe ${fNum(d)} against the 0.95 threshold"><i style="width:${pos}%"></i><b style="left:95%"></b></div><div class="dsr-ends"><span>0</span><span style="margin-left:auto;margin-right:5%">0.95</span><span>1</span></div>` : ""}
    </div>`, { meta: isNum(n) ? `${thousands(n)} variants tried` : "variants not recorded", info: how });
}

// ------------------------------------------------------------------ trades
function trades(root, t) {
  const x = t.trades, basisR = x.basis === "r_multiple";
  const f = (v) => (basisR ? (isNum(v) ? `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}R` : "–") : fSgnPct(v, 2));
  const items = [
    { k: "Trades", v: thousands(x.n_trades), s: isNum(x.trades_per_year) ? `${fNum(x.trades_per_year, 1)} a year` : "", info: `Round trips in the log${x.first_entry ? `, ${dLong(x.first_entry)} to ${dLong(x.last_exit)}` : ""}.` },
    { k: "Win rate", v: fPct(x.win_rate, 0), s: isNum(x.median_trade) ? `median trade ${f(x.median_trade)}` : "", info: "Share of trades that made money. A low win rate is fine if the winners are big enough (see payoff)." },
    { k: "Average win", v: f(x.avg_win), klass: "up", s: isNum(x.best_trade) ? `best ${f(x.best_trade)}` : "", info: "Average result of the winning trades." },
    { k: "Average loss", v: f(x.avg_loss), klass: "down", s: isNum(x.worst_trade) ? `worst ${f(x.worst_trade)}` : "", info: "Average result of the losing trades." },
    { k: "Payoff ratio", v: fNum(x.payoff_ratio), s: "average win ÷ average loss", info: "How much bigger the average win is than the average loss. With a payoff of 2 you only need to be right a third of the time to break even." },
    { k: "Expectancy", v: f(x.expectancy), klass: dir(x.expectancy), s: "average per trade", info: "The average result of a trade, winners and losers together: win rate × average win + loss rate × average loss. Positive means the trades earn money on average." },
    { k: "Hold, winners", v: isNum(x.avg_holding_days_winners) ? `${fNum(x.avg_holding_days_winners, 1)} d` : "–", s: "average holding time", info: "How long winning trades were held on average." },
    { k: "Hold, losers", v: isNum(x.avg_holding_days_losers) ? `${fNum(x.avg_holding_days_losers, 1)} d` : "–", s: "average holding time", info: "How long losing trades were held. Cutting losers faster than winners is the usual shape of a trend or breakout strategy." },
  ];
  const rm = x.r_multiple, ex = x.exit_reasons || [], rec = x.recent || [];
  root.innerHTML = `
    ${x.scope_note ? `<div class="note" style="margin-bottom:16px">${clamp(esc(x.scope_note), { lines: 2 })}</div>` : ""}
    ${card("Trade statistics", `<div id="tr-figs"></div>`, { meta: `${thousands(x.n_trades)} trades`, info: esc(x.basis_note || (basisR ? "Results in units of initial risk (R)." : "Results are each trade's net return.")) })}
    <div class="split mt ts-pair">
      ${card(basisR ? "Result in R" : "Result per trade", rm?.bins?.length ? `<div id="tr-hist"></div>` : none(basisR ? "No R-multiples recorded." : "The strategy has no stops, so results are not measured in units of risk (R)."), { cls: "fillcard", meta: "number of trades", info: "R is the initial risk of a trade (the distance to its stop). A +2R trade made twice what it risked; −1R is a full stop-out. The bars show how the trades fall, with the tails collected in the end bars.<p id='tr-hnote'></p>" })}
      ${card("How trades ended", ex.length ? `<div class="exits">${ex.map((e) => `<div class="exit"><div class="ex-h"><b>${esc0(e.exit_reason)}</b><span class="n mu">${thousands(e.count)} · ${fPct(e.share, 0)}</span></div><span class="bartrack"><i style="left:0;width:${Math.max(1, e.share * 100)}%;background:var(--mute)"></i></span><div class="ex-s mu">average ${f(e.avg_result)} · ${fPct(e.win_rate, 0)} won</div></div>`).join("")}</div>` : none("No exit reasons recorded."), { cls: "fillcard", meta: "share of trades" })}
    </div>
    ${card("Recent trades", rec.length ? table({
      head: ["Exit", "Symbol", "Side", "Days", "Result", "Exit reason"],
      align: ["l", "l", "l", "r", "r", "l"],
      rows: rec.map((r, i) => ({ cls: capCls(i, 10, 8), grp: "trd", cells: [dShort(r.exit_date) + `<small class="sub2">${yr(r.exit_date)}</small>`, `<b>${esc(r.symbol ?? "–")}</b>`, r.side === "short" ? `<span class="down">short</span>` : `long`, isNum(r.days) ? String(r.days) : "–", `<span class="${dir(basisR ? r.r_multiple : r.ret)}">${f(basisR ? r.r_multiple : r.ret)}</span>`, esc0(r.exit_reason ?? "–")] })),
    }) + `<div class="more-wrap">${more("trd", rec.length, 10, { phone: 8 })}</div>` : none("No trades in the log."), { meta: `latest ${rec.length}`, cls: "mt" })}`;
  $("#tr-figs").innerHTML = figStrip("kf-tr", items, "k4");
  if (rm?.bins?.length) {
    barChart($("#tr-hist"), {
      cats: rm.bins.map((b) => `${b.bin_lo}`), catLabel: (i) => (rm.bins[i].bin_lo % 1 === 0 ? `${rm.bins[i].bin_lo}` : ""), fill: true, yFormat: (v) => String(Math.round(v)),
      tipTitle: (i) => `${rm.bins[i].bin_lo}R to ${rm.bins[i].bin_hi}R`,
      series: [{ name: "Trades", color: col(1), values: rm.bins.map((b) => b.count), colorFn: (v, i) => (rm.bins[i].bin_hi <= 0 ? cssVar("--down") : cssVar("--up")) }],
    });
    $("#tr-hnote").textContent = `${fPct(rm.share_at_least_1r, 0)} of trades made at least +1R, ${fPct(rm.share_at_least_3r, 0)} at least +3R. Median ${f(rm.median)}, middle 80% from ${f(rm.p10)} to ${f(rm.p90)}.${rm.bins_note ? ` ${rm.bins_note}.` : ""}`;
  }
}

// ------------------------------------------------------------------ history
function historyTab(root, t) {
  const runs = t.runs || [], log = (t.history || []).slice().reverse(), info = t.info || {};
  const metricOf = (r) => r.metric || info.metric;
  const fig = (v, m) => (m === "information_ratio" ? fSg(v) : fNum(v));
  const basis = (r) => (metricOf(r) === "information_ratio" ? "information ratio" : sharpeName(r.sharpe_basis === "excess"));
  const timing = (r) => (!isNum(r.lag) ? "timing not recorded" : r.lag === 0 ? "same-day fill" : `lag ${r.lag}`);
  const first = runs[0], last = runs.at(-1);
  const alike = runs.every((r) => metricOf(r) === metricOf(last) && r.sharpe_basis === last.sharpe_basis && r.lag === last.lag && !r.correction);
  const sentence = runs.length > 1
    ? alike && isNum(first?.point) && isNum(last?.point)
      ? `The ${basis(last)} moved from ${fig(first.point, metricOf(first))} in the first run (${dLong(first.run_date)}) to ${fig(last.point, metricOf(last))} in the latest (${dLong(last.run_date)}).`
      : "The latest run replaces the earlier ones, which are marked superseded. Where the timing or the way of measuring changed, the figures cannot be compared."
    : `Recorded once so far, on ${dLong(first?.run_date || info.run_date)}. This page shows how the result changes as the research continues: new runs, new variants, new data.`;
  const lo = Math.min(0, ...runs.map((r) => (isNum(r.lo) ? r.lo : r.point))), hi = Math.max(0, ...runs.map((r) => (isNum(r.hi) ? r.hi : r.point)));
  const pad = (hi - lo) * 0.08 || 0.2;
  const runRow = (r) => `<div class="run ${r.is_latest ? "" : "old"}"><span class="run-d n">${dLong(r.run_date)}<small class="mu">${esc(r.run || "")}</small></span><span class="run-g">${dotRange({ point: r.point, lo: r.lo, hi: r.hi }, lo - pad, hi + pad)}</span><span class="run-f n">${fig(r.point, metricOf(r))}<small class="mu">${isNum(r.lo) ? `${fig(r.lo, metricOf(r))} to ${fig(r.hi, metricOf(r))}` : ""}</small></span><span class="run-v">${r.is_latest ? `${pill(r.verdict)}<span class="tagb">latest</span>` : `<span class="tagb">superseded</span><span class="mu">was: ${esc(VLABEL[r.verdict] || r.verdict)}</span>`}</span><div class="run-n">${clamp(`${esc(cap(basis(r)))}, ${timing(r)}.${r.correction ? ` ${esc(r.correction)}` : ""}`)}</div></div>`;
  // log entries from before a correction were measured differently: marked, and no arrow across that line
  const old = (h) => !!(info.correction && info.run_date && h.date < info.run_date);
  const entry = (h, i) => {
    const prev = log[i + 1], m = h.metric || info.metric;
    const arrow = prev && old(prev) === old(h);
    return `<div class="lg ${capCls(i, 10, 5)} ${old(h) ? "old" : ""}" data-grp="hlog"><span class="lg-d n mu">${dShort(h.date)}<small>${yr(h.date)}</small></span><div class="lg-b">${clamp(esc(h.note || "–"), { lines: 2, cls: "lg-note" })}</div><span class="lg-r"><span class="n">${arrow ? `${fig(prev.point, m)} → ${fig(h.point, m)}` : fig(h.point, m)}</span><small>${old(h) ? "superseded" : esc(VLABEL[h.verdict] || h.verdict)}</small></span></div>`;
  };
  root.innerHTML = `
    ${card("Runs", runs.length ? `<div class="runs">${runs.slice().reverse().map(runRow).join("")}</div>` : none("No runs recorded."), { meta: `${runs.length} ${runs.length === 1 ? "run" : "runs"}`, info: `Each run of the research on this strategy, newest first: the headline figure of that run (dot) with its 95% range (line) against zero, how it was measured and when it was traded. Only the latest run counts.${runs.length ? `<p>${esc(sentence)}</p>` : ""}` })}
    ${card("Research log", log.length ? `<div class="chgs">${log.map(entry).join("")}</div><div class="more-wrap">${more("hlog", log.length, 10, { phone: 5 })}</div>` : none("No log entries."), { meta: `${log.length} entries`, cls: "mt" })}`;
}

// ------------------------------------------------------------------ method
function method(root, t, { bmName, info, id }) {
  const m = t.meta || {}, bm = t.benchmark || {}, w = t.windows || {};
  const list = (a) => (Array.isArray(a) ? a.join(", ") : a);
  const note = NOTES[id];
  const cut = (v) => clamp(esc(v), { tag: "span" });
  const items = (a) => `<ul class="caveats">${a.map((x) => `<li>${cut(x)}</li>`).join("")}</ul>`;
  const open = matchMedia("(max-width: 760px)").matches ? "" : " open";
  const sec = (title, count, body) => `<details class="me-sec"${open}><summary><h2>${title}${count == null ? "" : ` <span class="me-n">· ${count}</span>`}</h2>${icon("chev-down", 16)}</summary><div class="me-b">${body}</div></details>`;
  const how = note ? sec("How it works", note.steps.length, `${clamp(esc(note.summary), { cls: "lede-s" })}${items(note.steps)}<dl class="kvl"><div><dt>Why it may work</dt><dd>${cut(note.why)}</dd></div><div><dt>Main risk</dt><dd>${cut(note.risks)}</dd></div></dl>`) : "";
  const kv = [
    ["Data source", m.data_source || info.source], ["Universe", info.universe || list(m.universe)], ["Result series", m.returns_source],
    ["Costs", m.cost_note], ["Idle cash", m.cash], ["Trade log", m.trades_scope || t.trades?.scope_note],
    ["Benchmark", `${bmName}${bm.source ? `, ${bm.source} prices` : ""}${bm.is_default ? ". The author named none, so SPY is assumed." : ""}`],
    [info.in_sample ? "In sample" : "Out of sample", w.headline_period ? `${dLong(w.headline_period[0])} to ${dLong(w.headline_period[1])}. ${info.in_sample ? "The rule was chosen on these very years." : "The headline counts the days flagged out of sample, holdout excluded; the holdout is shown separately."}` : "No days flagged: the whole file is the headline."],
    ["Holdout", w.holdout ? [`${dLong(w.holdout[0])} to ${dLong(w.holdout[1])}.`, t.periods?.holdout?.note ? `${cap(t.periods.holdout.note)}.` : ""].join(" ").trim() : null],
    ["Run", [dLong(m.run_date || (m.run_at ? m.run_at.slice(0, 10) : info.run_date)), m.git_sha || m.git_commit ? `commit ${String(m.git_sha || m.git_commit).slice(0, 8)}` : ""].filter(Boolean).join(", ")],
  ].filter(([, v]) => v);
  const cav = [...new Set([...(info.caveats || []), ...(m.known_biases || [])])];
  root.innerHTML = `<div class="me-acc">
    ${how}
    ${sec("How this was measured", kv.length, `<dl class="kvl">${kv.map(([k, v]) => `<div><dt>${k}</dt><dd>${cut(v)}</dd></div>`).join("")}</dl>`)}
    ${sec("Caveats and known biases", cav.length, cav.length ? items(cav) : none("None recorded."))}
    ${(t.data_notes || []).length ? sec("Data notes", t.data_notes.length, items(t.data_notes)) : ""}
    ${m.command ? sec("Reproduce", null, `<pre class="code" id="me-cmd">${esc(m.command)}</pre><button class="more-btn" id="me-copy">Copy command</button>`) : ""}
  </div>`;
  $("#me-copy")?.addEventListener("click", async (e) => { const ok = await copyText(m.command); e.target.textContent = ok ? "Copied" : "Select the command above to copy"; });
}
