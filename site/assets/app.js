// QuantDesk: hash router + Strategies and History views. Market lives in market.js.
import { lineChart, cssVar, fmtDate } from "./charts.js";
import { $, $$, getJSON, pct, sgnPct, num, fix1, cls, esc, stat, head, bindInfo, seg, bindSeg, spark, heatStyle, barList, haptic } from "./util.js";
import { marketView } from "./market.js";
import { startGlobe } from "./globe.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
const FAMILY = { pairs: "Pairs", momentum: "Momentum", etf_tracking: "ETF basket" };
const STATUS = { research: "Research", testing: "Testing", paper: "Paper", live: "Live", retired: "Retired" };
const RANGES = [["252", "1Y"], ["756", "3Y"], ["1260", "5Y"], ["all", "All"]];

let manifest = null;
const series = (i) => cssVar(`--s${(i % 8) + 1}`);
const colorOf = (id) => series(Math.max(0, manifest.strategies.findIndex((s) => s.id === id)));
const shortName = (n) => n.split("·").pop().trim();
const nameOf = (t) => manifest?.names?.[t] || t;
const legs = (pair) => pair.split("/").map(nameOf).join(" / ");
const statusTag = (s) => `<span class="status-tag">${STATUS[s] || "Research"}</span>`;

function setStatus() {
  if (!manifest) return;
  $("#status").innerHTML = `${manifest.synthetic ? '<span class="pill-warn">Synthetic</span>' : ""}<span class="live-dot stale"></span><span>${fmtDate(manifest.data_end)}</span>`;
}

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
async function strategies(view) {
  setStatus();
  const p = manifest.portfolio, m = p.metrics;
  view.innerHTML = `
    ${manifest.synthetic ? `<div class="banner"><b>Synthetic data</b> · offline test build</div>` : ""}
    <div class="page-head"><div><div class="eyebrow">${manifest.strategies.length} strategies · ${manifest.cost_bps} bps costs</div><h1>Strategies</h1></div></div>
    <div class="stats">
      ${stat("Portfolio CAGR", pct(m.cagr), "equal weight, net", { klass: cls(m.cagr) })}
      ${stat("Sharpe", num(m.sharpe), `vol ${pct(m.vol)}`)}
      ${stat("Max drawdown", pct(m.max_drawdown), "", { klass: "down" })}
      ${stat("Corr. to SPY", num(m.correlation), `beta ${num(m.beta)}`)}
    </div>
    <div class="card mt">${head("Growth of $1", { right: seg("pf-range", RANGES, "all", true), info: "Each strategy and the equal-weight portfolio of all strategies, rebased to 1 at the start of the range, after costs. Dashed: S&P 500 (SPY)." })}<div id="pf-chart"></div></div>
    <div class="scards mt">${manifest.strategies.map((s) => {
      const t = s.metrics;
      return `<a class="scard" href="#/s/${s.id}">
        <div class="top"><span class="dot" style="background:${colorOf(s.id)}"></span><span class="name">${esc(shortName(s.name))}</span><span class="fam">${FAMILY[s.family] || s.family}</span></div>
        ${spark(s.spark, colorOf(s.id), 44)}
        <div class="kv"><div class="${cls(t.cagr)}"><span>CAGR</span>${pct(t.cagr)}</div><div><span>Sharpe</span>${num(t.sharpe)}</div><div><span>Max DD</span>${pct(t.max_drawdown, 0)}</div></div>
        <div style="display:flex;gap:6px;margin-top:10px;align-items:center">${statusTag(s.status)}<span class="faint mono" style="font-size:11px;margin-left:auto">YTD <span class="${cls(t.ytd)}">${sgnPct(t.ytd)}</span></span></div>
      </a>`;
    }).join("")}</div>
    <details class="card more mt"><summary>Correlation between strategies</summary><div class="scroll-x" id="pf-corr"></div></details>`;

  const ps = p.series;
  const lines = [
    { key: "equity", name: "Portfolio", color: cssVar("--ink"), width: 2.25 },
    { key: "benchmark", name: manifest.benchmark, color: cssVar("--ink-3"), dash: "3 4", width: 1.25 },
    ...manifest.strategies.map((s) => ({ key: s.id, name: shortName(s.name), color: colorOf(s.id), width: 1.25 })),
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
  bindInfo(view);
}

// ------------------------------------------------------------------ strategy detail
const STABS = [["perf", "Performance"], ["signals", "Signals"], ["returns", "Returns"], ["setup", "Setup"]];

async function strategy(view, id, tab = "perf") {
  setStatus();
  const d = await getJSON(`data/strategies/${id}.json`);
  if (!STABS.some(([k]) => k === tab)) tab = "perf";
  const m = d.metrics, color = colorOf(id);
  view.innerHTML = `
    <div class="page-head"><div style="min-width:0">
      <div class="eyebrow"><a href="#/strategies">Strategies</a> / ${FAMILY[d.family] || d.family}</div>
      <h1 class="title-row"><span class="dot" style="background:${color};width:10px;height:10px"></span>${esc(shortName(d.name))}</h1>
    </div>${statusTag(d.status)}</div>
    <div class="stats">
      ${stat("CAGR", pct(m.cagr), `${d.benchmark} ${pct(d.benchmark_metrics.cagr)}`, { klass: cls(m.cagr) })}
      ${stat("Sharpe", num(m.sharpe), `Sortino ${num(m.sortino)}`)}
      ${stat("Max drawdown", pct(m.max_drawdown), `Calmar ${num(m.calmar)}`, { klass: "down" })}
      ${stat("Volatility", pct(m.vol), `in market ${pct(m.time_in_market, 0)}`)}
    </div>
    <div class="subnav mt">${seg("st-tabs", STABS, tab)}</div>
    <div id="st-body"></div>`;
  bindSeg("st-tabs", (k) => { history.replaceState(null, "", `#/s/${id}/${k}`); renderTab(d, k); });
  renderTab(d, tab);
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
    else if (d.extras.kind === "momentum") momentumPanel(root, d);
    else etfPanel(root, d);
  } else if (tab === "returns") {
    root.innerHTML = `<div class="card">${head("Monthly returns", { meta: "%" })}<div class="scroll-x">${monthlyTable(d.monthly)}</div></div>
      <div class="card mt">${head("Positions now", { meta: "% of capital" })}${d.positions.length ? barList(d.positions.map((p) => ({ label: p.ticker, value: p.weight })), color, (v) => pct(v, 1)) : `<div class="empty">Flat</div>`}</div>`;
  } else {
    root.innerHTML = `<div class="card">${head("Evolution", { meta: `config ${d.config_hash}`, info: "Headline metrics recorded after each daily close run. A new config version marks a refinement of the strategy's parameters or logic." })}<div id="st-evo"></div></div>
      <div class="card mt">${head("Parameters", { right: `<a class="meta" href="${REPO}/blob/main/config/strategies.yaml" target="_blank" rel="noopener">edit ↗</a>` })}<pre class="code">${esc(JSON.stringify(d.params, null, 2))}</pre></div>
      <div class="card mt"><div class="rows">
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Turnover / year</span><span class="r">${num(d.metrics.annual_turnover, 1)}×</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Hit rate (days)</span><span class="r">${pct(d.metrics.hit_rate, 0)}</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Avg gross exposure</span><span class="r">${pct(d.metrics.avg_gross_exposure, 0)}</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Backtest</span><span class="r">${fmtDate(d.metrics.start)} – ${fmtDate(d.metrics.end)}</span></div>
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Method</span><a class="r" href="${REPO}/blob/main/docs/STRATEGIES.md" target="_blank" rel="noopener" style="color:var(--accent)">docs ↗</a></div>
      </div></div>`;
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

function momentumPanel(root, d) {
  const x = d.extras, color = colorOf(d.id);
  root.innerHTML = `
    <div class="card">${head("Ranking", { meta: x.mode === "cross_sectional" ? `${d.params.lookback}d − ${d.params.skip}d` : `${d.params.lookback}d trend`, info: x.mode === "cross_sectional" ? `Return over the formation window, skipping the most recent month. The top ${d.params.top_n} are held, equally weighted, rebalanced monthly.` : "Sign of the trailing return decides long or short; each position is sized to the volatility target." })}
      ${barList(x.ranking.map((r) => ({ label: nameOf(r.ticker), sub: r.ticker, value: r.score })), color, (v) => sgnPct(v, 1))}</div>
    <div class="card mt">${head("Rebalances", { meta: "last 12" })}
      <div class="rows">${x.rebalances.slice(-12).reverse().map((r) => `<div class="row" style="grid-template-columns:96px minmax(0,1fr)"><span class="faint mono" style="font-size:12px">${fmtDate(r.date)}</span><span style="font-size:12px;min-width:0">${r.holdings.map((h) => esc((h[0] === "-" ? "Short " : "") + nameOf(h.replace(/^[+-]/, "")))).join(" · ") || "Cash"}</span></div>`).join("")}</div></div>`;
}

function etfPanel(root, d) {
  const x = d.extras, s = x.series, color = colorOf(d.id);
  root.innerHTML = `
    <div class="stats">
      ${stat("Spread z", num(x.z), x.position === 1 ? "long ETF" : x.position === -1 ? "short ETF" : "flat", { klass: Math.abs(x.z ?? 0) >= x.bands.entry ? "hot" : "" })}
      ${stat("Tracking error", pct(x.tracking_error), "3m, annualised")}
      ${stat("Fit R²", num(x.fit_r2), "last refit")}
      ${stat("Basket", `${x.basket.length}`, `weights sum ${num(x.basket_weight_sum)}`)}
    </div>
    <div class="card mt">${head(`Spread z · ${nameOf(x.etf)} vs basket`, { right: seg("ez-range", [["252", "1Y"], ["756", "3Y"], ["100000", "All"]], "252", true), info: "z of the cumulative return gap between the ETF and its replicating basket. Above +" + x.bands.entry + ": ETF rich (short ETF, long basket). Below −" + x.bands.entry + ": the reverse." })}<div id="ez"></div></div>
    <div class="split mt">
      <div class="card">${head("Replicating basket", { meta: `refit ${d.params.refit_every}d` })}${barList(x.basket.map((b) => ({ label: nameOf(b.ticker), sub: b.ticker, value: b.weight })), color, (v) => pct(v, 1))}</div>
      <div class="card">${head(`${x.etf} vs basket`)}<div id="eb"></div></div>
    </div>`;
  const drawZ = (k) => bandChart($("#ez"), s.dates, s.z, x.bands, color, +k);
  drawZ(252);
  bindSeg("ez-range", drawZ);
  lineChart($("#eb"), { dates: s.dates, height: 200, yFormat: (v) => `${v.toFixed(2)}×`,
    series: [{ name: x.etf, values: s.etf, color: cssVar("--ink"), width: 1.5 }, { name: "Basket", values: s.basket, color, width: 1.5 }] });
}

// ------------------------------------------------------------------ history
async function historyView(view) {
  setStatus();
  const [commits, hist] = await Promise.all([getJSON("data/changelog.json").catch(() => []), getJSON("data/history.json").catch(() => [])]);
  view.innerHTML = `
    <div class="page-head"><div><div class="eyebrow">${commits.length} changes</div><h1>History</h1></div></div>
    <div class="card">${head("Sharpe per run", { info: "Recorded after each daily close run, so you can see how strategies and their parameters evolve over time." })}<div id="hs"></div></div>
    <div class="card mt">${head("Changes", { info: "Every commit to the repository. Tags show what changed; config and strategy changes alter results." })}
      ${commits.length ? commits.map((c) => `<div class="commit"><span class="rail"></span><div style="min-width:0">
        <div class="subject">${esc(c.subject)}</div>
        <div class="meta"><span>${fmtDate(c.date.slice(0, 10))}</span><a href="${REPO}/commit/${c.full_sha}" target="_blank" rel="noopener">${c.sha}</a>${c.tags.map((t) => `<span class="tag">${t}</span>`).join("")}</div>
      </div></div>`).join("") : `<div class="empty">No history in this build.</div>`}</div>`;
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
  $$("[data-tab]").forEach((a) => a.classList.toggle("active", a.dataset.tab === tab));
  // keep the page height while the next view renders, so the screen does not collapse and jump
  view.style.minHeight = `${view.offsetHeight}px`;
  const animate = !route.keepScroll;
  try {
    if (tab === "market") await marketView(view, parts[0] === "m" ? parts[1] : "overview", parts[2]);
    else if (!manifest) view.innerHTML = `<div class="empty">No strategy data in this build yet.</div>`;
    else if (parts[0] === "s") await strategy(view, parts[1], parts[2]);
    else if (tab === "history") await historyView(view);
    else await strategies(view);
  } catch (e) {
    view.innerHTML = `<div class="empty">Could not load this view.</div>`;
    console.error(e);
  }
  if (animate) { view.classList.remove("view-enter"); void view.offsetWidth; view.classList.add("view-enter"); }
  if (!route.keepScroll) window.scrollTo(0, 0);
  requestAnimationFrame(() => (view.style.minHeight = ""));
}

async function init() {
  try { startGlobe(document.getElementById("globe")); } catch (e) { console.warn("globe", e); }
  $("#theme").onclick = () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("qd-theme", next); } catch (e) {}
    route.keepScroll = true; route().then(() => (route.keepScroll = false));
  };
  manifest = await getJSON("data/manifest.json").catch(() => null);
  window.addEventListener("hashchange", route);
  document.addEventListener("click", (e) => { if (e.target.closest("button, .tabbar a, .tick-card, .tile, .scard, .row.link, .vrow")) haptic(); });
  route();
}

init();
