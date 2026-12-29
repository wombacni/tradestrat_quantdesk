// The Research board. Tiles stand in the order of the phone; `at` places them on the laptop's 12 columns.
// Long texts sit behind an (i).
import { registerBoard } from "./router.js";
import { tile, rowLink } from "./tiles.js";
import { viz } from "./viz.js";
import {
  esc, tip, isNum, VLABEL, VORDER, VCOLOR, STAGES, STAGE_LABEL, PIPELINE_EXPLAIN, AUDIT, adviceBy, shortName, infoBtn, dotRange, dShort, dLong, checksOf,
} from "./lab-kit.js";
import { loadLab, rowsOf, headlineOf, closestOf, factsOf, mapPoints, corrModel, logRows, newestOf, axisOf, tradable, figText } from "./lab-data.js";
import { mapTile, corTile, ideasTile, logDays, logTile } from "./charts-research.js";
import { loadFindings, tested, outcomeTag } from "./findings-data.js";

const LIST = "#/research/list";
const toStrategy = (id) => `#/research/s/${encodeURIComponent(id)}`;
const nothing = (text) => `<p class="d-none">${text}</p>`;
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// ------------------------------------------------------------------ headline
function leadHtml(lab, strats, nVar, found) {
  const best = closestOf(strats)[0];
  // every test of the desk counts, also those without a strategy page; without the list the strategies alone
  const n = tested(found).length, passed = found?.counts.passed || 0, hope = found?.counts.promising || 0;
  const h1 = n ? `${n} tests so far, ${passed ? `${passed} passed` : "none has passed"}${hope ? `, ${hope} ${hope === 1 ? "looks" : "look"} interesting` : ""}.` : headlineOf(strats, nVar).h1;
  const href = n ? "#/research/tests" : best ? toStrategy(best.s.id) : LIST;
  const facts = factsOf(lab);
  // the newest result of all, also of a test without a strategy page
  const last = found?.last > facts.last ? `Last result ${dLong(found.last)}` : facts.lastText;
  const synth = lab.benchmark_synthetic
    ? tip("SPY and QQQ prices are synthetic in this build, so excess returns and every relative figure are not real.", "Synthetic benchmark", { title: "Synthetic benchmark", cls: "tag rb-synth" })
    : "";
  return `<div class="lead wide rb-lead">${synth}<h1><a href="${href}">${esc(h1)}</a></h1>
    ${passed && found.passed_note ? `<p class="rb-word">${esc(found.passed_note)}</p>` : ""}
    <p class="rb-facts"><span>${esc(last)}</span>${infoBtn("rb-facts", "About these results")}</p>
    <div class="info" id="rb-facts">${facts.facts.map((f) => `<p>${f}</p>`).join("")}</div></div>`;
}

// ------------------------------------------------------------------ tiles
/** On the filled tile every verdict colour is the same ink, so the five are told apart by its strength. */
const onFill = (pct) => `color-mix(in srgb, var(--text) ${pct}%, transparent)`;
const VSHADE = { pass: "var(--text)", inconclusive: onFill(72), no_edge: onFill(52), lags_benchmark: onFill(34), loses: onFill(18) };

/** The board's one filled tile: the results once a strategy has passed (or nothing is open), else the closest one. */
const filledKey = (strats) => (strats.some((s) => s.verdict === "pass") || !closestOf(strats)[0] ? "results" : "closest");

function resultsTile(strats) {
  const filled = filledKey(strats) === "results", color = filled ? VSHADE : VCOLOR;
  const count = Object.fromEntries(VORDER.map((v) => [v, strats.filter((s) => s.verdict === v).length]));
  const total = VORDER.reduce((a, v) => a + count[v], 0) || 1;
  const share = (v) => `${Math.round((count[v] / total) * 100)}%`;
  let first = true;
  const units = VORDER.map((v) => Array.from({ length: count[v] }, (_, i) => {
    const gap = !i && !first;
    first = false;
    return `<i${gap ? ' class="g"' : ""} style="background:${color[v]}"></i>`;
  }).join("")).join("");
  // all five, also the empty ones (not links)
  const legend = VORDER.map((v) => {
    const tag = count[v] ? "a" : "div";
    return `<${tag}${count[v] ? ` href="${LIST}/result/${v}" aria-label="${VLABEL[v]}: ${count[v]}, ${share(v)}"` : ""}><b class="mono">${count[v]}<small>${share(v)}</small></b><span><i class="dot" style="background:${color[v]}"></i>${VLABEL[v]}</span></${tag}>`;
  }).join("");
  return tile({
    key: "results", title: "Full backtests", size: "wide", phone: [2, 2], at: [1, 1], cls: filled ? "high signal" : "high", href: `${LIST}/result`,
    label: `Strategies with a full backtest: ${count.pass} of ${strats.length} passed, ${VORDER.map((v) => `${VLABEL[v]} ${count[v]}, ${share(v)}`).join("; ")}`,
    right: `<span class="mono">${count.pass} of ${strats.length} passed</span>`,
    body: `<div class="units" aria-hidden="true">${units}</div><div class="rb-cells rb-five" style="--n:${VORDER.length}">${legend}</div>`,
  });
}

/** The newest entries of the knowledge base: every test, also those without a strategy page. */
function latestTile(found) {
  const rows = tested(found).slice(0, 8), n = tested(found).length, passed = found?.counts.passed || 0;
  const right = `${n} tests · ${passed ? `${passed} passed` : "none passed"}`;
  const t = tile({
    key: "latest", title: "Latest results", size: "large", phone: [2, 6], at: [1, 3], href: "#/research/tests",
    label: `Latest results of ${right}`, right,
    body: rows.length ? `<div class="rows rb-latest">${rows.map((r) => rowLink({
      href: `#/research/t/${encodeURIComponent(r.id)}`,
      label: `${dShort(r.date)}, ${r.title}: ${r.plain}`,
      body: `<span class="d mono">${dShort(r.date)}</span><span class="tx"><b>${esc(r.title)}</b><small>${esc(r.plain)}</small></span>${outcomeTag(found, r.outcome)}`,
    })).join("")}</div>` : nothing("The list of tests is not in this build."),
  });
  return t.replace("--w:6", "--w:12");
}

function stageTile(strats) {
  const count = Object.fromEntries(STAGES.map((x) => [x, strats.filter((s) => s.stage === x).length]));
  const steps = STAGES.filter((s) => s !== "retired");
  return tile({
    key: "stage", title: "Pipeline", size: "wide", phone: [2, 2], at: [7, 1], href: `${LIST}/stage`,
    label: `Research pipeline, strategies per stage: ${STAGES.map((s) => `${STAGE_LABEL[s]} ${count[s]}`).join(", ")}`,
    right: `${infoBtn("rb-pipe", "Research pipeline")} <a class="rb-ret" href="${LIST}/stage/retired">${count.retired} retired</a>`,
    body: `<ol class="rb-flow">${steps.map((s) => `<li class="${count[s] ? "on" : ""}"><a href="${LIST}/stage/${s}" aria-label="${STAGE_LABEL[s]}: ${count[s]}"><b class="mono">${count[s]}</b><span>${STAGE_LABEL[s]}</span></a></li>`).join("")}</ol><div class="info" id="rb-pipe"><p>${PIPELINE_EXPLAIN}</p></div>`,
  });
}

/** The marks a figure must not be read without. */
const marks = (s) => (!tradable(s) ? ["not tradable"] : [s.metric === "information_ratio" ? "IR" : "", s.in_sample ? "in sample" : "", s.metric !== "information_ratio" && s.sharpe_basis !== "excess" ? "total" : ""].filter(Boolean));

function forestTile(strats) {
  const list = strats.slice(0, 9);
  // one axis over the rows on the tile (zero included), so that their ranges get the width
  const axis = axisOf(list.filter((s) => tradable(s) && isNum(s.point)).map((s) => ({ point: s.point, lo: s.lo, hi: s.hi })));
  const passed = strats.filter((s) => s.verdict === "pass").length;
  const body = `<div class="rows rb-forest">${list.map((s) => rowLink({
    href: toStrategy(s.id),
    label: [shortName(s.name), tradable(s) ? `${s.metric === "information_ratio" ? "information ratio" : "Sharpe ratio"} ${figText(s)}` : "", ...marks(s), VLABEL[s.verdict]].filter(Boolean).join(", "),
    body: `<span class="nm">${esc(shortName(s.name))}</span><span class="rb">${tradable(s) ? dotRange(s, ...axis) : ""}</span><span class="n mono">${figText(s)}${marks(s).map((m) => `<small>${m}</small>`).join("")}</span>`,
  })).join("")}</div>`;
  const t = tile({
    key: "forest", title: "Strategies", size: "large", phone: [2, 7], at: [1, 7], href: LIST,
    label: `Strategies by credibility, ${passed ? `${passed} passed` : "none proven"}`,
    right: `${passed ? `${passed} passed` : "none proven"} · by credibility`, body,
  });
  return t.replace("--h:4", "--h:6");
}

// short names of the checks of checksOf(), at most three words
const CHECK = { zero: "Above zero", base: "Beats unchanged", range: "95% range", cost: "Double cost", dsr: "Deflated 0.95", t: "t of 2", later: "Later years", tradable: "Tradable", settings: "Settings" };

function closestTile(lab, strats, nVar) {
  const best = closestOf(strats)[0];
  const passed = strats.filter((s) => s.verdict === "pass").length;
  const head = { key: "closest", title: "Strongest not passed", size: "medium", phone: [2, 3], at: [7, 7] };
  if (!best) return tile({ ...head, body: nothing("No open record") });
  const s = best.s, checks = checksOf(s);
  const { lede } = headlineOf(strats, nVar);
  return tile({
    ...head, href: toStrategy(s.id), cls: filledKey(strats) === "closest" ? "signal" : "",
    label: `Strongest not passed: ${shortName(s.name)}. ${best.fails.length} of ${best.n} checks of the proof fall short.`,
    right: `${passed ? `${passed} passed` : "none proven"} ${infoBtn("rb-lede", "Strongest not passed")}`,
    body: `<p class="rb-best">${esc(shortName(s.name))}</p>
      <ul class="rb-checks">${checks.map((c) => `<li class="${c.ok ? "ok" : "no"}"><i aria-hidden="true">${c.ok ? "✓" : "✕"}</i><span class="sr">${c.ok ? "met: " : "missed: "}</span><span>${CHECK[c.key]}</span><b class="mono">${esc(c.value)}</b></li>`).join("")}</ul>
      <div class="info" id="rb-lede"><p>${esc(lede)}</p></div>`,
  });
}

function mapBox(lab, strats) {
  const m = mapPoints(lab);
  const best = closestOf(strats)[0]?.s;
  const refs = m.points.filter((p) => p.hollow).map((p) => p.id);
  return tile({
    key: "map", title: "Return and risk", size: "medium", phone: [1, 3], at: [10, 7], cls: "deep", href: "#/research/map",
    label: `Return and risk: ${m.points.length} points${refs.length ? `, with ${refs.join(" and ")}` : ""}${best ? `; highlighted ${shortName(best.name)}` : ""}`,
    body: m.points.length ? viz((w, h) => mapTile(w, h, m.points, best?.id, "CAGR against annual volatility")) : nothing("No statistics to plot."),
  });
}

function correlationTile(lab) {
  const c = corrModel(lab);
  const said = c.hi ? `: most alike ${c.nameAt(c.hi.a)} and ${c.nameAt(c.hi.b)}, least alike ${c.nameAt(c.lo.a)} and ${c.nameAt(c.lo.b)}` : "";
  return tile({
    key: "correlation", title: "Correlation", size: "medium", phone: [1, 3], at: [1, 13], href: "#/research/correlation",
    label: `Correlation of ${c.order?.length || 0} strategies${said}`,
    body: c.empty ? nothing(c.empty) : viz((w, h) => corTile(w, h, c.vals, "Correlation matrix of daily returns")),
  });
}

/** The strategies tested last, whichever they are: a new record moves in by itself. */
function ideasBox(lab) {
  const list = newestOf(lab, null, 13);
  return tile({
    key: "ideas", title: "New ideas", size: "large", phone: [2, 5], at: [4, 13], href: "#/research/ideas",
    label: `New ideas: the ${list.length} strategies tested last, Sharpe ratio before and later`,
    right: list.length ? `newest ${dShort(list[0].date)}` : "",
    body: list.length ? `<p class="rb-key">Tested last <span><i class="rb-before"></i>before</span><span><i class="rb-later"></i>later</span></p>${viz((w, h) => ideasTile(w, h, list, "Sharpe above the T-bill of each strategy, before and later"))}` : nothing("No strategy was measured before and later."),
  });
}

function auditTile(strats) {
  const keys = Object.keys(AUDIT);
  const count = Object.fromEntries(keys.map((a) => [a, strats.filter((s) => s.audit?.verdict === a).length]));
  const byLead = strats.filter((s) => s.audit && adviceBy(s.audit) === "Lead").length;
  const color = { improve: "var(--text)", hold: "var(--sec)", retire: "var(--faint)" };
  return tile({
    key: "audit", title: "Advice", right: byLead ? `${byLead} by the lead` : "", size: "wide", phone: [2, 2], at: [7, 11], href: `${LIST}/audit`,
    label: `Advice of the audit and the lead: ${keys.map((a) => `${a} ${count[a]}`).join(", ")}${byLead ? `, of these ${byLead} by the lead` : ""}`,
    body: `<div class="rb-bar" aria-hidden="true">${keys.filter((a) => count[a]).map((a) => `<i style="flex:${count[a]};background:${color[a]}"></i>`).join("")}</div>
      <div class="rb-cells" style="--n:${keys.length}">${keys.map((a) => `<a href="${LIST}/audit/${a}" aria-label="${cap(a)}: ${count[a]}"><b class="mono">${count[a]}</b><span><i class="dot" style="background:${color[a]}"></i>${cap(a)}</span></a>`).join("")}</div>`,
  });
}

function logTileBox(lab, found) {
  const rows = logRows(lab, found);
  const days = logDays(rows);
  const old = rows.filter((l) => l.superseded).length;
  return tile({
    key: "log", title: "Log", size: "medium", phone: [2, 2], at: [10, 13], href: "#/research/log",
    label: `Research log: ${rows.length} entries${days.length ? `, ${dShort(days[0].date)} to ${dShort(days.at(-1).date)}` : ""}${old ? `, ${old} superseded, drawn dimmed` : ""}`,
    right: `<span class="mono">${rows.length}</span> entries`,
    body: days.length ? viz((w, h) => logTile(w, h, days, dShort, "Research log entries per day, by test result")) : nothing("Nothing recorded yet."),
  });
}

// ------------------------------------------------------------------ the board
const UNAVAILABLE = `<div class="grid"><div class="fail" role="status"><p>The research results of this build are not available. They are written by <code>python -m quantdesk.pipeline</code> from <code>history/snapshots/</code>.</p><button type="button" class="pill" data-retry>Try again</button></div></div>`;

export function initResearchBoard() {
  registerBoard("research", {
    path: "#/research",
    title: "Research",
    async render(root) {
      const [lab, found] = await Promise.all([loadLab().catch(() => null), loadFindings()]);
      const all = rowsOf(lab).map((r) => r.s);
      const strats = all.filter((s) => !s.variant_of), nVar = all.length - strats.length;
      if (!lab) { root.innerHTML = UNAVAILABLE; return; }
      if (!strats.length) { root.innerHTML = `${leadHtml(lab, strats, nVar, found)}${UNAVAILABLE}`; return; }
      root.innerHTML = `${leadHtml(lab, strats, nVar, found)}<div class="grid">${[
        resultsTile(strats), latestTile(found), stageTile(strats), forestTile(strats), closestTile(lab, strats, nVar), mapBox(lab, strats),
        correlationTile(lab), ideasBox(lab), auditTile(strats), logTileBox(lab, found),
      ].join("")}</div>`;
    },
  });
}
