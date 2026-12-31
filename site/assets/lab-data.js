// The research data and the rules that order and word it. Pure functions, no DOM.
import { getJSON } from "./util.js";
import {
  esc, isNum, fNum, fSg, fPct, dLong, thousands, checksOf, famLabel, uniLabel, shortName, isExcess, sharpeName,
  VORDER, VEXPLAIN, AUDIT, DSR_EXPLAIN,
} from "./lab-kit.js";

export { loadLab } from "./market-data.js";
export { shortName };

// ------------------------------------------------------------------ loading
const DATA = "data/";
const optional = (p, or = null) => getJSON(DATA + p).catch(() => or);
/** One record's tearsheet; rejects when it is not in this build. */
export const loadRecord = (id) => getJSON(`${DATA}lab/${id}.json`);
export const loadManifest = () => optional("manifest.json");
export const loadLive = (id) => optional(`strategies/${id}.json`);
export const loadRuns = () => optional("history.json", []);
export const loadChangelog = () => optional("changelog.json", []);

// ------------------------------------------------------------------ headline
export const tradable = (s) => s.tradable !== false;

/** Open records (not passed, not closed by the audit, tradable), fewest missed checks first; ties keep file order. */
export function closestOf(strats) {
  const open = strats.filter((s) => s.verdict !== "pass" && s.audit?.verdict !== "retire" && tradable(s));
  const same = open.filter(isExcess); // records measured the same way, where there are any
  return (same.length ? same : open).map((s) => ({ s, fails: checksOf(s).filter((c) => !c.ok), n: checksOf(s).length })).sort((a, b) => a.fails.length - b.fails.length);
}

/** Nothing is called proven: Passed means worth a live paper trade. `strats` without overlays. */
export function headlineOf(strats, nVar) {
  const n = strats.length, pass = strats.filter((s) => s.verdict === "pass").length;
  if (!n) return { h1: "No strategy has been tested on the large data set yet.", lede: "" };
  const h1 = pass === 0 ? `${n} strategies tested after costs, none has passed.` : `${n} strategies tested after costs, ${pass} passed.`;
  const best = closestOf(strats)[0];
  const parts = ["No strategy is proven."];
  if (best) parts.push(best.fails.length
    ? `Strongest not passed: ${shortName(best.s.name)}. ${best.fails.length} of ${best.n} checks of the proof fall short: ${best.fails.map((c) => c.text).join("; ")}.`
    : `Strongest not passed: ${shortName(best.s.name)}. ${best.s.verdict_text || ""}`);
  if (best?.s.not_passed) parts.push(`Why it did not pass: ${best.s.not_passed}`);
  if (nVar) parts.push(`${nVar} VIX overlay tests on existing strategies are listed separately.`);
  return { h1, lede: parts.join(" ") };
}

/** "Last run <date>" and the three facts in full (html strings). */
export function factsOf(lab) {
  const s = lab.strategies || [];
  const runs = s.map((x) => x.run_date).filter(Boolean).sort();
  const last = runs.at(-1) || (lab.log || []).map((l) => l.date).sort().at(-1) || "";
  const bms = [...new Set([...s.map((x) => x.benchmark_id), ...(lab.risk_return?.points || []).filter((p) => p.kind === "reference").map((p) => p.id)].filter(Boolean))];
  const once = lab.trials_counted_once;
  const facts = [isNum(once)
    ? `about <b>${thousands(Math.round(once / 10) * 10)}</b> settings tried, each research programme counted once`
    : `<b>${thousands(lab.total_trials)}</b> trials, summed over the records`];
  if (last) facts.push(`last research run <b>${dLong(last)}</b>`);
  if (bms.length) facts.push(`benchmarks <b>${bms.map(esc).join(", ")}</b>`);
  return { last, lastText: last ? `Last run ${dLong(last)}` : "About these results", facts };
}

// ------------------------------------------------------------------ leaderboard
/** Every record with its file position (the credibility order), family and universe labels. */
export const rowsOf = (lab) => (lab?.strategies || []).map((s, i) => ({ s, i, fam: famLabel(s.family), uni: uniLabel(s.universe) }));

export const COLS = [
  { key: "name", label: "Strategy", info: "The strategy, with its family and the universe it trades. Tap a row for its full tearsheet. A muted name is retired." },
  { key: "verdict", label: "Test result", info: `The pill is the test result, a fixed rule: ${Object.values(VEXPLAIN).join(" ")} The square tag under it is a separate judgment, the advice of the audit or of the lead (the tag says which): ${Object.entries(AUDIT).map(([k, v]) => `${k} = ${v}`).join("; ")}.` },
  { key: "point", label: "Result", span: 2, info: "The headline figure of each record, after costs, traded at prices that could be traded: the Sharpe ratio above the T-bill (return per unit of risk beyond cash), with the total-return Sharpe in small print under it, or the information ratio against the benchmark where marked IR. Records marked total have no figure above the T-bill. In sample means the settings were chosen on the very years shown. The dot is the result, the line its 95% range, the tick marks zero: if the line crosses it, luck explains the result as well as skill." },
  { key: "cagr", label: "CAGR", cls: "c-t", info: "Average yearly growth over the headline period, after costs." },
  { key: "excess", label: "Excess", cls: "c-t", info: "CAGR minus the benchmark's over the same days. Negative means simply holding the benchmark did better." },
  { key: "mdd", label: "Max DD", cls: "c-t", info: "Maximum drawdown: the worst fall from a peak to a trough in the headline period." },
  { key: "dbl", label: "At 2× cost", cls: "c-t c-d", info: "The headline figure if trading costs were twice as high. Still above zero means the result survives worse execution." },
  { key: "dsr", label: "Deflated", cls: "c-t c-d", info: `${DSR_EXPLAIN} It is highlighted only when the return beyond the market is also significant (t of 2 or more).` },
  { key: "trials", label: "Trials", cls: "c-w", info: "How many variants were looked at before this one was chosen. The more were tried, the easier it is to find a lucky one." },
  { key: "trend", label: "Growth", cls: "c-w", nosort: true, info: "Growth of 1 over the headline period, each on its own scale. Neutral colour: it shows the shape, not good or bad. No curve where a record publishes no daily file." },
  { key: "change", label: "Changed", cls: "c-w", info: "Date of the strategy's latest entry in the research log, or of its latest run." },
];
export const changed = (s) => [s.last_change?.date, s.run_date].filter(Boolean).sort().at(-1);
const figure = (k) => (r) => (tradable(r.s) ? r.s[k] : null);
const ACC = {
  cred: (r) => r.i, name: (r) => r.s.name.toLowerCase(), verdict: (r) => VORDER.indexOf(r.s.verdict) * 1000 + r.i, point: figure("point"),
  cagr: figure("oos_cagr"), excess: figure("oos_excess_cagr"), mdd: figure("oos_max_drawdown"), dbl: figure("double_cost"),
  dsr: figure("deflated_sharpe"), trials: (r) => r.s.n_trials, change: (r) => changed(r.s),
};
export const SORTS = [["cred", "Credibility"], ["point", "Result"], ["cagr", "CAGR"], ["excess", "Excess return"], ["mdd", "Max drawdown"], ["dsr", "Deflated Sharpe"], ["name", "Name"], ["change", "Latest change"]];
export const FIRST_DIR = { cred: 1, name: 1, verdict: 1 }; // everything else starts high to low
export const FIRST_ROWS = 10; // leaderboard rows before "Show all N"

/** A missing value goes last in both directions; ties keep the credibility order. */
export function sortRows(rows, sort = { key: "cred", dir: 1 }) {
  const { key, dir: d } = sort, f = ACC[key] || ACC.cred;
  return [...rows].sort((a, b) => {
    const x = f(a), y = f(b), nx = x == null || (typeof x === "number" && !Number.isFinite(x)), ny = y == null || (typeof y === "number" && !Number.isFinite(y));
    if (nx || ny) return nx === ny ? a.i - b.i : nx ? 1 : -1;
    return (x < y ? -1 : x > y ? 1 : a.i - b.i) * d;
  });
}
/** Overlay tests (variant_of set) stay out of the list until asked for. */
export const poolRows = (rows, ui = {}) => (ui.variants ? rows : rows.filter((r) => !r.s.variant_of));
/** ui: {variants, verdict, audit, family, uni, stage}; a missing or "all" value filters nothing. */
export function filterRows(rows, ui = {}) {
  const is = (want, have) => want == null || want === "all" || want === have;
  return poolRows(rows, ui).filter((r) => is(ui.verdict, r.s.verdict) && is(ui.audit, r.s.audit?.verdict) && is(ui.family, r.fam) && is(ui.uni, r.uni) && is(ui.stage, r.s.stage));
}

/** Common axis of dot-and-range drawings over [{point, lo, hi}], zero always inside. */
export function axisOf(items) {
  const lo = Math.min(0, ...items.map((e) => (isNum(e.lo) ? e.lo : e.point))), hi = Math.max(0, ...items.map((e) => (isNum(e.hi) ? e.hi : e.point)));
  const pad = (hi - lo) * 0.08 || 0.2;
  return [lo - pad, hi + pad];
}

// ------------------------------------------------------------------ research log
/** The log of lab.json, newest first. prev: the figure before, only when both were measured the same way. */
// A test without a strategy of its own has no figure to follow; its place and colour come from its outcome.
const TONE = { passed: "pass", promising: "inconclusive", open: "inconclusive", faded: "no_edge", failed: "no_edge", measured: "no_edge", running: "no_edge" };
/** Every test of the knowledge base that has no strategy record, as rows of the log (`found`: findings.json). */
export function testRows(lab, found) {
  const known = new Set([...(lab?.log || []).map((l) => l.id), ...(lab?.strategies || []).map((s) => s.id)]);
  return (found?.tests || []).filter((t) => t.date && TONE[t.outcome] && !known.has(t.id))
    .map((t) => ({ test: true, id: t.id, date: t.date, name: t.title, outcome: t.outcome, verdict: TONE[t.outcome], point: null, lo: null, hi: null, prev: null, first: true, note: t.plain, superseded: false, old: false }));
}
/** Strategies that are Passed today: the log says so for every entry that still counts, whatever the numbers alone said. */
const passedIds = (lab) => new Set((lab?.strategies || []).filter((s) => s.passed).map((s) => s.id));
/** Strategies the knowledge base calls interesting though unproven: their rows say so instead of the mechanical result. */
const promising = (found) => new Set((found?.tests || []).filter((t) => t.outcome === "promising").map((t) => t.id));
const newestFirst = (rows) => rows.sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0)); // stable inside a day
/** The strategies tested last that were measured before and later: for "New ideas". */
export const newestOf = (lab, found = null, n = Infinity) => (lab?.strategies || []).filter((s) => !s.variant_of && isNum(s.point) && isNum(s.holdout?.point) && s.run_date)
  .map((s) => ({ id: s.id, name: shortName(s.name), date: s.run_date, verdict: s.verdict, hope: promising(found).has(s.id), dev: s.point, later: s.holdout.point }))
  .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : b.later - a.later)).slice(0, n);

export function logRows(lab, found = null) {
  const log = lab?.log || [], names = Object.fromEntries((lab?.strategies || []).map((s) => [s.id, s]));
  // entries from before a record's correction were measured differently: no arrow across that line
  const old = (l) => { const s = names[l.id]; return !!(s?.correction && s.run_date && l.date < s.run_date); };
  const last = {}, hope = promising(found), good = passedIds(lab);
  return newestFirst(log.map((l) => { const p = last[l.id]; last[l.id] = l; return { ...l, verdict: good.has(l.id) && !old(l) ? "pass" : l.verdict, superseded: old(l), hope: hope.has(l.id) && !old(l), prev: p && old(p) === old(l) ? p.point : null, first: !p }; }).reverse().concat(testRows(lab, found)));
}
/** Every row of every record's history, newest first (for the log). */
export function resultRows(lab, found = null) {
  const hope = promising(found);
  const row = (s, h) => {
    const old = !!(s.correction && s.run_date && h.date < s.run_date);
    return { ...h, id: s.id, name: s.name, metric: s.metric, verdict: s.passed && !old ? "pass" : h.verdict, hope: hope.has(s.id), old };
  };
  return newestFirst((lab?.strategies || []).flatMap((s) => (s.history || []).map((h) => row(s, h)))
    .concat(testRows(lab, found)));
}

// ------------------------------------------------------------------ correlation
/**
 * The matrix ordered by family, then credibility; overlays left out.
 * {empty} (plain text) when there is nothing to show, else {order, ids, names, vals, hi, lo: {v, a, b},
 * sentence (html-safe), withheld (count), note (plain), overlap(r, c), min}. a, b and order are indices into
 * lab.correlation; r and c are positions in `order`.
 */
export function corrModel(lab) {
  const c = lab?.correlation, min = c?.min_overlap_days ?? 60;
  const rows = rowsOf(lab).filter((r) => !r.s.variant_of);
  if (!c || !c.ids?.length) return { empty: "No correlation data in this build.", min };
  const famOf = Object.fromEntries(rows.map((r) => [r.s.id, r.fam])), rank = Object.fromEntries(rows.map((r) => [r.s.id, r.i]));
  const order = c.ids.map((id, k) => k).filter((k) => c.ids[k] in rank).sort((a, b) => famOf[c.ids[a]].localeCompare(famOf[c.ids[b]]) || rank[c.ids[a]] - rank[c.ids[b]]);
  if (order.length < 2) return { empty: "Correlation needs at least two strategies.", min };
  const nameAt = (k) => shortName(c.names?.[k] || c.ids[k]);
  const withheld = rows.filter((r) => r.s.daily_file === false).length;
  const vals = order.map((a) => order.map((b) => (a === b ? 1 : c.matrix[a]?.[b] ?? null)));
  let hi = null, lo = null;
  order.forEach((a, i) => order.forEach((b, j) => {
    if (j <= i) return;
    const v = vals[i][j];
    if (!isNum(v)) return;
    if (!hi || v > hi.v) hi = { v, a, b };
    if (!lo || v < lo.v) lo = { v, a, b };
  }));
  const sentence = hi
    ? `Combining strategies that move differently smooths the ride: two strategies at Sharpe 0.5 that are unrelated combine to about 0.7. The most alike pair here is ${esc(nameAt(hi.a))} and ${esc(nameAt(hi.b))} (${fNum(hi.v)}); the least alike is ${esc(nameAt(lo.a))} and ${esc(nameAt(lo.b))} (${fNum(lo.v)}).`
    : "No pair of strategies has enough shared days to compare.";
  const note = withheld && lab.private_build ? `${withheld} ${withheld === 1 ? "strategy has" : "strategies have"} no daily returns stored for the site yet, so no row here.` : withheld ? `${withheld} ${withheld === 1 ? "strategy publishes" : "strategies publish"} no daily file (the returns would give away a single security's prices), so ${withheld === 1 ? "it has" : "they have"} no row here.` : "";
  return {
    order, ids: order.map((k) => c.ids[k]), names: order.map(nameAt), nameAt, vals, hi, lo, sentence, withheld, note, min,
    overlap: (r, cc) => c.overlap_days?.[order[r]]?.[order[cc]],
  };
}

// ------------------------------------------------------------------ risk and return map
/**
 * Points of the map. mode "rv" (volatility against CAGR) or "sd" (max drawdown against Sharpe); keep: ids that pass
 * the filters (others are dimmed); variants: overlays too; narrow: only references and "improve" records are named.
 * {points: [{id, name, label, kind, x, y, hollow, dim, r, facts: [[label, value]]}], excess, xLabel, yLabel, notes: [], note}
 */
export function mapPoints(lab, { mode = "rv", keep = null, variants = false, narrow = false } = {}) {
  const rows = rowsOf(lab);
  const inPool = new Set(poolRows(rows, { variants }).filter((r) => tradable(r.s)).map((r) => r.s.id));
  const all = (lab?.risk_return?.points || []).filter((p) => p.kind === "reference" || inPool.has(p.id)).filter((p) => isNum(p.oos_cagr) || isNum(p.oos_sharpe));
  const rv = mode === "rv";
  const ref = lab?.risk_return?.reference_period;
  // one basis for every Sharpe on the map: above the T-bill when SPY and QQQ have it, never a mix
  const refs = all.filter((p) => p.kind === "reference");
  const excess = (refs.length ? refs : all).every((p) => isNum(p.oos_sharpe_excess));
  const sharpe = (p) => (excess ? p.oos_sharpe_excess : p.oos_sharpe);
  const pts = rv ? all : all.filter((p) => isNum(sharpe(p)));
  const named = new Set(rows.filter((r) => r.s.audit?.verdict === "improve").map((r) => r.s.id));
  const recordOf = new Map(rows.map((r) => [r.s.id, r.s]));
  // the map draws the years a rule was built on: what the years kept apart said stands in the box of the point
  const later = (id) => {
    const s = recordOf.get(id), h = s?.holdout, out = [];
    if (isNum(h?.point)) out.push([`Later years (${s.metric === "information_ratio" ? "IR" : "Sharpe"})`, fSg(h.point)]);
    if (s?.audit?.verdict === "retire") out.push(["Advice", "retire"]);
    return out;
  };
  const points = pts.map((p) => ({
    id: p.id, name: p.name, kind: p.kind,
    label: p.kind === "reference" ? p.id : narrow && !named.has(p.id) ? "" : shortName(p.name),
    x: rv ? p.oos_vol_ann : p.oos_max_drawdown, y: rv ? p.oos_cagr : sharpe(p),
    hollow: p.kind === "reference", dim: p.kind !== "reference" && !!keep && !keep.has(p.id), r: p.kind === "reference" ? 6 : 5,
    facts: [["CAGR", fPct(p.oos_cagr)], ["Volatility", fPct(p.oos_vol_ann)], [sharpeName(excess), fNum(sharpe(p))], ["Max drawdown", fPct(p.oos_max_drawdown)], ["Period", `${p.start ? p.start.slice(0, 4) : ""}–${p.end ? p.end.slice(0, 4) : ""}`], ...(p.kind === "reference" ? [] : later(p.id))],
  }));
  const left = all.length - pts.length;
  const notes = [ref ? `SPY and QQQ over ${dLong(ref[0])} to ${dLong(ref[1])}.` : "", left ? `${left} older ${left === 1 ? "record has" : "records have"} no figure above the T-bill and ${left === 1 ? "is" : "are"} not plotted here.` : ""].filter(Boolean);
  return {
    points, excess, notes, note: notes.join(" "),
    xLabel: rv ? "annual volatility →" : "max drawdown (shallower →)", yLabel: rv ? "CAGR ↑" : `${sharpeName(excess)} ↑`,
  };
}

/** The headline figure of a record as the leaderboard prints it: "IR" figures signed, not tradable a dash. */
export const figText = (s) => (!tradable(s) ? "–" : s.metric === "information_ratio" ? fSg(s.point) : fNum(s.point));
/** The marks under that figure: "in sample", "vs unchanged" with the difference, or the total-return basis. Html. */
export function figSubs(s) {
  if (!tradable(s)) return [];
  const ir = s.metric === "information_ratio", subs = [];
  if (s.in_sample) subs.push(`<b class="insample">in sample</b>`);
  if (s.against_base && isNum(s.against_base.diff)) subs.push("vs unchanged", fSg(s.against_base.diff)); // two short lines fit the column
  else if (!ir && isExcess(s)) subs.push(isNum(s.total_sharpe) ? `total ${fNum(s.total_sharpe)}` : "");
  else if (!ir) subs.push("total");
  return subs.filter(Boolean);
}
