// QuantDesk: hash router + Strategies and History views. Market lives in market.js.
import { lineChart, cssVar, fmtDate } from "./charts.js";
import { $, $$, getJSON, pct, sgnPct, num, fix1, cls, esc, stat, head, bindInfo, seg, bindSeg, spark, heatStyle, barList, haptic, chips, dotRange, pageHead } from "./util.js";
import { marketView, marketFind, marketKeys } from "./market.js";
import { startGlobe } from "./globe.js";
import { initExchangeList } from "./exchange-list.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
const FAMILY = { pairs: "Pairs", pairs_auto: "Pairs", trend_pullback: "Momentum", opening: "Opening", qullamaggie: "Swing", meanrev_index: "Reversal", residual_reversal: "Reversal" };
const STATUS = { research: "Research", testing: "Testing", paper: "Paper", live: "Live", retired: "Retired" };
const RANGES = [["252", "1Y"], ["756", "3Y"], ["1260", "5Y"], ["all", "All"]];

let manifest = null;
const series = (i) => cssVar(`--s${(i % 8) + 1}`);
const colorOf = (id) => series(Math.max(0, manifest.strategies.findIndex((s) => s.id === id)));
const shortName = (n) => n.split("·").pop().trim();
const nameOf = (t) => manifest?.names?.[t] || t;
const legs = (pair) => pair.split("/").map(nameOf).join(" / ");
const statusTag = (s) => `<span class="status-tag">${STATUS[s] || "Research"}</span>`;

function sliceRebase(dates, lists, k, perWeek = false) {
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

// ------------------------------------------------------------------ strategies list
const VSHORT = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails the benchmark", loses: "Loses after costs" };
const MET = { sharpe: "Sharpe ratio", information_ratio: "Information ratio" };
const sg2 = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(2)}`);
const liveIds = () => new Set((manifest?.strategies || []).map((s) => s.id));

/** Shared axis for the dot-and-range graphic across rows. */
function axisOf(items) {
  const lo = Math.min(0, ...items.map((e) => e.lo ?? e.point)), hi = Math.max(0, ...items.map((e) => e.hi ?? e.point));
  const pad = (hi - lo) * 0.08 || 0.2;
  return [lo - pad, hi + pad];
}
const zeroPos = (lo, hi) => ((0 - lo) / (hi - lo)) * 100;
const oneLine = (e) => `${VSHORT[e.verdict]}${e.double_cost != null ? ` · ${sg2(e.double_cost)} at double cost` : ""}`;

async function strategies(view) {
  const lab = await getJSON("data/lab.json").catch(() => ({ strategies: [] }));
  const ev = lab.strategies || [], live = liveIds();
  const notYet = (manifest?.strategies || []).filter((s) => !ev.some((e) => e.id === s.id));
  const n = ev.length, pass = ev.filter((e) => e.verdict === "pass").length;
  const h1 = n === 0 ? "No strategy has been tested on the large data set yet." : pass === 0 ? `No strategy has shown a reliable edge yet. ${n} tested on unseen years, after costs.` : `${pass} of ${n} tested strategies passed on unseen years, after costs.`;
  const [amin, amax] = axisOf(ev);
  const p = manifest?.portfolio;
  view.innerHTML = `
    ${pageHead({ h1: esc(h1), wide: true, meta: manifest?.synthetic ? '<span class="synth">Synthetic data</span>' : "" })}
    <div class="narrow"><section class="pane" aria-label="Evidence">
      <div class="ph"><h2>Evidence</h2><span class="r">scored on unseen years, after costs</span><button class="info-btn" data-info="info-ev" aria-label="Explain">i</button></div>
      <div class="info" id="info-ev"><b>Dot</b> = the result on years the strategy never saw. <b>Line</b> = the 95% range: if it covers zero, luck explains the result as well as skill. <b>Tick</b> = zero, no edge. <b>Sharpe ratio</b> = return per unit of risk (zero means no gain; above about 0.5 is decent). Rows tagged <b>vs SPY</b> show the <b>information ratio</b>: the same measure for what the strategy earned beyond simply holding the S&amp;P 500 (SPY); zero means no better than holding SPY. <b>At double cost</b> = the same figure if trading costs were twice as high. Weak results stay on this list on purpose.</div>
      <div class="rows">${ev.map((e) => {
        const inner = `<span class="nm">${esc(shortName(e.name))}${e.benchmark ? `<span class="tagb">vs ${esc(e.benchmark)}</span>` : ""}<small>${esc(oneLine(e))}</small></span><span>${dotRange(e, amin, amax)}</span><span class="n" title="${MET[e.metric]}">${sg2(e.point)}</span>`;
        return live.has(e.id) ? `<a class="st" href="#/s/${e.id}">${inner}</a>` : `<div class="st">${inner}</div>`;
      }).join("")}${notYet.map((s) => `<a class="st none" href="#/s/${s.id}"><span class="nm">${esc(shortName(s.name))}<small>Not yet evaluated on the large data set</small></span><span></span><span class="n">–</span></a>`).join("")}</div>
      ${n ? `<div class="legendline"><span>● result</span><span>— 95% range</span><span>| zero = no edge</span><span>Sharpe ratio; vs SPY: information ratio</span></div>` : ""}
    </section>
    ${manifest ? `<section class="card mt">${head("Growth of $1 in this build's backtest", { right: seg("pf-range", RANGES, "all", true), info: `Each strategy replayed over this build's data, after costs, rebased to 1 at the start of the range. Dashed: S&P 500 (${manifest.benchmark}). This is a simulation on the same data the strategy was designed on, not an out-of-sample test: use the Evidence list above to judge a strategy. Strategies with only a few weeks of intraday data are short lines.` })}<div id="pf-chart"></div></section>
    <details class="pane more mt"><summary>Correlation between strategies</summary><div class="scroll-x" id="pf-corr"></div></details>` : ""}</div>`;
  bindInfo(view);
  if (!manifest) return;
  const ps = p.series;
  const lines = [
    { key: "benchmark", name: manifest.benchmark, color: cssVar("--mute"), dash: "3 4", width: 1.25 },
    ...manifest.strategies.map((s) => ({ key: s.id, name: shortName(s.name), color: colorOf(s.id), width: 1.5 })),
  ];
  const draw = (k) => {
    const r = sliceRebase(ps.dates, lines.map((l) => ps[l.key]), k, true);
    lineChart($("#pf-chart"), { dates: r.dates, height: 280, yFormat: (v) => `${v.toFixed(2)}×`, series: lines.map((l, i) => ({ ...l, values: r.lists[i] })) });
  };
  draw("all");
  bindSeg("pf-range", draw);
  const { ids, matrix } = manifest.correlation;
  const nm = (id) => shortName(manifest.strategies.find((s) => s.id === id)?.name || id);
  $("#pf-corr").innerHTML = `<table class="heat"><thead><tr><th></th>${ids.map((id) => `<th><span class="dot" style="background:${colorOf(id)}"></span></th>`).join("")}</tr></thead><tbody>${
    matrix.map((row, i) => `<tr><td class="lbl"><span class="dot" style="background:${colorOf(ids[i])};margin-right:6px"></span>${esc(nm(ids[i]))}</td>${row.map((v) => `<td style="${heatStyle(v, 1)}">${num(v)}</td>`).join("")}</tr>`).join("")
  }</tbody></table>`;
}

// ------------------------------------------------------------------ strategy detail
const STABS = [["perf", "Performance"], ["signals", "Signals"], ["setup", "Setup"], ["research", "Research"], ["returns", "Returns"]];

async function strategy(view, id, tab = "perf") {
  const d = await getJSON(`data/strategies/${id}.json`);
  const lab = await getJSON("data/lab.json").catch(() => ({ strategies: [] }));
  const e = (lab.strategies || []).find((x) => x.id === id);
  if (!STABS.some(([k]) => k === tab)) tab = "perf";
  const m = d.metrics, color = colorOf(id);
  view.innerHTML = `
    ${pageHead({ crumb: `<a href="#/strategies">Strategies</a> / ${FAMILY[d.family] || d.family}`, h1: `<span class="title-row"><span class="dot" style="background:${color};width:12px;height:12px"></span>${esc(shortName(d.name))}</span>`, meta: statusTag(d.status), wide: true })}
    <div class="stackv">
      ${evidence(e, d)}
      ${d.summary ? `<section class="card"><div class="how"><span class="how-k">How it works</span><p>${esc(d.summary)}</p>${d.intraday ? `<span class="how-tag">Intraday · flat overnight</span>` : ""}</div></section>` : ""}
      <section class="card">${head("Backtest in this build", { meta: `${fmtDate(m.start)} – ${fmtDate(m.end)}`, info: `This strategy replayed over this build's data, after ${d.cost_bps} bps costs per unit of turnover. It is a simulation on the data the strategy was designed on, not a test on unseen years: for that, see Evidence above. CAGR = average yearly growth; Sharpe ratio = return per unit of risk; max drawdown = the worst fall from a peak.` })}
        <div class="stats">
          ${stat("CAGR", pct(m.cagr), `${d.benchmark} ${pct(d.benchmark_metrics.cagr)}`, { klass: cls(m.cagr) })}
          ${stat("Sharpe ratio", num(m.sharpe), `Sortino ${num(m.sortino)}`)}
          ${stat("Max drawdown", pct(m.max_drawdown), `Calmar ${num(m.calmar)}`, { klass: "down" })}
          ${stat("Volatility", pct(m.vol), `in the market ${pct(m.time_in_market, 0)} of the time`)}
        </div></section>
    </div>
    ${seg("st-tabs", STABS, tab, false, "page")}
    <div id="st-body" class="mt"></div>`;
  bindInfo(view);
  bindSeg("st-tabs", (k) => { history.replaceState(null, "", `#/s/${id}/${k}`); renderTab(d, k); });
  renderTab(d, tab);
}

/** Evidence block: verdict sentence, dot-and-range graphic, plain-language figures, caveats, how it changed. */
function evidence(e, d) {
  if (!e) {
    return `<section class="pane" aria-label="Evidence"><div class="ph"><h2>Evidence</h2><span class="r">scored on unseen years, after costs</span></div>
      <div class="ev"><p class="verdict">Not yet evaluated on the large data set.</p><p class="muted" style="margin:0;max-width:60ch">No result on years the strategy never saw is on file for it yet. The backtest figures below were measured on the data it was designed on, so they say little about the future.</p></div></section>`;
  }
  const [a, b] = axisOf([e]);
  const metric = MET[e.metric] || "Result";
  const hist = e.history || [];
  const f = (k, v, s = "") => `<div><div class="k">${k}</div><div class="v">${v}</div>${s ? `<div class="s">${s}</div>` : ""}</div>`;
  const changed = hist.length > 1
    ? `<div class="sub-h"><h3>How this result changed</h3></div><div class="chgs">${hist.slice().reverse().map((h) => `<div class="chg"><span class="muted">${fmtDate(h.date)}</span><span class="n" style="text-align:left">${sg2(h.point)} <span class="muted">(${sg2(h.lo)} to ${sg2(h.hi)})</span></span><span class="verdict-tag ${h.verdict}">${VSHORT[h.verdict] || h.verdict}</span></div>`).join("")}</div>
       ${hist.length > 2 ? `<div class="chart-s">${spark(hist.map((h) => h.point), "var(--ink)", 36)}</div>` : ""}`
    : `<p class="muted" style="margin:16px 0 0;font-size:13.5px">First recorded ${fmtDate(hist[0]?.date || e.run_date)}. This list shows how the figure changes as the research continues.</p>`;
  return `<section class="pane" aria-label="Evidence"><div class="ph"><h2>Evidence</h2><span class="r">scored on unseen years, after costs</span><button class="info-btn" data-info="info-evd" aria-label="Explain">i</button></div>
    <div class="info" id="info-evd"><b>Result</b> = measured on years the strategy never saw. <b>95% range</b> = how far luck alone could move it: if it covers zero, the result is not distinguishable from nothing. <b>Sharpe ratio</b> = return per unit of risk. <b>Information ratio</b> = the same for the gain beyond simply holding ${esc(e.benchmark || "the benchmark")}. <b>Costs doubled</b> = the same figure if trading costs were twice as high. <b>Variants tried</b> = how many settings were tested; the more were tried, the easier it is to find a lucky one. <b>Deflated Sharpe</b> = the chance the result is real after counting those variants; 0.95 or more is convincing. The Research tab below runs the same kind of test on this build's smaller data set.</div>
    <div class="ev"><p class="verdict">${esc(e.verdict_text)}</p>
      ${dotRange(e, a, b, true)}<div class="axl"><span style="left:${zeroPos(a, b).toFixed(1)}%;transform:translateX(-${zeroPos(a, b) < 14 ? 6 : zeroPos(a, b) > 86 ? 94 : 50}%)">0 = no edge</span></div>
      <div class="facts">
        ${f(metric + (e.benchmark ? ` vs ${esc(e.benchmark)}` : ""), sg2(e.point), "on unseen years")}
        ${f("95% range", `${sg2(e.lo)} to ${sg2(e.hi)}`, "luck alone could explain this much")}
        ${f("With costs doubled", e.double_cost == null ? "–" : sg2(e.double_cost), e.double_cost == null ? "not computed" : "same figure at twice the cost")}
        ${f("Variants tried", e.n_trials ?? "–", "settings tested before this one was chosen")}
        ${f("Deflated Sharpe", e.deflated_sharpe == null ? "–" : e.deflated_sharpe < 0.005 ? "<0.01" : num(e.deflated_sharpe), "chance it is real after those variants; 0.95+ is convincing")}
        ${f("Unseen years", e.period ? `${e.period[0].slice(0, 4)}–${e.period[1].slice(0, 4)}` : "–", e.period ? `${fmtDate(e.period[0])} to ${fmtDate(e.period[1])}` : "")}
        ${f("Source", `<span style="font:500 15px var(--font)">${esc(e.source)}</span>`, `run ${fmtDate(e.run_date)}`)}
      </div>
      ${e.caveats.length ? `<ul class="caveats">${e.caveats.map((c) => `<li>${esc(c)}</li>`).join("")}</ul>` : ""}
      ${changed}</div></section>`;
}

function renderTab(d, tab) {
  const root = $("#st-body");
  const color = colorOf(d.id);
  const s = d.series;
  if (tab === "perf") {
    root.innerHTML = `
      <div class="card">${head("Growth of $1", { right: seg("st-range", RANGES, "all", true), info: `Net of ${d.cost_bps} bps costs per unit of turnover. Dashed: ${d.benchmark}.` })}<div id="st-eq"></div></div>
      <div class="split mt">
        <div class="card">${head("Drawdown")}<div id="st-dd"></div></div>
        <div class="card">${head("Rolling Sharpe", { meta: "6 months" })}<div id="st-rs"></div></div>
      </div>`;
    const draw = (k) => {
      const r = sliceRebase(s.dates, [s.equity, s.benchmark], k);
      lineChart($("#st-eq"), { dates: r.dates, height: 280, endLabels: true, legend: false, yFormat: (v) => `${v.toFixed(2)}×`,
        series: [{ name: shortName(d.name), values: r.lists[0], color }, { name: d.benchmark, values: r.lists[1], color: cssVar("--ink-3"), dash: "3 4", width: 1.25 }] });
    };
    draw("all");
    bindSeg("st-range", draw);
    lineChart($("#st-dd"), { dates: s.dates, height: 170, legend: false, yFormat: (v) => pct(v, 0), series: [{ name: "Drawdown", values: s.drawdown, color: cssVar("--down"), area: true, width: 1.25 }] });
    lineChart($("#st-rs"), { dates: s.dates, height: 170, legend: false, zeroLine: true, yFormat: (v) => v.toFixed(1), series: [{ name: "Sharpe", values: s.rolling_sharpe, color, width: 1.25 }] });
  } else if (tab === "signals") {
    if (d.extras.kind === "pairs") pairsPanel(root, d);
    else if (d.extras.kind === "pairs_auto") pairsAutoPanel(root, d);
    else if (d.extras.kind === "pullback") pullbackPanel(root, d);
    else if (d.extras.kind === "opening") openingPanel(root, d);
    else if (d.extras.kind === "qullamaggie") qmPanel(root, d);
    else if (d.extras.kind === "meanrev") meanrevPanel(root, d);
    else root.innerHTML = `<div class="empty">No signal view for this strategy yet.</div>`;
  } else if (tab === "research") {
    researchPanel(root, d);
  } else if (tab === "returns") {
    root.innerHTML = `<div class="card">${head("Monthly returns", { meta: "%" })}<div class="scroll-x">${monthlyTable(d.monthly)}</div></div>
      <div class="card mt">${head("Positions now", { meta: "% of capital" })}${d.intraday ? `<div class="empty">Intraday only: no position is held overnight.</div>` : d.positions.length ? barList(d.positions.map((p) => ({ label: p.ticker, value: p.weight })), color, (v) => pct(v, 1)) : `<div class="empty">Flat</div>`}</div>`;
  } else {
    root.innerHTML = `
      <div class="card">${head("Rules", { meta: "what triggers a trade", info: "The full rule set, step by step, with the parameters that drive it. Parameters live in config/strategies.yaml; the Research tab shows how alternatives would have done." })}
        <ol class="steps">${(d.rules || []).map((r, i) => `<li class="step">
          <span class="st-n">${String(i + 1).padStart(2, "0")}</span>
          <div class="st-b"><div class="st-k">${esc(r.step)}</div><div class="st-l">${esc(r.label)}</div>
            <div class="st-v">${String(r.value).split(" · ").map((v) => `<span>${esc(v)}</span>`).join("")}</div></div>
        </li>`).join("")}</ol></div>
      ${d.references?.length ? `<div class="card mt">${head("Research basis", { meta: `${d.references.length} papers` })}
        <div class="refs">${d.references.map((r) => `<a class="ref" href="${esc(r.url || "#")}" target="_blank" rel="noopener">
          <div class="ref-top"><span class="ref-y">${r.year}</span><span class="ref-v">${esc(r.venue || "")}</span><span class="ref-go">↗</span></div>
          <div class="ref-t">${esc(r.title)}</div><div class="ref-a">${esc(r.authors)}</div>
          ${r.takeaway ? `<div class="ref-k">${esc(r.takeaway)}</div>` : ""}</a>`).join("")}</div></div>` : ""}
      <div class="card mt">${head("Evolution", { meta: `config ${d.config_hash}`, info: "Headline metrics recorded after each daily close run. A new config version marks a refinement of the strategy's parameters or logic." })}<div id="st-evo"></div></div>
      <div class="card mt"><div class="rows">
        ${d.intraday ? "" : `<div class="row" style="grid-template-columns:1fr auto"><span class="muted">Turnover / year</span><span class="r">${num(d.metrics.annual_turnover, 1)}×</span></div>`}
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Hit rate (days)</span><span class="r">${pct(d.metrics.hit_rate, 0)}</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Costs</span><span class="r">${d.cost_bps} bps</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Backtest</span><span class="r">${fmtDate(d.metrics.start)} – ${fmtDate(d.metrics.end)}</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Method</span><a class="r hit" href="${REPO}/blob/main/docs/STRATEGIES.md" target="_blank" rel="noopener" style="color:var(--ink)">docs ↗</a></div>
      </div></div>
      <details class="card more mt"><summary>Raw parameters</summary><pre class="code">${esc(JSON.stringify(d.params, null, 2))}</pre>
        <a class="meta hit" href="${REPO}/blob/main/config/strategies.yaml" target="_blank" rel="noopener" style="color:var(--ink)">edit in config ↗</a></details>`;
    evolution(d);
  }
  bindInfo(root);
}

async function evolution(d) {
  const hist = (await getJSON("data/history.json").catch(() => [])).filter((h) => h.strategy_id === d.id);
  const box = $("#st-evo");
  if (!box) return;
  const versions = [];
  for (const h of hist) if (!versions.length || versions.at(-1).config_hash !== h.config_hash) versions.push(h);
  const list = versions.length ? `<div class="rows mt">${versions.slice().reverse().map((v) => `<div class="row" style="grid-template-columns:1fr auto auto"><span class="mono">${v.config_hash}${v.config_hash === d.config_hash ? ' <span class="faint">current</span>' : ""}</span><span class="r faint">${fmtDate(v.date)}</span><span class="r">${num(v.sharpe)}</span></div>`).join("")}</div>` : "";
  if (hist.length < 2) { box.innerHTML = `<div class="empty">Builds up with each daily close run.</div>${list}`; return; }
  box.innerHTML = `<div id="st-evo-chart"></div>${list}`;
  lineChart($("#st-evo-chart"), { dates: hist.map((h) => h.date), height: 160, legend: false, yFormat: (v) => v.toFixed(2), series: [{ name: "Sharpe", values: hist.map((h) => h.sharpe), color: colorOf(d.id) }] });
}

function monthlyTable(rows) {
  const years = [...new Set(rows.map((r) => r.y))].sort((a, b) => b - a);
  const by = Object.fromEntries(rows.map((r) => [`${r.y}-${r.m}`, r.r]));
  const headRow = `<tr><th></th>${"JFMAMJJASOND".split("").map((c) => `<th>${c}</th>`).join("")}<th>Y</th></tr>`;
  return `<table class="heat"><thead>${headRow}</thead><tbody>${years.map((y) => {
    let tot = 1;
    const cells = Array.from({ length: 12 }, (_, i) => {
      const v = by[`${y}-${i + 1}`];
      if (v == null) return "<td></td>";
      tot *= 1 + v;
      return `<td style="${heatStyle(v, 0.06)}">${fix1(v * 100)}</td>`;
    }).join("");
    return `<tr><td class="lbl">${y}</td>${cells}<td style="${heatStyle(tot - 1, 0.25)};font-weight:600">${fix1((tot - 1) * 100)}</td></tr>`;
  }).join("")}</tbody></table>`;
}

// ---------------------------------------------------------------- family panels
function bandChart(el, dates, z, bands, color, days) {
  const n = Math.min(days, dates.length), st = dates.length - n;
  lineChart(el, { dates: dates.slice(st), height: 220, legend: false, yFormat: (v) => v.toFixed(1),
    bands: [{ y: bands.entry, label: `+${bands.entry}` }, { y: -bands.entry, label: `−${bands.entry}` }, { y: bands.exit }, { y: -bands.exit }],
    series: [{ name: "z", values: z.slice(st), color }] });
}

function pairsPanel(root, d) {
  const x = d.extras, color = colorOf(d.id);
  const pos = (p) => (p === 1 ? '<span class="up">Long</span>' : p === -1 ? '<span class="down">Short</span>' : '<span class="faint">Flat</span>');
  const cols = "minmax(0,1fr) 52px 56px 52px";
  root.innerHTML = `
    <div class="card">${head("Pairs", { meta: `coint. p < ${d.params.coint_pvalue}`, info: "z = how stretched the spread is vs its 60-day mean. Trades open beyond ±" + x.bands.entry + " and close inside ±" + x.bands.exit + ", only while the Engle-Granger cointegration p-value is below the threshold. Tap a pair for its chart." })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Pair</span><span class="r">z</span><span class="r">p-value</span><span class="r">P&amp;L</span></div>
      <div class="rows">${x.pairs.map((p, i) => `<div class="row link ${i === 0 ? "sel" : ""}" data-i="${i}" style="grid-template-columns:${cols}">
        <div style="min-width:0"><div class="nm-main">${esc(legs(p.pair))}</div><div class="sub"><span class="mono">${p.pair}</span> · ${pos(p.position)} · β ${num(p.beta)} · ${p.trades} trades</div></div>
        <div class="r ${Math.abs(p.z ?? 0) >= x.bands.entry ? "hot" : ""}">${num(p.z, 1)}</div>
        <div class="r ${p.coint_pvalue < d.params.coint_pvalue ? "up" : "faint"}">${num(p.coint_pvalue, 2)}</div>
        <div class="r ${cls(p.pnl)}">${sgnPct(p.pnl, 1)}</div></div>`).join("")}</div>
    </div>
    <div class="card mt">${head(`<span id="pz-t"></span>`, { right: seg("pz-range", [["252", "1Y"], ["756", "3Y"], ["100000", "All"]], "252", true) })}<div id="pz"></div></div>`;
  let sel = 0, days = 252;
  const draw = () => {
    const p = x.pairs[sel];
    $$(".row[data-i]", root).forEach((r) => r.classList.toggle("sel", +r.dataset.i === sel));
    $("#pz-t").textContent = `Spread z · ${legs(p.pair)}`;
    bandChart($("#pz"), p.series.dates, p.series.z, x.bands, color, days);
  };
  $$(".row[data-i]", root).forEach((r) => (r.onclick = () => { sel = +r.dataset.i; draw(); }));
  bindSeg("pz-range", (k) => { days = +k; draw(); });
  draw();
}

// pairs with discovery: current portfolios' pairs, formation counts, latest round trips
const EXIT = { mean_cross: "mean", time_stop: "time", window_end: "window", stop_z: "z stop", no_price: "no price", open: "open" };
function pairsAutoPanel(root, d) {
  const x = d.extras, st = x.stats, f = x.formations.at(-1) || {};
  const pos = (p) => (p === 1 ? '<span class="up">Long A</span>' : p === -1 ? '<span class="down">Short A</span>' : '<span class="faint">Flat</span>');
  const ex = st.exit_share || {};
  const cols = "minmax(0,1fr) 52px 60px";
  root.innerHTML = `
    <div class="stats">
      ${stat("Round trips", `${st.trades}`, `${st.open} open now`)}
      ${stat("Win rate", pct(st.win_rate, 0), `avg ${sgnPct(st.avg_ret, 1)} per slot, before costs`)}
      ${stat("Held", `${num(st.avg_days, 0)} d`, `exits: mean ${pct(ex.mean_cross, 0)} · time ${pct(ex.time_stop, 0)} · window ${pct(ex.window_end, 0)}`)}
      ${stat("Last formation", `${f.n_selected ?? 0} pairs`, `${f.n_tests ?? 0} tested · ${f.n_survivors ?? 0} passed`)}
    </div>
    <div class="card mt">${head("Pairs in the live portfolios", { meta: x.method === "coint" ? "cointegration" : "distance", info: `A new portfolio is formed every month from the past 12 months and traded for 6. Hedge ratio (β), half-life and the spread's mean and sigma are fixed at formation. z = distance of today's spread from its formation mean in formation sigmas; entry beyond ±${x.bands.entry}.` })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Pair</span><span class="r">z</span><span class="r">Position</span></div>
      <div class="rows">${x.active.length ? x.active.map((p) => `<div class="row" style="grid-template-columns:${cols}">
        <div style="min-width:0"><div class="nm-main">${esc(legs(p.pair))}</div><div class="sub"><span class="mono">${p.pair}</span> · β ${num(p.beta)} · half-life ${num(p.half_life, 0)} d · formed ${fmtDate(p.formation)}</div></div>
        <div class="r ${Math.abs(p.z ?? 0) >= x.bands.entry ? "hot" : ""}">${num(p.z, 1)}</div>
        <div class="r">${pos(p.position)}</div></div>`).join("") : `<div class="empty">No pair passed the selection in the live portfolios.</div>`}</div></div>
    <div class="card mt">${head("Round trips", { meta: "latest 20" })}
      <div class="rows">${x.trades.map((t) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(legs(t.pair))}</div>
          <div class="sub">${fmtDate(t.entry)} → ${t.exit ? fmtDate(t.exit) : '<span class="up">open</span>'} · ${EXIT[t.reason] || t.reason}</div></div>
        <span class="r faint mono" style="font-size:12px">${t.days}d</span><span class="r ${cls(t.ret)}">${sgnPct(t.ret, 1)}</span></div>`).join("") || `<div class="empty">No trades yet.</div>`}</div></div>`;
}

// pullback: watchlist of the leaders (or the whole list when small) with their stage in the setup
const PB_STATUS = {
  in: ["Holding", "in"], triggered: ["Signal", "go"], armed: ["Pulling back", "armed"],
  extended: ["Near high", "idle"], broken: ["Too deep / news", "idle"], no_trend: ["Not a leader", "idle"],
};
const PB_EXIT = { stop: "stop", failed: "not working", trail: "trailing exit", time: "time backstop", regime: "regime off", "no data": "no data", open: "open" };
function pullbackPanel(root, d) {
  const x = d.extras, st = x.stats, p = d.params, color = colorOf(d.id);
  const z = x.zone || { unit: "atr", min: 0, max: 1 };
  const atr = z.unit === "atr";
  const fmtDepth = (v) => (v == null ? "–" : atr ? `${num(v, 1)} ATR` : pct(v, 0));
  const active = x.assets.filter((a) => ["in", "triggered", "armed"].includes(a.status));
  const count = (k) => x.assets.filter((a) => a.status === k).length;
  const zone = (r) => {
    const top = z.max * 1.5, lo = (z.min / top) * 100, hi = (z.max / top) * 100;
    const v = Math.max(0, Math.min(1, (r ?? 0) / top)) * 100;
    return `<span class="rzone" title="Pullback ${fmtDepth(r)} · buy zone ${fmtDepth(z.min)}–${fmtDepth(z.max)}"><b style="left:${lo}%;width:${hi - lo}%"></b><i style="left:${v}%"></i></span>`;
  };
  const cols = "minmax(0,1fr) 78px 100px";
  const rowsFor = (list) => list.length ? list.map((a) => {
    const [lbl, k] = PB_STATUS[a.status] || [a.status, "idle"];
    const stopGap = a.last && a.stop ? a.last / a.stop - 1 : null;
    return `<div class="row" style="grid-template-columns:${cols}">
      <div style="min-width:0"><div class="nm-main">${esc(nameOf(a.ticker))}<span class="tk">${esc(a.ticker)}</span></div>
        <div class="sub">rank ${a.rank == null ? "–" : pct(a.rank, 0)} · ${a.status === "in" ? `since ${fmtDate(a.entry_date).replace(/^\d+ /, "")} · stop ${sgnPct(-stopGap, 0)} away${a.working ? " · working" : ""}` : `vs 10-day EMA ${sgnPct(a.ema_gap, 1)}`}</div></div>
      <div class="r">${zone(a.depth)}<div class="sub mono">${fmtDepth(a.depth)}</div></div>
      <div class="r"><span class="pb ${k}">${lbl}</span></div></div>`;
  }).join("") : `<div class="empty">Nothing in a setup right now.</div>`;
  root.innerHTML = `
    <div class="stats">
      ${stat("Holding", `${count("in")}`, `of ${p.slots} slots${p.idle_asset ? ` · rest in ${esc(p.idle_asset)}` : ""}`, { meter: count("in") / p.slots, meterColor: color })}
      ${stat("Setups", `${count("triggered") + count("armed")}`, `${count("armed")} pulling back · ${count("triggered")} signals${x.regime_on === false ? " · regime off" : ""}`)}
      ${stat("Win rate", pct(st.win_rate, 0), `${st.trades} trades · ${st.open ?? 0} open`)}
      ${stat("Avg win / loss", `${sgnPct(st.avg_win, 1)}`, `loss ${sgnPct(st.avg_loss, 1)} · held ${num(st.avg_days_win, 0)} / ${num(st.avg_days_loss, 0)} days`)}
    </div>
    <div class="card mt">${head("Watchlist", { right: chips("pb-f", [["active", "Active"], ["all", `All ${x.assets.length}`]], "active"), info: `Leaders are the top ${pct(p.top_pct, 0)} of the universe by momentum, ranked against each other every day. <b>Not a leader</b>: outside that slice (or below its 200-day average). <b>Near high</b>: a leader without a pullback yet. <b>Pulling back</b>: fell ${fmtDepth(z.min)}–${fmtDepth(z.max)} from a recent high, waiting for the entry trigger. <b>Too deep / news</b>: deeper than the zone, or a data or news-like crash day. <b>Signal</b>: the trigger fired; it is bought at the next close if a slot is free. The bar shows the pullback with the buy zone shaded. Trades that are not working after ${p.fail_days} days are cut; working trades run until the trailing exit.` })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Asset</span><span class="r">Pullback</span><span class="r">Stage</span></div>
      <div class="rows" id="pb-rows"></div></div>
    <div class="card mt">${head("Trades", { meta: "latest 15" })}
      <div class="rows">${x.trades.map((t) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(nameOf(t.ticker))}<span class="tk">${esc(t.ticker)}</span></div>
          <div class="sub">${fmtDate(t.entry)} → ${t.exit ? `${fmtDate(t.exit)} · ${PB_EXIT[t.reason] || esc(t.reason)}` : '<span class="up">open</span>'}</div></div>
        <span class="r faint mono" style="font-size:12px">${t.days}d</span><span class="r ${cls(t.ret)}">${sgnPct(t.ret, 1)}</span></div>`).join("") || `<div class="empty">No trades yet.</div>`}</div></div>`;
  const draw = (k) => { $("#pb-rows").innerHTML = rowsFor(k === "all" ? x.assets : active); };
  draw("active");
  bindSeg("pb-f", draw);
}

// qullamaggie: trade profile in R, holdings and setups, and the local-store research result
const QM_EXIT = { stop: "stop", trail: "trailing exit", breakeven: "break-even", target: "target", partial: "partial", "no data": "no data", open: "open" };
function qmPanel(root, d) {
  const x = d.extras, st = x.stats || {}, lr = x.local_result;
  const r = (v, k = 2) => (v == null ? "–" : `${v > 0 ? "+" : ""}${num(v, k)}R`);
  const ci = (a) => (a && a[0] != null ? `[${num(a[0])}, ${num(a[1])}]` : "");
  const local = lr ? `<div class="card mt">${head("Local-store research", { meta: `${esc(lr.source)} · ${fmtDate(lr.run_date)}`, info: "Walk-forward out-of-sample result on the full US stock store (development years only), the deflated Sharpe over every variant tried, and the held-out years read once. The store has no delisted stocks, so a positive long result is not trustworthy evidence." })}
      <div class="rows">${[["Walk-forward Sharpe", `${num(lr.wf_oos_sharpe)} ${ci(lr.wf_oos_sharpe_ci)}`], ["Information ratio vs SPY", `${num(lr.wf_oos_ir)} ${ci(lr.wf_oos_ir_ci)}`], ["Deflated Sharpe", `${num(lr.deflated_sharpe)} · ${lr.n_trials} trials`], ["CAGR dev / held out", `${pct(lr.dev_cagr, 1)} / ${pct(lr.holdout_cagr, 1)}`], ["Win rate · expectancy", `${pct(lr.win_rate, 0)} · ${r(lr.expectancy_r)}`]].map(([k, v]) => `<div class="row" style="grid-template-columns:1fr auto"><span class="muted">${k}</span><span class="r mono">${v}</span></div>`).join("")}</div></div>` : "";
  if (x.local_only) {
    root.innerHTML = `<div class="note">${esc(x.note || "Local data only.")}</div>${local}`;
    return;
  }
  const rows = (x.assets || []).map((a) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 84px">
      <div style="min-width:0"><div class="nm-main">${esc(nameOf(a.ticker))}<span class="tk">${esc(a.ticker)}</span></div>
        <div class="sub">${a.setup} · ADR ${pct(a.adr, 1)}${a.status === "in" ? ` · since ${fmtDate(a.entry_date)} · stop ${sgnPct(a.stop / a.last - 1, 1)}` : ` · trigger ${sgnPct(a.trigger / a.last - 1, 1)} away`}</div></div>
      <span></span><div class="r"><span class="pb ${a.status === "in" ? "in" : "armed"}">${a.status === "in" ? "Holding" : "Setup"}</span></div></div>`).join("") || `<div class="empty">No holdings or setups at the last close.</div>`;
  root.innerHTML = `
    <div class="stats">
      ${stat("Win rate", pct(st.win_rate, 0), `${st.trades ?? 0} trades · ${st.open ?? 0} open`)}
      ${stat("Expectancy", r(st.expectancy_r), `win ${r(st.avg_win_r, 1)} · loss ${r(st.avg_loss_r, 1)}`, { klass: cls(st.expectancy_r) })}
      ${stat("Holding", `${num(st.days_win, 0)} / ${num(st.days_loss, 0)} d`, "winners / losers")}
      ${stat("Top 5% of trades", pct(st.share_pnl_top5pct, 0), "share of total profit")}
    </div>
    <div class="card mt">${head("Holdings and setups", { info: "Setups are buy-stops for the next session above the consolidation high; the stop is the low of the entry day, never wider than one ADR." })}<div class="rows">${rows}</div></div>
    <div class="card mt">${head("Trades", { meta: "latest 15" })}
      <div class="rows">${(x.trades || []).map((t) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(nameOf(t.ticker))}<span class="tk">${esc(t.ticker)}</span></div>
          <div class="sub">${t.setup} · ${fmtDate(t.entry)} → ${t.exit ? `${fmtDate(t.exit)} · ${QM_EXIT[t.reason] || esc(t.reason)}` : '<span class="up">open</span>'}</div></div>
        <span class="r faint mono" style="font-size:12px">${t.days}d</span><span class="r ${cls(t.r_mult)}">${r(t.r_mult, 1)}</span></div>`).join("") || `<div class="empty">No trades yet.</div>`}</div></div>${local}`;
}

// opening: session log and the stats that matter for a small intraday sample
function openingPanel(root, d) {
  const x = d.extras, st = x.stats;
  const arrow = (v) => (v > 0 ? '<span class="up">▲</span>' : v < 0 ? '<span class="down">▼</span>' : '<span class="faint">·</span>');
  const sig = st.t_stat == null ? "" : Math.abs(st.t_stat) >= 2 ? "significant" : "not significant yet";
  const cols = "84px 34px minmax(0,1fr) 64px";
  root.innerHTML = `
    <div class="stats">
      ${stat("Hit rate", pct(st.hit_rate, 0), `${st.trades} trades in ${st.sessions} sessions`, { meter: st.hit_rate, meterColor: colorOf(d.id) })}
      ${stat("Profit factor", num(st.profit_factor), `win ${sgnPct(st.avg_win, 2)} · loss ${sgnPct(st.avg_loss, 2)}`, { klass: st.profit_factor > 1 ? "up" : st.profit_factor != null ? "down" : "" })}
      ${stat("t-stat", num(st.t_stat), sig, { klass: Math.abs(st.t_stat ?? 0) >= 2 ? "hot" : "" })}
      ${stat("Bias holds", pct(st.bias_holds, 0), "first candle → close", { meter: st.bias_holds })}
    </div>
    <div class="note mt">${st.first_date ? `Sample ${fmtDate(st.first_date)} – ${fmtDate(st.last_date)}.` : ""} Free 5-minute data reaches back about 60 days; every close run stores the new day, so the sample grows over time. Treat results under ~250 sessions or with |t| &lt; 2 as unproven.</div>
    <div class="card mt">${head("Sessions", { meta: "latest 20", info: "Bias = direction of the opening-range candle. Rest = move from the end of the range to the close. Result = trade P&L after costs; blank when the range was never broken in the bias direction." })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Date</span><span>Bias</span><span class="r">First · rest</span><span class="r">Result</span></div>
      <div class="rows">${x.sessions.map((r) => `<div class="row" style="grid-template-columns:${cols}">
        <span class="faint mono" style="font-size:12px">${fmtDate(r.date).replace(/ \d{4}$/, "")}</span>
        <span>${arrow(r.side || r.first)}</span>
        <span class="r mono" style="font-size:12px"><span class="${cls(r.first)}">${sgnPct(r.first, 2)}</span> <span class="faint">·</span> <span class="${cls(r.rest)}">${sgnPct(r.rest, 2)}</span></span>
        <span class="r ${cls(r.ret)}">${r.side ? sgnPct(r.ret, 2) : '<span class="faint">no trade</span>'}</span></div>`).join("")}</div></div>`;
}

// mean reversion (index ETFs, residual reversal): trade stats, a generic signal table, latest trades
function meanrevPanel(root, d) {
  const x = d.extras, st = x.stats || {}, tb = x.table;
  const side = (v) => (v > 0 ? '<span class="up">Long</span>' : v < 0 ? '<span class="down">Short</span>' : '<span class="faint">Flat</span>');
  const fmt = { num0: (v) => num(v, 0), num1: (v) => num(v, 1), num2: (v) => num(v, 2), pct1: (v) => sgnPct(v, 1), pos: side, text: (v) => esc(v ?? "–") };
  const cols = tb ? `minmax(0,1fr) ${tb.columns.map(() => "72px").join(" ")}` : "";
  root.innerHTML = `
    ${x.note ? `<div class="note">${esc(x.note)}</div>` : ""}
    <div class="stats${x.note ? " mt" : ""}">
      ${stat("Trades", `${st.trades ?? 0}`, `${st.open ?? 0} open now`)}
      ${stat("Win rate", pct(st.win_rate, 0), `avg ${sgnPct(st.avg_ret, 2)} per position, before costs`)}
      ${stat("Held", `${num(st.avg_days, 1)} d`, `median ${num(st.median_days, 0)} d`)}
      ${stat("Rule", esc((x.variant || "").toUpperCase()), "pre-registered, research only")}
    </div>
    ${tb ? `<div class="card mt">${head(esc(tb.title), { meta: `${tb.rows.length}` })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Asset</span>${tb.columns.map((c) => `<span class="r">${esc(c.label)}</span>`).join("")}</div>
      <div class="rows">${tb.rows.length ? tb.rows.map((r) => `<div class="row" style="grid-template-columns:${cols}">
        <div style="min-width:0"><div class="nm-main">${esc(nameOf(r.ticker))}<span class="tk">${esc(r.ticker)}</span></div>${r.since ? `<div class="sub">since ${fmtDate(r.since)}</div>` : ""}</div>
        ${tb.columns.map((c) => `<span class="r">${r[c.key] == null ? "–" : (fmt[c.fmt] || fmt.text)(r[c.key])}</span>`).join("")}</div>`).join("") : `<div class="empty">No positions.</div>`}</div></div>` : ""}
    <div class="card mt">${head("Trades", { meta: "latest 15" })}
      <div class="rows">${(x.trades || []).map((t) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(nameOf(t.ticker))}<span class="tk">${esc(t.ticker)}</span></div>
          <div class="sub">${side(t.side)} · ${fmtDate(t.entry)} → ${t.exit ? fmtDate(t.exit) : '<span class="up">open</span>'}</div></div>
        <span class="r faint mono" style="font-size:12px">${t.days}d</span><span class="r ${cls(t.ret)}">${sgnPct(t.ret, 2)}</span></div>`).join("") || `<div class="empty">No trades yet.</div>`}</div></div>`;
}

// research: parameter grid, in-sample vs out-of-sample, deflated Sharpe
function researchPanel(root, d) {
  const rs = d.research;
  if (!rs || !rs.trials?.length) {
    root.innerHTML = `<div class="card"><div class="empty">No parameter research yet. It runs after each daily close and is saved to history/research.</div></div>`;
    return;
  }
  const same = (a, b) => Object.keys(a).every((k) => JSON.stringify(a[k]) === JSON.stringify(b?.[k]));
  const cur = rs.trials.find((t) => same(t.params, rs.current));
  const best = rs.best;
  const keys = Object.keys(best.params);
  const fmtP = (k, v) => (typeof v === "boolean" ? (v ? "MA cross" : "low") : Array.isArray(v) ? v.join("/") : typeof v === "number" && v > 0 && v < 1 && !/_z$|stop_atr/.test(k) ? pct(v, 0) : String(v));
  const LBL = { fail_days: "cut after", depth_min: "min pullback", top_pct: "leaders", entry_z: "entry z", z_lookback: "window", max_half_life: "max HL", or_minutes: "range", stop_atr: "stop ATR" };
  const label = (k) => LBL[k] || k.replace(/_/g, " ");
  const dsr = rs.deflated_sharpe;
  const split = typeof rs.split === "string" && /^\d{4}-/.test(rs.split) ? fmtDate(rs.split.slice(0, 10)) : rs.split;
  root.innerHTML = `
    <div class="stats">
      ${stat("Best in-sample", num(best.is_sharpe), "Sharpe, training period")}
      ${stat("Same, out-of-sample", num(best.oos_sharpe), "Sharpe, unseen data", { klass: cls(best.oos_sharpe) })}
      ${stat("Deflated Sharpe", dsr == null ? "–" : pct(dsr, 0), dsr == null ? "" : dsr >= 0.95 ? "likely real" : "could be luck", { meter: dsr, meterColor: dsr >= 0.95 ? cssVar("--up") : cssVar("--warn") })}
      ${stat("Trials", `${rs.n_trials}`, `split ${split}`)}
    </div>
    <div class="card mt">${head("In-sample vs out-of-sample", { meta: "Sharpe", info: `Each dot is one parameter set from the grid. Parameters are scored on data before the split (x) and then checked on data after it (y). Dots near the diagonal hold up; dots far right but low are overfit. The deflated Sharpe (Bailey &amp; López de Prado 2014) is the probability that the best in-sample Sharpe is real after accounting for ${rs.n_trials} trials. Live parameters are never switched automatically.` })}
      <div class="chart" id="rs-sc"></div>
      <div class="legend"><span><i style="background:${cssVar("--accent")}"></i>Best</span><span><i style="background:${colorOf(d.id)}"></i>Live config</span><span><i style="background:${cssVar("--ink-3")}"></i>Other</span></div></div>
    <div class="card mt">${head("Parameter sets", { meta: `ranked by in-sample · run ${fmtDate(String(rs.run_at).slice(0, 10))}` })}
      <div class="rows-head" style="grid-template-columns:minmax(0,1fr) 48px 48px 44px"><span>Parameters</span><span class="r">IS</span><span class="r">OOS</span><span class="r">Trades</span></div>
      <div class="rows">${rs.trials.map((t, i) => `<div class="row ${t === cur ? "sel" : ""}" style="grid-template-columns:minmax(0,1fr) 48px 48px 44px">
        <div class="pchips">${i === 0 ? '<span class="pc best">best</span>' : ""}${t === cur ? '<span class="pc live">live</span>' : ""}${keys.map((k) => `<span class="pc" title="${esc(label(k))}"><em>${esc(label(k))}</em>${esc(fmtP(k, t.params[k]))}</span>`).join("")}</div>
        <span class="r">${num(t.is_sharpe)}</span><span class="r ${cls(t.oos_sharpe)}">${num(t.oos_sharpe)}</span><span class="r faint">${t.trades ?? "–"}</span></div>`).join("")}</div></div>`;
  scatter($("#rs-sc"), rs.trials, best, cur, colorOf(d.id));
}

function scatter(el, trials, best, cur, liveColor) {
  const pts = trials.filter((t) => t.is_sharpe != null && t.oos_sharpe != null);
  const W = Math.max(280, el.clientWidth || 320), H = 220, M = { l: 36, r: 10, t: 10, b: 26 };
  const vals = pts.flatMap((t) => [t.is_sharpe, t.oos_sharpe]);
  let lo = Math.min(0, ...vals), hi = Math.max(0.5, ...vals);
  const pad = (hi - lo) * 0.08; lo -= pad; hi += pad;
  const X = (v) => M.l + ((v - lo) / (hi - lo)) * (W - M.l - M.r);
  const Y = (v) => H - M.b - ((v - lo) / (hi - lo)) * (H - M.t - M.b);
  const step = (hi - lo) > 4 ? 1 : 0.5;
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) ticks.push(+v.toFixed(2));
  const dot = (t) => {
    const c = t === best ? cssVar("--accent") : t === cur ? liveColor : cssVar("--ink-3");
    const r = t === best || t === cur ? 5.5 : 4;
    const tip = Object.entries(t.params).map(([k, v]) => `${k}=${v}`).join(", ");
    return `<circle cx="${X(t.is_sharpe).toFixed(1)}" cy="${Y(t.oos_sharpe).toFixed(1)}" r="${r}" fill="${c}" fill-opacity="${t === best || t === cur ? 1 : 0.55}" stroke="${cssVar("--surface")}" stroke-width="2"><title>${esc(tip)} · IS ${num(t.is_sharpe)} · OOS ${num(t.oos_sharpe)}</title></circle>`;
  };
  const ordered = [...pts.filter((t) => t !== best && t !== cur), ...[cur, best].filter(Boolean)];
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="In-sample versus out-of-sample Sharpe">
    ${ticks.map((v) => `<line class="gridline" x1="${M.l}" x2="${W - M.r}" y1="${Y(v)}" y2="${Y(v)}"/><text class="tick" x="${M.l - 6}" y="${Y(v) + 3}" text-anchor="end">${v}</text><text class="tick" x="${X(v)}" y="${H - 8}" text-anchor="middle">${v}</text>`).join("")}
    <line class="baseline" x1="${X(lo)}" y1="${Y(lo)}" x2="${X(hi)}" y2="${Y(hi)}" stroke-dasharray="3 4"/>
    <line class="baseline" x1="${M.l}" x2="${W - M.r}" y1="${Y(0)}" y2="${Y(0)}"/>
    ${ordered.map(dot).join("")}
    <text class="tick" x="${W - M.r}" y="${Y(hi) + 12}" text-anchor="end">OOS = IS</text></svg>`;
}

// ------------------------------------------------------------------ history
async function historyView(view) {
  const [commits, hist, lab] = await Promise.all([getJSON("data/changelog.json").catch(() => []), getJSON("data/history.json").catch(() => []), getJSON("data/lab.json").catch(() => ({ strategies: [] }))]);
  const rows = (lab.strategies || []).flatMap((s) => (s.history || []).map((h) => ({ ...h, id: s.id, name: s.name, metric: s.metric }))).sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
  const h1 = rows.length ? `${rows.length} research results recorded so far. The latest: ${shortName(rows[0].name)}, ${fmtDate(rows[0].date)}.` : commits.length ? `${commits.length} changes so far. The latest: ${commits[0].subject}` : "Nothing has been recorded yet.";
  const live = liveIds();
  view.innerHTML = `
    ${pageHead({ h1: esc(h1), wide: true })}
    <div class="stackv narrow">
      <section class="card">${head("Research results over time", { meta: `${rows.length} entries`, info: "One entry each time a strategy's research result is new or changed: the figure on unseen years (Sharpe ratio, or information ratio when measured against SPY) and its verdict. Weak results are kept on purpose." })}
        ${rows.length ? `<div class="rows">${rows.map((h) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto"><div style="min-width:0"><div class="nm-main">${live.has(h.id) ? `<a class="hit" href="#/s/${h.id}">${esc(shortName(h.name))}</a>` : esc(shortName(h.name))}</div><div class="sub">${fmtDate(h.date)} · <span class="verdict-tag ${h.verdict}">${VSHORT[h.verdict] || h.verdict}</span></div></div><div class="r">${sg2(h.point)}<small>${sg2(h.lo)} to ${sg2(h.hi)}</small></div></div>`).join("")}</div>` : `<div class="empty">No research results recorded yet.</div>`}</section>
      <section class="card">${head("Backtest Sharpe per run", { info: "Recorded after each daily close run: the Sharpe ratio of each strategy's backtest in that build, so you can see how strategies and their parameters evolve over time." })}<div id="hs"></div></section>
      <section class="card">${head("Changes", { info: "Every commit to the repository. Tags show what changed; config and strategy changes alter results." })}
        ${commits.length ? commits.map((c) => `<div class="commit"><span class="rail"></span><div style="min-width:0">
          <div class="subject">${esc(c.subject)}</div>
          <div class="meta"><span>${fmtDate(c.date.slice(0, 10))}</span><a href="${REPO}/commit/${c.full_sha}" target="_blank" rel="noopener">${c.sha}</a>${c.tags.map((t) => `<span class="tag">${t}</span>`).join("")}</div>
        </div></div>`).join("") : `<div class="empty">No history in this build.</div>`}</section>
    </div>`;
  bindInfo(view);
  const dates = [...new Set(hist.map((h) => h.date))].sort();
  if (dates.length < 2 || !manifest) { $("#hs").innerHTML = `<div class="empty">Appears after the second daily run.</div>`; return; }
  lineChart($("#hs"), { dates, height: 220, yFormat: (v) => v.toFixed(2),
    series: manifest.strategies.map((s) => ({ name: shortName(s.name), color: colorOf(s.id),
      values: dates.map((dt) => hist.find((h) => h.date === dt && h.strategy_id === s.id)?.sharpe ?? null) })) });
}

// ------------------------------------------------------------------ router
async function route() {
  const view = $("#view");
  const parts = (location.hash.replace(/^#\/?/, "") || "").split("/").filter(Boolean).map(decodeURIComponent);
  const tab = parts[0] === "strategies" || parts[0] === "s" ? "strategies" : parts[0] === "history" ? "history" : "market";
  $$("[data-tab]").forEach((a) => { a.classList.toggle("active", a.dataset.tab === tab); a.toggleAttribute("aria-current", a.dataset.tab === tab); });
  // keep the page height while the next view renders, so the screen does not collapse and jump
  view.style.minHeight = `${view.offsetHeight}px`;
  try {
    if (tab === "market") await marketView(view, parts[0] === "m" ? parts[1] : "overview", parts[2]);
    else if (parts[0] === "s") { if (!manifest) view.innerHTML = `<div class="empty">No strategy data in this build yet.</div>`; else await strategy(view, parts[1], parts[2]); }
    else if (tab === "history") await historyView(view);
    else await strategies(view);
  } catch (e) {
    view.innerHTML = `<div class="empty">Could not load this view.</div>`;
    console.error(e);
  }
  if (!route.keepScroll) window.scrollTo(0, 0);
  requestAnimationFrame(() => (view.style.minHeight = ""));
}

// find box: on the market overview it selects the match live; Enter opens a market or a strategy anywhere
async function findAnywhere(q) {
  const s = q.trim().toLowerCase();
  if (!s) return;
  if (await marketFind(q, { commit: true, onOverview: true })) return;
  const lab = await getJSON("data/lab.json").catch(() => ({ strategies: [] }));
  const hit = (manifest?.strategies || []).find((x) => x.name.toLowerCase().includes(s) || x.id.includes(s));
  if (hit) { location.hash = `#/s/${hit.id}`; return; }
  const ev = (lab.strategies || []).find((x) => x.name.toLowerCase().includes(s) || x.id.includes(s));
  if (ev) location.hash = "#/strategies";
}

async function init() {
  try { startGlobe(document.getElementById("globe")); } catch (e) { console.warn("globe", e); }
  try { initExchangeList(); } catch (e) { console.warn("exchanges", e); }
  const meta = [...document.querySelectorAll('meta[name="theme-color"]')];
  const paintMeta = () => { const light = document.documentElement.dataset.theme === "light"; meta.forEach((m) => m.setAttribute("content", light ? "#F4F4F2" : "#0E0F11")); };
  const saved = (() => { try { return localStorage.getItem("qd-theme"); } catch (e) { return null; } })();
  if (saved) paintMeta();
  $("#theme").onclick = () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("qd-theme", next); } catch (e) {}
    paintMeta();
    route.keepScroll = true; route().then(() => (route.keepScroll = false));
  };
  const cmd = $("#cmd");
  cmd.addEventListener("input", () => marketFind(cmd.value, { onOverview: true }));
  cmd.addEventListener("keydown", (e) => { if (e.key === "Enter") { findAnywhere(cmd.value); cmd.blur(); } });
  document.addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const typing = e.target.closest?.("input, textarea, select, [contenteditable]");
    if (e.key === "/" && !typing) { e.preventDefault(); cmd.focus(); return; }
    if (e.key === "Escape") { cmd.value = ""; cmd.blur(); return; }
    if (typing) return;
    if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key) && marketKeys(e.key)) e.preventDefault();
  });
  manifest = await getJSON("data/manifest.json").catch(() => null);
  window.addEventListener("hashchange", route);
  document.addEventListener("click", (e) => { if (e.target.closest("button, .nav a, .row.link, .vrow")) haptic(); });
  route();
}

init();
