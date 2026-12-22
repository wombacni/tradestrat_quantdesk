// The research desk: #/strategies. Headline, leaderboard, risk/return map, correlation, pipeline, research log.
// Fed by data/lab.json (schema in docs/DASHBOARD.md). Any number of strategies; every missing figure is a dash.
import { $, $$, getJSON, esc, spark, tip, clamp } from "./util.js";
import { icon } from "./icons.js";
import { xyChart, heatTable, bindHeat, cssVar } from "./charts.js";
import { paperSection } from "./paper.js";
import {
  isNum, fNum, fSg, fPct, fSgnPct, dir, dShort, dLong, thousands, VLABEL, VORDER, VEXPLAIN, STAGES, STAGE_LABEL, METRIC,
  pill, famLabel, uniLabel, checksOf, more, capCls, disclose, auditTag, AUDIT, TWO_JUDGMENTS, DSR_EXPLAIN, dsrHot, isExcess, sharpeName,
} from "./lab-kit.js";
import { PROGRAMME, FOLLOWUPS, REPORT } from "./programme-2026-12.js";

const shortName = (n) => String(n).split("·").pop().trim();
const trunc = (s, n) => (s.length > n ? `${s.slice(0, n - 1)}…` : s);
const ui = { all: false, filters: false, variants: false, verdict: "all", audit: "all", family: "all", uni: "all", sort: { key: "cred", dir: 1 }, map: "rv" };

const COLS = [
  { key: "name", label: "Strategy", info: "The strategy, with its family and the universe it trades. Tap a row for its full tearsheet. A muted name is retired." },
  { key: "verdict", label: "Test result", info: `The pill is the test result, a fixed rule: ${Object.values(VEXPLAIN).join(" ")} The square tag under it is the audit verdict, a separate judgment: ${Object.entries(AUDIT).map(([k, v]) => `${k} = ${v}`).join("; ")}.` },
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
const tradable = (s) => s.tradable !== false;
const figure = (k) => (r) => (tradable(r.s) ? r.s[k] : null);
const changed = (s) => [s.last_change?.date, s.run_date].filter(Boolean).sort().at(-1);
const ACC = {
  cred: (r) => r.i, name: (r) => r.s.name.toLowerCase(), verdict: (r) => VORDER.indexOf(r.s.verdict) * 1000 + r.i, point: figure("point"),
  cagr: figure("oos_cagr"), excess: figure("oos_excess_cagr"), mdd: figure("oos_max_drawdown"), dbl: figure("double_cost"),
  dsr: figure("deflated_sharpe"), trials: (r) => r.s.n_trials, change: (r) => changed(r.s),
};
const SORTS = [["cred", "Credibility"], ["point", "Result"], ["cagr", "CAGR"], ["excess", "Excess return"], ["mdd", "Max drawdown"], ["dsr", "Deflated Sharpe"], ["name", "Name"], ["change", "Latest change"]];
const FIRST_DIR = { cred: 1, name: 1, verdict: 1 }; // everything else starts high to low
const FIRST_ROWS = 10; // leaderboard rows before "Show all N"
const PHONE = "(max-width: 760px)", TWO_COLUMNS = "(min-width: 941px)";
const crossers = {};
/** Does `query` match now? `fn` runs when that changes; one listener per query, the latest caller wins. */
function onCross(query, fn) {
  if (!crossers[query]) {
    const c = (crossers[query] = { q: matchMedia(query) });
    c.q.addEventListener("change", () => c.fn?.());
  }
  crossers[query].fn = fn;
  return crossers[query].q.matches;
}

function axisOf(items) {
  const lo = Math.min(0, ...items.map((e) => (isNum(e.lo) ? e.lo : e.point))), hi = Math.max(0, ...items.map((e) => (isNum(e.hi) ? e.hi : e.point)));
  const pad = (hi - lo) * 0.08 || 0.2;
  return [lo - pad, hi + pad];
}
function dotRangeAxis(s, [min, max]) {
  if (!isNum(s.point)) return `<span class="iv"></span>`;
  const pos = (v) => Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100));
  const l = isNum(s.lo) ? s.lo : s.point, h = isNum(s.hi) ? s.hi : s.point;
  return `<span class="iv" style="--zero:${pos(0).toFixed(2)}%" role="img" aria-label="${esc(METRIC[s.metric] || "Result")} ${fNum(s.point)}, 95% range ${fNum(l)} to ${fNum(h)}"><u style="left:${pos(l).toFixed(2)}%;width:${(pos(h) - pos(l)).toFixed(2)}%"></u><i style="left:${pos(s.point).toFixed(2)}%"></i></span>`;
}

// ------------------------------------------------------------------ headline
/** Nothing is called proven: a pass only means every check is met on past data. */
function headlineOf(strats, nVar) {
  const n = strats.length, pass = strats.filter((s) => s.verdict === "pass").length;
  if (!n) return { h1: "No strategy has been tested on the large data set yet.", lede: "" };
  const h1 = pass === 0 ? `${n} strategies tested after costs, none has passed.` : `${pass} of ${n} strategies meet every check on past data, after costs.`;
  const open = strats.filter((s) => s.verdict !== "pass" && s.audit?.verdict !== "retire" && tradable(s));
  const same = open.filter(isExcess); // records measured the same way, where there are any
  const best = (same.length ? same : open).map((s) => ({ s, fails: checksOf(s).filter((c) => !c.ok), n: checksOf(s).length })).sort((a, b) => a.fails.length - b.fails.length)[0];
  const parts = ["No strategy is proven."];
  if (best) parts.push(best.fails.length
    ? `Closest: ${shortName(best.s.name)}. ${best.fails.length} of ${best.n} checks fall short: ${best.fails.map((c) => c.text).join("; ")}.`
    : `Closest: ${shortName(best.s.name)}. ${best.s.verdict_text || ""}`);
  if (nVar) parts.push(`${nVar} VIX overlay tests on existing strategies are listed separately.`);
  return { h1, lede: parts.join(" ") };
}

/** One line, "Last run <date>"; the three facts in full are behind its (i). */
function factsLine(lab) {
  const s = lab.strategies || [];
  const runs = s.map((x) => x.run_date).filter(Boolean).sort();
  const last = runs.at(-1) || (lab.log || []).map((l) => l.date).sort().at(-1);
  const bms = [...new Set([...s.map((x) => x.benchmark_id), ...(lab.risk_return?.points || []).filter((p) => p.kind === "reference").map((p) => p.id)].filter(Boolean))];
  const once = lab.trials_counted_once;
  const facts = [isNum(once)
    ? `about <b>${thousands(Math.round(once / 10) * 10)}</b> settings tried, each research programme counted once`
    : `<b>${thousands(lab.total_trials)}</b> trials, summed over the records`];
  if (last) facts.push(`last research run <b>${dLong(last)}</b>`);
  if (bms.length) facts.push(`benchmarks <b>${bms.map(esc).join(", ")}</b>`);
  return `<span>${last ? `Last run <b>${dLong(last)}</b>` : "About these results"}</span><button class="info-btn" data-info="info-facts" data-info-title="About these results" aria-label="Explain">i</button><div class="info" id="info-facts">${facts.map((f) => `<p>${f}</p>`).join("")}</div>`;
}

// ------------------------------------------------------------------ leaderboard
/** Overlay tests (variant_of set) stay out of the list until asked for, or when their family is chosen. */
const pool = (rows) => (ui.variants ? rows : rows.filter((r) => !r.s.variant_of));
function visible(rows) {
  return pool(rows).filter((r) => (ui.verdict === "all" || r.s.verdict === ui.verdict) && (ui.audit === "all" || r.s.audit?.verdict === ui.audit) && (ui.family === "all" || r.fam === ui.family) && (ui.uni === "all" || r.uni === ui.uni));
}
function sorted(rows) {
  const { key, dir: d } = ui.sort, f = ACC[key] || ACC.cred;
  return [...rows].sort((a, b) => {
    const x = f(a), y = f(b), nx = x == null || (typeof x === "number" && !Number.isFinite(x)), ny = y == null || (typeof y === "number" && !Number.isFinite(y));
    if (nx || ny) return nx === ny ? a.i - b.i : nx ? 1 : -1;
    return (x < y ? -1 : x > y ? 1 : a.i - b.i) * d;
  });
}
/** The headline cell: the figure, what it is measured as, and nothing tradable-looking for a record that is not tradable. */
function figCell(s) {
  if (!tradable(s)) {
    const why = s.not_tradable_reason;
    return `<span class="lb-fig n">–<small class="lb-sub">${why ? tip(why, "not tradable", { title: "Not tradable" }) : "not tradable"}</small></span>`;
  }
  const ir = s.metric === "information_ratio";
  const tag = ir ? tip(`Information ratio against ${s.benchmark_id || "the benchmark"}`, `<span class="tagb">IR</span>`, { title: "IR", cls: "plain" }) : "";
  const subs = [];
  if (s.in_sample) subs.push(`<b class="insample">in sample</b>`);
  if (s.against_base && isNum(s.against_base.diff)) subs.push("vs unchanged", fSg(s.against_base.diff)); // two short lines fit the column
  else if (!ir && isExcess(s)) subs.push(isNum(s.total_sharpe) ? `total ${fNum(s.total_sharpe)}` : "");
  else if (!ir) subs.push("total");
  return `<span class="lb-fig n">${ir ? fSg(s.point) : fNum(s.point)}${tag}${subs.filter(Boolean).map((x) => `<small class="lb-sub">${x}</small>`).join("")}</span>`;
}
/** One leaderboard row. The name is the link and covers the row; the audit chip and the tips are buttons beside it. */
function rowHtml(r, axis, k) {
  const s = r.s, note = s.last_change?.note, on = tradable(s);
  const v = (x) => (on ? x : null);
  const dsr = v(s.deflated_sharpe);
  const curve = s.daily_file === false ? tip("No daily file is published for this record", "no curve", { title: "Growth", cls: "mu" }) : isNum(s.oos_days) || s.spark_oos_growth ? spark(s.spark_oos_growth || [], "var(--mute)", 26) : "";
  const day = dShort(changed(s));
  // capped rows keep data-cut while the list is open, so that "Show fewer" can hide them again
  const cut = capCls(k, FIRST_ROWS, 6);
  return `<div class="lb-row rowlink ${s.audit?.verdict === "retire" ? "retired" : ""} ${ui.all ? "" : cut}" data-grp="lb"${ui.all && cut ? ` data-cut="${cut}"` : ""}>
    <span class="lb-name"><a class="rl" href="#/s/${esc(s.id)}"><b>${esc(shortName(s.name))}</b></a><small>${esc(r.fam)} · ${esc(r.uni)}</small></span>
    <span class="lb-verdict">${pill(s.verdict)}${auditTag(s.audit)}</span>
    <span class="lb-dot">${on ? dotRangeAxis(s, axis) : ""}</span>
    ${figCell(s)}
    <span class="n c-t ${dir(v(s.oos_cagr))}">${fPct(v(s.oos_cagr))}</span>
    <span class="n c-t ${dir(v(s.oos_excess_cagr))}">${fSgnPct(v(s.oos_excess_cagr))}</span>
    <span class="n c-t">${fPct(v(s.oos_max_drawdown))}</span>
    <span class="n c-t c-d ${dir(v(s.double_cost))}">${fSg(v(s.double_cost))}</span>
    <span class="n c-t c-d ${on && dsrHot(s) ? "hot" : ""}">${dsr == null ? "–" : dsr < 0.005 ? "&lt;0.01" : fNum(dsr)}</span>
    <span class="n c-w">${isNum(s.n_trials) ? thousands(s.n_trials) : "–"}</span>
    <span class="lb-spark c-w">${curve}</span>
    <span class="n c-w mu">${note ? tip(note, day, { title: "Latest change", cls: "plain" }) : day}</span>
  </div>`;
}
function headRow() {
  const cell = (c) => `<span class="lb-h ${c.cls || ""} ${c.span ? "sp2" : ""} ${c.key === "name" || c.key === "verdict" || c.key === "point" ? "l" : ""}">${c.nosort ? c.label : `<button class="sortb" data-key="${c.key}">${c.label}<em></em></button>`}</span>`;
  return `<div class="lb-row lb-head" role="row">${COLS.map(cell).join("")}</div>`;
}
/** Everything needed to read the leaderboard, behind the one (i) of its header. */
function legendHtml() {
  return `<dl>${COLS.map((c) => `<div><dt>${esc(c.label)}</dt><dd>${c.info}</dd></div>`).join("")}</dl>
    <p>${TWO_JUDGMENTS}</p>
    <p class="lb-legend"><span><i class="lg-dot"></i> result</span><span><i class="lg-line"></i> 95% range</span><span><i class="lg-zero"></i> zero = no edge</span><span>Sharpe above the T-bill unless marked</span><span>IR = information ratio against the benchmark</span></p>`;
}

/** The pre-registered ideas of December 2026: one line each. None passed, so none has a leaderboard row. */
function programmePane() {
  const f = (v) => v.toFixed(2).replace("-", "−");
  const g = (r, v) => (v == null ? "not opened" : `${r.change && v > 0 ? "+" : ""}${f(v)}${r.change ? "<small>change</small>" : ""}`);
  const check = (r) => esc(r.check).replace(": -", ": −");
  const row = (r) => `<tr><td><b>${esc(r.name)}</b><small>${esc(r.idea)}</small></td><td class="r n">${g(r, r.dev)}</td><td class="r n">${g(r, r.later)}</td><td>${check(r)}</td><td>${esc(r.why)}</td></tr>`;
  const table = (list) => `<div class="scroll-x"><table class="prog"><colgroup><col><col><col><col><col></colgroup><thead><tr><th>Idea</th><th class="r">Sharpe before</th><th class="r">Sharpe later</th><th>Check elsewhere</th><th>Why it did not pass</th></tr></thead><tbody>${list.map(row).join("")}</tbody></table></div>`;
  // on a phone: a short row per idea, the rest one tap away
  const compact = (list, key, grp) => list.map((r, k) => {
    const id = `idea-${key}${k}`;
    return `<button type="button" class="prog-row ${grp ? capCls(k, 5) : ""}"${grp ? ` data-grp="${grp}"` : ""} data-info="${id}" data-info-title="${esc(r.name)}" aria-haspopup="dialog" aria-expanded="false">
        <span class="prog-t"><b>${esc(r.name)}</b><small>${esc(r.idea)}</small></span>
        <span class="prog-f"><small>before</small><span class="n">${g(r, r.dev)}</span></span>
        <span class="prog-f"><small>later</small><span class="n">${g(r, r.later)}</span></span></button>
      <div class="info" id="${id}"><p>${esc(r.idea)}</p><dl><div><dt>Sharpe before</dt><dd>${g(r, r.dev)}</dd></div><div><dt>Sharpe later</dt><dd>${g(r, r.later)}</dd></div><div><dt>Check elsewhere</dt><dd>${check(r)}</dd></div><div><dt>Why it did not pass</dt><dd>${esc(r.why)}</dd></div></dl></div>`;
  }).join("");
  const follow = "Four follow-up tests, 22 December";
  return `<section class="pane ideas" aria-label="New ideas, December 2026">
      <div class="ph"><h2>New ideas, December 2026</h2><button class="info-btn" data-info="info-ideas" data-info-title="New ideas, December 2026" aria-label="Explain">i</button><span class="r">${PROGRAMME.length} tested, none passed</span></div>
      <div class="info" id="info-ideas"><p>Rules and requirements were fixed before the first test, and the later years stayed closed until each rule was final. No idea met every requirement, so none is traded. Worth watching: the premium portfolio, month-end Treasuries and the crypto trend. <a class="go" href="${REPORT}" target="_blank" rel="noopener">Read the report (PDF)</a></p>
        <p><b>${follow}.</b> Technical rules, a chart pattern, stock pairs and a common set of risk rules, tested the same way. None passed. The lesson from all four: something simpler did as well or better. For the risk rules the figures show the change of the Sharpe ratio.</p></div>
      <div class="prog-wide pad">${table(PROGRAMME)}<h3 class="prog-h">${follow} · none passed</h3>${table(FOLLOWUPS)}</div>
      <div class="prog-narrow">${compact(PROGRAMME, "p", "ideas")}</div>
      <div class="prog-foot">${more("ideas", PROGRAMME.length, 5)}<a class="go" href="${REPORT}" target="_blank" rel="noopener">Report (PDF)${icon("external", 14)}</a></div>
      <div class="prog-narrow">${disclose(`${follow} · none passed`, compact(FOLLOWUPS, "f"), { cls: "prog-more" })}</div>
    </section>`;
}

export async function labDesk(view, ctx) {
  const lab = await getJSON("data/lab.json").catch(() => null);
  const all = lab?.strategies || [];
  const strats = all.filter((s) => !s.variant_of), nVar = all.length - strats.length;
  const rows = all.map((s, i) => ({ s, i, fam: famLabel(s.family), uni: uniLabel(s.universe) }));
  const { h1, lede } = headlineOf(strats, nVar);
  const fams = [...new Set(rows.map((r) => r.fam))].sort();
  const unis = [...new Set(rows.map((r) => r.uni))].sort();
  const counts = Object.fromEntries(VORDER.map((v) => [v, strats.filter((s) => s.verdict === v).length]));
  const chips = () => {
    const p = pool(rows);
    return `<button data-k="all">All ${p.length}</button>${VORDER.map((v) => [v, p.filter((r) => r.s.verdict === v).length]).filter(([, n]) => n).map(([v, n]) => `<button data-k="${v}">${VLABEL[v]} ${n}</button>`).join("")}`;
  };
  if (ui.family !== "all" && !fams.includes(ui.family)) ui.family = "all";
  if (ui.uni !== "all" && !unis.includes(ui.uni)) ui.uni = "all";
  const axis = axisOf(strats.filter((s) => tradable(s) && isNum(s.point)).map((s) => ({ point: s.point, lo: s.lo, hi: s.hi })));
  const sel = (id, label, all, opts, val, text = (o) => o) => `<label class="selw"><span class="sr">${label}</span><select id="${id}" aria-label="${label}"><option value="all">${all}</option>${opts.map((o) => `<option value="${esc(o)}" ${o === val ? "selected" : ""}>${esc(text(o))}</option>`).join("")}</select></label>`;

  view.innerHTML = `
    <div class="say"><h1 class="wide">${esc(h1)}</h1>${lede ? clamp(esc(lede), { cls: "lede desk-lede" }) : ""}${lab ? `<div class="facts-line facts-one">${factsLine(lab)}</div>` : ""}</div>
    <div id="paper-slot" class="paper-slot"></div>
    ${lab?.benchmark_synthetic ? `<div class="banner"><b>Synthetic benchmark.</b> SPY and QQQ prices are synthetic in this build, so excess returns and every relative figure are not real.</div>` : ""}
    <div class="desk">
    ${strats.length ? `
    <section class="pane lb" aria-label="Leaderboard">
      <div class="ph"><h2>Leaderboard</h2><button class="info-btn" data-info="info-lb" data-info-title="How to read this table" aria-label="How to read this table">i</button><span class="r" id="lb-count"></span></div>
      <div class="info" id="info-lb">${legendHtml()}</div>
      <div class="lb-tools">
        <div class="chips" id="lb-verdicts" role="group" aria-label="Filter by test result"></div>
        <button type="button" class="lb-filter" id="lb-filter" aria-expanded="${ui.filters}" aria-controls="lb-sel">Filter</button>
        <div class="lb-sel${ui.filters ? " open" : ""}" id="lb-sel">${sel("lb-audit", "Audit verdict", "All audit verdicts", Object.keys(AUDIT), ui.audit, (o) => `Audit: ${o}`)}${sel("lb-fam", "Family", "All families", fams, ui.family)}${sel("lb-uni", "Universe", "All universes", unis, ui.uni)}<label class="selw lb-sortsel"><span class="sr">Sort by</span><select id="lb-sort" aria-label="Sort by">${SORTS.map(([k, l]) => `<option value="${k}">Sort: ${l}</option>`).join("")}</select></label></div>
      </div>
      ${headRow()}
      <div id="lb-rows"></div>
      <div class="lb-foot"><span id="lb-more"></span>${nVar ? `<button class="linkb" id="lb-variants" aria-pressed="${ui.variants}"></button>` : ""}</div>
    </section>

    ${programmePane()}

    <div class="stackv">
      <section class="pane" aria-label="Risk and return">
        <div class="ph"><h2>Risk and return</h2><button class="info-btn" data-info="info-map" aria-label="Explain">i</button><span class="r">headline period</span></div>
        <div class="info" id="info-map">Every strategy as a point over its headline period, after costs (in sample for the records marked so); SPY and QQQ are the reference points. The Sharpe view is above the T-bill for all points, or total return for all of them. Up and to the left is better in the first view (more return for less volatility); up and to the right in the second (higher Sharpe, shallower drawdown). Greyed points are hidden by the leaderboard filters. Tap a point for its numbers, tap again to open it.<p id="map-info-note"></p></div>
        <div class="pad"><div class="tabs sm" id="map-mode" role="tablist"><button role="tab" data-k="rv" class="on" aria-selected="true">Return vs volatility</button><button role="tab" data-k="sd" aria-selected="false">Sharpe vs drawdown</button></div><div id="map-chart"></div></div>
      </section>
    </div>
      <section class="pane cor" aria-label="Correlation">
        <div class="ph"><h2>Correlation</h2><button class="info-btn" data-info="info-cor" aria-label="Explain">i</button><span class="r">daily returns, headline period</span></div>
        <div class="info" id="info-cor">How closely two strategies' daily returns move together, on the days both have a return (blank: fewer than ${lab.correlation?.min_overlap_days ?? 60} shared days). 1 means the same bet, 0 unrelated, below 0 opposite. Tap or hover a cell for the pair and the number of shared days.<div id="cor-info-note"></div></div>
        <div class="pad" id="cor-box"></div>
      </section>

    <div class="grid2">
      <section class="pane" aria-label="Research pipeline">
        <div class="ph"><h2>Research pipeline</h2><button class="info-btn" data-info="info-pipe" aria-label="Explain">i</button><span class="r">${strats.length} strategies</span></div>
        <div class="info" id="info-pipe">A strategy moves right only after passing the checks of its stage. No stage before Live trades real money.</div>
        <div class="pad" id="pipe-box"></div>
      </section>
      <section class="pane" aria-label="Test results">
        <div class="ph"><h2>Test results</h2><span class="r">tap to filter</span></div>
        <div class="pad" id="verd-box"></div>
      </section>
    </div>

    <section class="pane" aria-label="Research log">
      <div class="ph"><h2>Research log</h2><button class="info-btn" data-info="info-log" aria-label="Explain">i</button><span class="r" id="log-count"></span></div>
      <div class="info" id="info-log">One entry each time a strategy's result is new or changed, newest first: the headline figure as it was measured then (before to after) and its test result. Entries marked superseded were measured the old way and have since been corrected. Weak results are kept on purpose.</div>
      <div id="log-box" class="rlog"></div>
    </section>` : `<div class="note">The research results of this build are not available. They are written by <code>python -m quantdesk.pipeline</code> from <code>history/snapshots/</code>.</div>`}
    ${ctx.notYet?.length ? `<section class="pane" aria-label="Not yet evaluated"><div class="ph"><h2>Live config, not yet evaluated</h2><span class="r">${ctx.notYet.length}</span></div>${ctx.notYet.map((s) => `<a class="st none" href="#/s/${esc(s.id)}"><span class="nm">${esc(shortName(s.name))}<small>Not yet evaluated on the large data set</small></span><span></span><span class="n">–</span></a>`).join("")}</section>` : ""}
    ${ctx.liveGrowth ? `<details class="pane more" id="live-growth"><summary>Live builds: growth of $1 in the daily backtest</summary><div class="pad" id="live-growth-box"></div></details>` : ""}
    </div>`;
  await paperSection($("#paper-slot")).catch((e) => console.warn("paper", e));
  if (!strats.length) return;

  // ---- leaderboard
  const body = $("#lb-rows");
  const paint = () => {
    $("#lb-verdicts").innerHTML = chips();
    const vb = $("#lb-variants");
    if (vb) { vb.textContent = ui.variants ? `Hide the ${nVar} VIX overlay tests` : `Show ${nVar} VIX overlay tests`; vb.setAttribute("aria-pressed", ui.variants); }
    const shown = sorted(visible(rows));
    const foot = $("#lb-more"), open = foot.querySelector("[data-more]");
    if (open) ui.all = open.getAttribute("aria-expanded") === "true"; // "Show all" survives sorting and filtering
    body.innerHTML = shown.length ? shown.map((r, k) => rowHtml(r, axis, k)).join("") : `<div class="empty">No strategy matches these filters. <button class="linkb" id="lb-reset">Show all</button></div>`;
    foot.innerHTML = more("lb", shown.length, FIRST_ROWS, { phone: 6 });
    const mb = foot.querySelector("[data-more]");
    if (mb && ui.all) { mb.setAttribute("aria-expanded", "true"); mb.textContent = "Show fewer"; }
    $("#lb-count").textContent = shown.length === pool(rows).length ? `${shown.length} ${ui.variants ? "records" : "strategies"}` : `${shown.length} of ${pool(rows).length}`;
    $$("[data-key]", view).forEach((b) => { const on = b.dataset.key === ui.sort.key; b.classList.toggle("on", on); b.querySelector("em").textContent = on ? (ui.sort.dir === 1 ? "↑" : "↓") : ""; });
    $("#lb-sort").value = ACC[ui.sort.key] && SORTS.some(([k]) => k === ui.sort.key) ? ui.sort.key : "cred";
    const active = [ui.audit, ui.family, ui.uni].filter((v) => v !== "all").length;
    $("#lb-filter").textContent = active ? `Filter · ${active}` : "Filter";
    $("#lb-filter").classList.toggle("on", active > 0);
    $$("#lb-verdicts button", view).forEach((b) => b.classList.toggle("on", b.dataset.k === ui.verdict));
    $("#lb-reset")?.addEventListener("click", () => { ui.verdict = ui.audit = ui.family = ui.uni = "all"; $("#lb-fam").value = $("#lb-uni").value = $("#lb-audit").value = "all"; paint(); });
    drawMap();
  };
  $("#lb-verdicts").addEventListener("click", (e) => { const b = e.target.closest("button[data-k]"); if (b) { ui.verdict = b.dataset.k; paint(); } });
  $("#lb-filter").addEventListener("click", () => {
    ui.filters = $("#lb-sel").classList.toggle("open");
    $("#lb-filter").setAttribute("aria-expanded", String(ui.filters));
  });
  $("#lb-variants")?.addEventListener("click", () => { ui.variants = !ui.variants; if (!ui.variants && !strats.some((s) => famLabel(s.family) === ui.family)) { ui.family = "all"; $("#lb-fam").value = "all"; } paint(); });
  $("#lb-fam").onchange = (e) => { ui.family = e.target.value; if (ui.family !== "all" && !strats.some((s) => famLabel(s.family) === ui.family)) ui.variants = true; paint(); };
  $("#lb-uni").onchange = (e) => { ui.uni = e.target.value; paint(); };
  $("#lb-audit").onchange = (e) => { ui.audit = e.target.value; if (ui.audit !== "all" && !strats.some((s) => s.audit?.verdict === ui.audit)) ui.variants = true; paint(); };
  $("#lb-sort").onchange = (e) => { ui.sort = { key: e.target.value, dir: FIRST_DIR[e.target.value] ?? -1 }; paint(); };
  view.querySelector(".lb-head").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-key]");
    if (!b) return;
    const k = b.dataset.key;
    ui.sort = ui.sort.key === k ? { key: k, dir: -ui.sort.dir } : { key: k, dir: FIRST_DIR[k] ?? -1 };
    paint();
  });

  // ---- risk / return map
  const mapEl = $("#map-chart");
  function drawMap() {
    const keep = new Set(visible(rows).map((r) => r.s.id));
    const inPool = new Set(pool(rows).filter((r) => tradable(r.s)).map((r) => r.s.id));
    const all = (lab.risk_return?.points || []).filter((p) => p.kind === "reference" || inPool.has(p.id)).filter((p) => isNum(p.oos_cagr) || isNum(p.oos_sharpe));
    const rv = ui.map === "rv";
    const ref = lab.risk_return?.reference_period;
    // one basis for every Sharpe on the map: above the T-bill when SPY and QQQ have it, never a mix
    const refs = all.filter((p) => p.kind === "reference");
    const excess = (refs.length ? refs : all).every((p) => isNum(p.oos_sharpe_excess));
    const sharpe = (p) => (excess ? p.oos_sharpe_excess : p.oos_sharpe);
    const pts = rv ? all : all.filter((p) => isNum(sharpe(p)));
    const pointTip = (p) => `<div class="t-date">${esc(p.name)}</div><div class="t-row"><span>CAGR</span><b class="num">${fPct(p.oos_cagr)}</b></div><div class="t-row"><span>Volatility</span><b class="num">${fPct(p.oos_vol_ann)}</b></div><div class="t-row"><span>${sharpeName(excess)}</span><b class="num">${fNum(sharpe(p))}</b></div><div class="t-row"><span>Max drawdown</span><b class="num">${fPct(p.oos_max_drawdown)}</b></div><div class="t-row"><span>Period</span><b class="num">${p.start ? p.start.slice(0, 4) : ""}–${p.end ? p.end.slice(0, 4) : ""}</b></div>`;
    // a phone names only the references and what the audit would work on; a tap names the rest
    const narrow = onCross(PHONE, () => { if (mapEl.isConnected) drawMap(); });
    const named = new Set(rows.filter((r) => r.s.audit?.verdict === "improve").map((r) => r.s.id));
    const points = pts.map((p) => ({
      id: p.id, label: p.kind === "reference" ? p.id : narrow && !named.has(p.id) ? "" : shortName(p.name),
      x: rv ? p.oos_vol_ann : p.oos_max_drawdown, y: rv ? p.oos_cagr : sharpe(p),
      hollow: p.kind === "reference", color: p.kind === "reference" ? cssVar("--note") : cssVar("--ink"), dim: p.kind !== "reference" && !keep.has(p.id), r: p.kind === "reference" ? 6 : 5,
      tip: pointTip(p), onOpen: p.kind === "reference" ? null : () => { location.hash = `#/s/${p.id}`; },
    }));
    if (!points.length) { mapEl.innerHTML = `<div class="empty">No statistics to plot.</div>`; return; }
    xyChart(mapEl, {
      points, fill: true, truncate: true, xFormat: (v) => fPct(v, 0), yFormat: rv ? (v) => fPct(v, 0) : (v) => fNum(v, 1),
      xLabel: rv ? "annual volatility →" : "max drawdown (shallower →)", yLabel: rv ? "CAGR ↑" : `${sharpeName(excess)} ↑`,
    });
    const left = all.length - pts.length;
    const notes = [ref ? `SPY and QQQ over ${dLong(ref[0])} to ${dLong(ref[1])}.` : "", left ? `${left} older ${left === 1 ? "record has" : "records have"} no figure above the T-bill and ${left === 1 ? "is" : "are"} not plotted here.` : ""].filter(Boolean);
    $("#map-info-note").textContent = notes.join(" ");
  }
  $("#map-mode").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    ui.map = b.dataset.k;
    $$("#map-mode button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); });
    drawMap();
  });
  paint();

  corrBlock(lab, rows.filter((r) => !r.s.variant_of));
  pipelineBlock({ stage_counts: Object.fromEntries(STAGES.map((x) => [x, strats.filter((s) => s.stage === x).length])) }, counts, paint);
  logBlock(lab);

  const lg = $("#live-growth");
  if (lg) lg.addEventListener("toggle", () => { if (lg.open && !lg.dataset.done) { lg.dataset.done = "1"; ctx.liveGrowth($("#live-growth-box")); } });
}

// ------------------------------------------------------------------ correlation
function corrBlock(lab, rows) {
  const box = $("#cor-box"), c = lab.correlation;
  if (!c || !c.ids?.length) { box.innerHTML = `<div class="empty">No correlation data in this build.</div>`; return; }
  const famOf = Object.fromEntries(rows.map((r) => [r.s.id, r.fam])), rank = Object.fromEntries(rows.map((r) => [r.s.id, r.i]));
  const order = c.ids.map((id, k) => k).filter((k) => c.ids[k] in rank).sort((a, b) => famOf[c.ids[a]].localeCompare(famOf[c.ids[b]]) || rank[c.ids[a]] - rank[c.ids[b]]);
  if (order.length < 2) { box.innerHTML = `<div class="empty">Correlation needs at least two strategies.</div>`; return; }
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
  const color = (v) => (v >= 0 ? `background:color-mix(in srgb, var(--ink) ${Math.round(Math.min(1, v) * 38)}%, var(--raise))` : `background:color-mix(in srgb, var(--note) ${Math.round(Math.min(1, -v) * 60)}%, var(--raise))`);
  const nameTip = (k, inner) => tip(nameAt(k), inner, { title: "Strategy", cls: "plain" });
  const grid = heatTable({
    rows: order.map((k, i) => `<span class="hn">${i + 1}</span>${nameTip(k, `<span class="hl">${esc(trunc(nameAt(k), 26))}</span>`)}`), cols: order.map((k, i) => nameTip(k, i + 1)),
    values: vals, fmt: (v) => (v === 1 ? "·" : fNum(v, 2).replace("0.", ".")), color, cls: "cm",
  });
  const readout = `<div class="readout" id="cm-read" aria-live="polite">Tap or hover a cell.</div>`;
  const matrix = `<div class="scroll-x cmw">${grid}</div>`;
  const note = withheld ? `<p>${withheld} ${withheld === 1 ? "strategy publishes" : "strategies publish"} no daily file (the returns would give away a single security's prices), so ${withheld === 1 ? "it has" : "they have"} no row here.</p>` : "";
  const show = (r, cc) => {
    const a = order[r], b = order[cc];
    const days = c.overlap_days?.[a]?.[b];
    $("#cm-read").innerHTML = `<b>${esc(nameAt(a))}</b> and <b>${esc(nameAt(b))}</b>: correlation <span class="n">${fNum(vals[r][cc])}</span>${r === cc ? "" : ` over <span class="n">${thousands(days)}</span> shared days`}.`;
  };
  $("#cor-info-note").innerHTML = `<p>${sentence}</p>${note}`;
  // side by side where there is room; else the matrix behind one tap (open from 761 px)
  const draw = () => {
    const wide = onCross(TWO_COLUMNS, () => { if (box.isConnected) draw(); });
    box.innerHTML = wide
      ? `<div class="cor-grid">${matrix}<div class="cor-side">${readout}</div></div>`
      : disclose(`<span class="when-closed">Show the matrix</span><span class="when-open">Hide the matrix</span>`, `${readout}${matrix}`, { cls: "cor-disc" });
    if (!wide) box.querySelector(".cor-disc").open = !matchMedia(PHONE).matches;
    const wrap = box.querySelector(".cmw");
    bindHeat(wrap, show);
    wrap.addEventListener("mouseover", (e) => { const td = e.target.closest("td[data-r]"); if (td) show(+td.dataset.r, +td.dataset.c); });
  };
  draw();
}

// ------------------------------------------------------------------ pipeline and verdicts
function pipelineBlock(lab, vcounts, repaint) {
  const sc = lab.stage_counts || {};
  const total = STAGES.reduce((a, s) => a + (sc[s] || 0), 0);
  $("#pipe-box").innerHTML = `<ol class="flow" aria-label="Strategies per stage">${STAGES.map((s) => `<li class="${sc[s] ? "on" : ""}"><span>${STAGE_LABEL[s]}</span><i aria-hidden="true"><u style="width:${(((sc[s] || 0) / (total || 1)) * 100).toFixed(1)}%"></u></i><b class="n">${sc[s] || 0}</b></li>`).join("")}</ol>${total ? "" : `<p class="foot-note">No stage information in this build.</p>`}`;
  const n = VORDER.reduce((a, v) => a + (vcounts[v] || 0), 0) || 1;
  $("#verd-box").innerHTML = `<div class="vbar" role="img" aria-label="Verdict distribution">${VORDER.filter((v) => vcounts[v]).map((v) => `<i class="${v}" style="flex:${vcounts[v]}"></i>`).join("")}</div>
    <div class="vlist">${VORDER.map((v) => `<button class="vl ${vcounts[v] ? "" : "zero"}" data-v="${v}" ${vcounts[v] ? "" : "disabled"}><span class="pill ${v}"><i></i>${VLABEL[v]}</span><span class="n">${vcounts[v]}</span><span class="vp mu">${Math.round(((vcounts[v] || 0) / n) * 100)}%</span></button>`).join("")}</div>`;
  $("#verd-box").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-v]");
    if (!b) return;
    ui.verdict = ui.verdict === b.dataset.v ? "all" : b.dataset.v;
    repaint();
    $("#lb-rows").closest(".pane").scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

// ------------------------------------------------------------------ research log
function logBlock(lab) {
  const log = lab.log || [], names = Object.fromEntries((lab.strategies || []).map((s) => [s.id, s]));
  // entries from before a record's correction were measured differently: no arrow across that line
  const old = (l) => { const s = names[l.id]; return !!(s?.correction && s.run_date && l.date < s.run_date); };
  const last = {};
  const rows = log.map((l) => { const p = last[l.id]; last[l.id] = l; return { ...l, superseded: old(l), prev: p && old(p) === old(l) ? p.point : null, first: !p }; }).reverse();
  $("#log-count").textContent = `${rows.length} entries`;
  if (!rows.length) { $("#log-box").innerHTML = `<div class="empty">Nothing recorded yet.</div>`; return; }
  const item = (l, k) => {
    const s = names[l.id], isIr = l.metric === "information_ratio", f = (v) => (isIr ? fSg(v) : fNum(v));
    const what = isIr ? "info. ratio" : sharpeName(!l.superseded && isExcess(s));
    const name = s ? shortName(s.name) : l.id;
    // the note is not shown on the row: "More" opens it in the explanation sheet
    const note = l.note ? `<button type="button" class="lg-more" data-info="log-note-${k}" data-info-title="${esc(name)}" aria-haspopup="dialog" aria-expanded="false">More</button><div class="info" id="log-note-${k}"><p>${esc(l.note)}</p></div>` : "";
    return `<div class="lg rowlink ${capCls(k, 8, 5)} ${l.superseded ? "old" : ""}" data-grp="log"><span class="lg-d n mu">${dShort(l.date)}<small>${l.date.slice(0, 4)}</small></span>
      <div class="lg-b"><a class="rl" href="#/s/${esc(l.id)}"><b>${esc(name)}</b></a>${note}</div>
      <span class="lg-r"><span class="n">${isNum(l.prev) ? `${f(l.prev)} → ${f(l.point)}` : f(l.point)}</span><small>${what}${l.first ? " · first" : ""}</small></span>
      <span class="lg-v">${l.superseded ? `<span class="tagb">superseded</span>` : pill(l.verdict)}</span></div>`;
  };
  const box = $("#log-box");
  const btn = more("log", rows.length, 8, { phone: 5 });
  box.innerHTML = `${rows.map(item).join("")}${btn ? `<div class="more-wrap">${btn}</div>` : ""}`;
}
