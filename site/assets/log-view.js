// The research log: results over time, live builds, site changes and the research log, as four tabs.
import { registerView } from "./router.js";
import { $, esc, tip, more, capCls, head, card, none, pill, isNum, fNum, fSg, dShort, fmtDate, isExcess, sharpeName, shortName, VLABEL, VCOLOR } from "./lab-kit.js";
import { loadLab, loadManifest, loadRuns, loadChangelog, logRows, resultRows } from "./lab-data.js";
import { linesChart, legendToggles } from "./charts.js";
import { svg, line, text, circle, ticks } from "./viz.js";
import { failed } from "./tiles.js";
import { loadFindings, outcomeTag } from "./findings-data.js";
import { swipeTabs, tabDeck } from "./swipe-tabs.js";
import { reveal } from "./reveal.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
export const TABS = [["results", "Results"], ["entries", "Research log"], ["builds", "Live builds"], ["changes", "Site changes"]];
const RANGES = [["252", "1Y"], ["756", "3Y"], ["1260", "5Y"], ["all", "All"]];
const RESULTS_INFO = "Every test of the desk, newest first. A strategy has an entry each time its result is new or changed: the headline figure as it was measured then (Sharpe ratio, or information ratio when measured against SPY) and its test result; Passed is the word of today. Entries marked superseded were measured the old way and have since been corrected. Weak results are kept on purpose.";
const LOG_INFO = "Every test of the desk, newest first. A strategy has an entry each time its result is new or changed: the headline figure as it was measured then (before to after) and its test result; Passed is the word of today. Entries marked superseded were measured the old way and have since been corrected. Weak results are kept on purpose.";
const RUNS_INFO = "Recorded after each daily close run: the total-return Sharpe ratio (no T-bill rate taken off) of each strategy's backtest in that build, so you can see how strategies and their parameters evolve over time.";
const CHANGES_INFO = "Every commit to the repository. Tags show what changed; config and strategy changes alter results.";
const growthInfo = (bm) => `Each strategy replayed over this build's data, after costs, rebased to 1 at the start of the range. Dashed: S&amp;P 500 (${esc(bm)}). This is a simulation on the same data the strategy was designed on, not an out-of-sample test: use the leaderboard to judge a strategy.`;

const VSHORT = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails the benchmark", loses: "Loses after costs" };
const sg2 = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}`);
const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const testLink = (l) => `<a class="rv-link" href="#/research/t/${encodeURIComponent(l.id)}"><span class="rv-two">${esc(l.name)}</span></a>`;
const link = (id, name) => `<a class="rv-link" href="#/research/s/${encodeURIComponent(id)}">${esc(shortName(name))}</a>`;

/** The headline of the History page. */
export const headline = (rows, commits) => (rows.length ? count(rows.length, "research result") : commits.length ? count(commits.length, "change") : "Nothing has been recorded yet.");

// ------------------------------------------------------------------ results over time
/** `ids`: the strategies that have a page. */
export function resultsHtml(rows, ids, found = null) {
  const row = (h, i) => (h.test ? `<div class="lrow rv-res ${capCls(i, 8)}" data-grp="rv-res"><div class="rv-main"><div class="rv-nm">${testLink(h)}</div><div class="rv-sub">${fmtDate(h.date)}</div></div>${outcomeTag(found, h.outcome)}</div>` : `<div class="lrow rv-res ${capCls(i, 8)}" data-grp="rv-res"><div class="rv-main"><div class="rv-nm">${ids.has(h.id) ? link(h.id, h.name) : esc(shortName(h.name))}</div><div class="rv-sub">${fmtDate(h.date)} · ${h.old ? `<span class="tagb">superseded</span>` : `<span class="rv-v ${esc(h.verdict)}">${h.hope ? "Interesting, not proven" : esc(VSHORT[h.verdict] || h.verdict)}</span>`}</div></div><div class="n mono">${sg2(h.point)}<small>${sg2(h.lo)} to ${sg2(h.hi)}</small></div></div>`);
  const list = rows.length ? `<div class="list rv-rows">${rows.map(row).join("")}</div>${more("rv-res", rows.length, 8)}` : none("No research results recorded yet.");
  return card("Research results over time", list, { meta: `${rows.length} entries`, info: RESULTS_INFO });
}

/** The entries with a figure, oldest day first; inside a day by figure only: the entries of a day have no order. */
export const chartRows = (rows) => rows.filter((r) => isNum(r.point)).sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.point - b.point));

/**
 * Where the dots go: a column per day (spaced by rank, so that close days keep their room), the dots of one day
 * pushed sideways, evenly to both sides, just far enough not to overlap. The height is the figure. Pure.
 */
export function swarmPlan(rows, w, h) {
  const asc = chartRows(rows), days = [...new Set(asc.map((r) => r.date))];
  const lo = Math.min(0, ...asc.map((r) => r.point)), hi = Math.max(0, ...asc.map((r) => r.point)), pad = (hi - lo) * 0.07 || 0.5;
  const left = 32, right = w - 4, top = 8, bottom = h - 20;
  const y = (v) => top + ((hi + pad - v) / (hi - lo + 2 * pad)) * (bottom - top);
  const swarm = (r) => days.map((date) => {
    const placed = [];
    for (const row of asc.filter((x) => x.date === date)) {
      const cy = y(row.point);
      let off = 0;
      for (let k = 0; ; k++) {
        off = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (r * 2 + 1);
        if (!placed.some((p) => Math.hypot(p.off - off, p.cy - cy) < r * 2 + 0.5)) break;
      }
      placed.push({ row, off, cy });
    }
    return { date, placed, half: Math.max(...placed.map((p) => Math.abs(p.off))) + r + 6 };
  });
  // smaller dots when the days do not fit side by side
  let r = 4, cols = swarm(r);
  const need = () => cols.reduce((a, c) => a + c.half * 2, 0);
  while (need() > right - left && r > 2) cols = swarm((r -= 0.5));
  const spare = (right - left - need()) / Math.max(1, cols.length), squeeze = Math.min(1, (right - left) / need());
  let at = left;
  const dots = [];
  for (const c of cols) {
    const width = c.half * 2 * squeeze + Math.max(0, spare);
    c.x = at + width / 2;
    at += width;
    for (const p of c.placed) dots.push({ row: p.row, x: c.x + p.off * squeeze, y: p.cy });
  }
  return { r, y, left, right, top, bottom, days: cols.map((c) => ({ date: c.date, x: c.x })), dots, marks: ticks(lo, hi, 5) };
}

/** The chosen entry, with the name of its figure (the same rule as in the research log below). */
export function pickHtml(h, record) {
  if (!h) return "Tap a point.";
  const metric = h.metric === "information_ratio" ? "information ratio" : sharpeName(!h.old && isExcess(record));
  return `<a class="rv-link" href="#/research/s/${encodeURIComponent(h.id)}">${esc(shortName(h.name))}</a><span>${fmtDate(h.date)}</span><span>${h.old ? "superseded" : esc(VSHORT[h.verdict] || h.verdict)}</span><span>${metric} <b>${sg2(h.point)}</b> (${sg2(h.lo)} to ${sg2(h.hi)})</span>`;
}

function chartCard(rows) {
  const asc = chartRows(rows);
  if (!asc.length) return "";
  const keys = Object.keys(VLABEL).filter((v) => asc.some((r) => !r.old && r.verdict === v));
  return `<section class="well rv-chart"><h3>Entries by date</h3><div class="rv-dots" tabindex="0" role="img" aria-label="Research results by date, one point per entry. Arrow keys move through the points."></div>
    <div class="readout rv-read" aria-live="polite">Tap a point.</div>
    <div class="rv-legend">${keys.map((v) => `<span><i style="background:${VCOLOR[v]}"></i>${esc(VSHORT[v])}</span>`).join("")}${asc.some((r) => r.old) ? `<span><i class="hollow"></i>superseded</span>` : ""}</div></section>`;
}
function drawResults(box, rows, records, signal) {
  const el = $(".rv-dots", box);
  if (!el) return;
  const read = $(".rv-read", box);
  let plan = null, picked = null, size = "";
  const draw = () => {
    const w = el.clientWidth, h = el.clientHeight;
    if (!w || !h) return;
    size = `${w}x${h}`;
    plan = swarmPlan(rows, w, h);
    let out = "", end = -Infinity;
    for (const v of plan.marks) out += line(plan.left, plan.y(v), plan.right, plan.y(v), v === 0 ? "var(--faint)" : "var(--line)") + text(plan.left - 6, plan.y(v) + 4, fNum(v, 1), "end");
    for (const d of plan.days) {
      if (d.x - 22 < end) continue;
      out += text(d.x, h - 5, dShort(d.date), "middle");
      end = d.x + 26;
    }
    for (const d of plan.dots) {
      const color = d.row.old ? "var(--sec)" : VCOLOR[d.row.verdict] || "var(--sec)";
      out += d.row.old ? circle(d.x, d.y, plan.r - 0.75, "none", `stroke="${color}" stroke-width="1.5"`) : circle(d.x, d.y, plan.r, color);
    }
    const on = plan.dots.find((d) => d.row === picked);
    if (on) out += circle(on.x, on.y, plan.r + 3, "none", 'stroke="var(--text)" stroke-width="2"');
    el.innerHTML = svg(w, h, out);
  };
  // the rows are sorted again for each plan, but they are the same objects, so the choice survives a redraw
  const choose = (row) => {
    picked = row;
    read.innerHTML = pickHtml(row, row && records[row.id]);
    draw();
  };
  const under = (e) => {
    const r = el.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    let best = null, near = 22;
    for (const d of plan?.dots || []) {
      const q = Math.hypot(d.x - x, d.y - y);
      if (q <= near) { near = q; best = d; }
    }
    return best?.row || null;
  };
  el.addEventListener("click", (e) => { const row = under(e); if (row) { choose(row); reveal(read, { from: el, signal }); } }, { signal });
  el.addEventListener("keydown", (e) => {
    const list = chartRows(rows), i = list.indexOf(picked), step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
    if (e.key === "Enter" && picked) { e.preventDefault(); location.hash = `#/research/s/${encodeURIComponent(picked.id)}`; return; }
    if (!step) return;
    e.preventDefault();
    e.stopPropagation();
    choose(list[i < 0 ? 0 : (i + step + list.length) % list.length]);
  }, { signal });
  draw();
  const ro = new ResizeObserver(() => { if (`${el.clientWidth}x${el.clientHeight}` !== size) draw(); });
  ro.observe(el);
  signal.addEventListener("abort", () => ro.disconnect(), { once: true });
}

// ------------------------------------------------------------------ the research log
export function entriesHtml(rows, lab, found = null) {
  const names = Object.fromEntries((lab?.strategies || []).map((s) => [s.id, s]));
  const item = (l, k) => {
    if (l.test) return `<div class="lrow rv-lg ${capCls(k, 8, 5)}" data-grp="rv-log"><div class="rv-main">${testLink(l)}</div>
      <div class="rv-mline"><span class="rv-d mono">${dShort(l.date)}<small>${l.date.slice(0, 4)}</small></span><span class="rv-tag">${outcomeTag(found, l.outcome)}</span></div></div>`;
    const s = names[l.id], isIr = l.metric === "information_ratio", f = (v) => (isIr ? fSg(v) : fNum(v));
    const what = isIr ? "info. ratio" : sharpeName(!l.superseded && isExcess(s));
    const name = s ? shortName(s.name) : l.id;
    // the note is not shown on the row: "More" opens it in the explanation sheet
    const note = l.note ? `<button type="button" class="rv-more" data-info="rv-note-${k}" data-info-title="${esc(name)}" aria-haspopup="dialog" aria-expanded="false">More</button><div class="info" id="rv-note-${k}"><p>${esc(l.note)}</p></div>` : "";
    return `<div class="lrow rv-lg ${capCls(k, 8, 5)} ${l.superseded ? "old" : ""}" data-grp="rv-log">
      <div class="rv-main"><a class="rv-link" href="#/research/s/${encodeURIComponent(l.id)}"><span class="rv-two">${esc(name)}</span></a></div>
      <span class="n rv-fig"><span class="mono">${isNum(l.prev) ? `${f(l.prev)} → ${f(l.point)}` : f(l.point)}</span><small>${what}${l.first ? " · first" : ""}</small></span>
      <div class="rv-mline"><span class="rv-d mono">${dShort(l.date)}<small>${l.date.slice(0, 4)}</small></span><span class="rv-tag">${l.superseded ? `<span class="tagb">superseded</span>` : l.hope ? outcomeTag(found, "promising") : pill(l.verdict)}</span>${note}</div></div>`;
  };
  const body = rows.length ? `<div class="list rv-rows">${rows.map(item).join("")}</div>${more("rv-log", rows.length, 8, { phone: 5 })}` : none("Nothing recorded yet.");
  return card("Research log", body, { meta: `${rows.length} entries`, info: LOG_INFO });
}

// ------------------------------------------------------------------ live builds
export function sliceRebase(dates, lists, k, perWeek = false) {
  const days = k === "all" ? Infinity : +k;
  const n = perWeek ? Math.ceil(days / 5) : days;
  const start = Math.max(0, dates.length - n);
  return {
    dates: dates.slice(start),
    lists: lists.map((l) => {
      const s = l.slice(start);
      const b = s.find((v) => v != null);
      return s.map((v) => (v == null || !b ? null : v / b));
    }),
  };
}
const colorAt = (i) => `var(--s${(i % 8) + 1})`;
const key = (s) => `<button type="button" class="rv-key" data-line="${esc(s.name)}" aria-pressed="true"><svg width="18" height="6" viewBox="0 0 18 6" aria-hidden="true"><line x1="0" y1="3" x2="18" y2="3" stroke="${s.color}" stroke-width="2"${s.dash ? ` stroke-dasharray="${s.dash}"` : ""}/></svg>${esc(s.name)}</button>`;

/** The lines of the growth chart: the benchmark dashed, then the live strategies. */
export function growthLines(manifest) {
  return [
    { key: "benchmark", name: manifest.benchmark, color: "var(--sec)", dash: "3 4", width: 1.25 },
    ...manifest.strategies.map((s, i) => ({ key: s.id, name: shortName(s.name), color: colorAt(i), width: 1.5 })),
  ];
}
/** One series per live strategy: its backtest Sharpe on every run day. */
export function runSeries(manifest, hist) {
  const dates = [...new Set(hist.map((h) => h.date))].sort();
  return {
    dates,
    series: (manifest?.strategies || []).map((s, i) => ({ name: shortName(s.name), color: colorAt(i), values: dates.map((dt) => hist.find((h) => h.date === dt && h.strategy_id === s.id)?.sharpe ?? null) })),
  };
}

function drawBuilds(box, manifest, hist, signal) {
  const ps = manifest?.portfolio?.series;
  const runs = runSeries(manifest, hist);
  const growth = ps?.dates?.length
    ? `<div class="seg rv-range" role="group" aria-label="Range">${RANGES.map(([k, l]) => `<button type="button" data-k="${k}" aria-pressed="${k === "all"}"><span>${l}</span></button>`).join("")}</div><div class="plot rv-growth"></div><div class="rv-keys">${growthLines(manifest).map(key).join("")}</div>`
    : none("The data for this strategy is not in this build.");
  const perRun = runs.dates.length < 2 || !manifest ? none("Appears after the second daily run.") : `<div class="plot rv-runs"></div><div class="rv-keys">${runs.series.map(key).join("")}</div>`;
  box.innerHTML = `<div class="rv-builds">${card("Growth of $1 in this build's backtest", growth, { info: growthInfo(manifest?.benchmark || "SPY"), cls: "rv-c1" })}${card("Backtest Sharpe per run", perRun, { info: RUNS_INFO, cls: "rv-c2" })}</div>`;

  const g = $(".rv-growth", box);
  if (g) {
    const lines = growthLines(manifest);
    const at = (k) => {
      const r = sliceRebase(ps.dates, lines.map((l) => ps[l.key] || []), k, true);
      return { x: r.dates, series: lines.map((l, i) => ({ ...l, values: r.lists[i] })) };
    };
    const chart = linesChart(g, { ...at("all"), xKind: "date", fmt: (v) => `${v.toFixed(2)}×`, label: "Growth of $1 in this build's backtest", signal });
    legendToggles($(".rv-c1", box), chart, { signal });
    $(".rv-range", box).addEventListener("click", (e) => {
      const b = e.target.closest("button[data-k]");
      if (!b) return;
      box.querySelectorAll(".rv-range button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      chart.redraw(at(b.dataset.k));
    }, { signal });
  }
  const r = $(".rv-runs", box);
  if (r) {
    const chart = linesChart(r, { x: runs.dates, xKind: "date", series: runs.series, fmt: (v) => v.toFixed(2), label: "Backtest Sharpe per run", signal });
    legendToggles($(".rv-c2", box), chart, { signal });
  }
}

// ------------------------------------------------------------------ site changes
export function changesHtml(commits) {
  const body = commits.length ? `<div class="rv-commits">${commits.map((c, i) => `<div class="rv-commit ${capCls(i, 10)}" data-grp="rv-com"><span class="rv-rail"></span><div class="rv-main">
      <div class="rv-subject">${esc(c.subject)}</div>
      <div class="rv-cmeta mono"><span>${fmtDate(c.date.slice(0, 10))}</span><a href="${REPO}/commit/${esc(c.full_sha)}" target="_blank" rel="noopener">${esc(c.sha)}</a>${(c.tags || []).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}</div>
    </div></div>`).join("")}</div>${more("rv-com", commits.length, 10)}` : none("No history in this build.");
  return card("Changes", body, { info: CHANGES_INFO });
}

// ------------------------------------------------------------------ the view
async function open(el, { tab }, ctx) {
  ctx.setHead({ title: "Log" });
  const [found, lab, manifest, hist, commits] = await Promise.all([loadFindings(), loadLab().catch(() => null), loadManifest().catch(() => null), loadRuns().catch(() => []), loadChangelog().catch(() => [])]);
  if (ctx.signal.aborted) return;
  if (!lab && !manifest && !commits.length) { el.innerHTML = failed("No research results in this build yet."); return; }
  const data = lab || { strategies: [] };
  const rows = resultRows(data, found), log = logRows(data, found);
  const ids = new Set([...(manifest?.strategies || []), ...(data.strategies || [])].map((s) => s.id));
  const records = Object.fromEntries((data.strategies || []).map((s) => [s.id, s]));
  // both marks on a wide screen; a phone's head has room for the one that concerns the open part
  const setTags = (part) => {
    const builds = part === "builds";
    const tags = [
      data.benchmark_synthetic ? tip("SPY and QQQ prices are synthetic in this build, so excess returns and every relative figure are not real.", "Synthetic benchmark", { title: "Synthetic benchmark", cls: `tag${builds && manifest?.synthetic ? " rv-tag2" : ""}` }) : "",
      manifest?.synthetic ? `<span class="synth${!builds && data.benchmark_synthetic ? " rv-tag2" : ""}">Synthetic data</span>` : "",
    ].filter(Boolean);
    ctx.setHead({ title: "Log", tags });
  };

  let now = TABS.some(([k]) => k === tab) ? tab : "results";
  if (tab && tab !== now) ctx.replace("#/research/log");
  el.innerHTML = `<p class="say">${headline(rows, commits)}</p>
    <div class="pills rv-tabs" data-swipe-tabs role="group" aria-label="Part of the log">${TABS.map(([k, l]) => `<button type="button" class="pill" data-t="${k}" aria-pressed="${k === now}">${l}</button>`).join("")}</div>
    <div class="rv-body" data-swipe-body></div>`;
  const body = $(".rv-body", el);
  // each part is drawn once and kept, so that its neighbour can come in under a finger
  const deck = tabDeck(body, TABS.map(([k]) => k), (box, part, signal) => {
    if (part === "results") {
      box.innerHTML = `${chartCard(rows)}${resultsHtml(rows, ids, found)}`;
      drawResults(box, rows, records, signal);
    } else if (part === "entries") box.innerHTML = entriesHtml(log, data, found);
    else if (part === "builds") drawBuilds(box, manifest, hist, signal);
    else box.innerHTML = changesHtml(commits);
  }, { signal: ctx.signal });
  const show = () => { setTags(now); deck.show(now); };
  show();
  swipeTabs(el, { signal: ctx.signal, deck }); // it also keeps the chosen part in sight on the bar
  $(".rv-tabs", el).addEventListener("click", (e) => {
    const b = e.target.closest("button[data-t]");
    if (!b || b.dataset.t === now) return;
    now = b.dataset.t;
    el.querySelectorAll(".rv-tabs button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    ctx.replace(now === "results" ? "#/research/log" : `#/research/log/${now}`);
    show();
  }, { signal: ctx.signal });
}

export function initLog() {
  registerView({
    match: (parts) => (parts[0] === "research" && parts[1] === "log" && parts.length <= 3 ? { tab: parts[2] } : null),
    open,
  });
}
