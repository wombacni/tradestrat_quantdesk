// QuantDesk dashboard: hash router + views. Reads the JSON the pipeline writes to ./data.
import { lineChart, sparkline, cssVar, fmtDate } from "./charts.js";
import { $, getJSON, pct, sgnPct, num, fix1, cls, esc, kpi, heatStyle, barList } from "./util.js";
import { marketView } from "./market.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
const FAMILY = { pairs: "Pairs", momentum: "Momentum", etf_tracking: "ETF tracking" };
const series = (i) => cssVar(`--s${(i % 8) + 1}`);

let manifest;
const colorOf = (id) => series(manifest.strategies.findIndex((s) => s.id === id));

// ------------------------------------------------------------------ shell
function renderShell() {
  const groups = {};
  for (const s of manifest.strategies) (groups[s.family] ??= []).push(s);
  let html = `<a class="primary" href="#/" data-route="/"><span class="nav-ico">◉</span><span class="nav-name">Market</span></a>
    <a class="primary" href="#/strategies" data-route="/strategies"><span class="nav-ico">◆</span><span class="nav-name">Strategies</span></a>`;
  for (const [fam, list] of Object.entries(groups)) {
    html += `<div class="nav-label">${FAMILY[fam] || fam}</div>`;
    for (const s of list)
      html += `<a href="#/s/${s.id}" data-route="/s/${s.id}"><span class="dot" style="background:${colorOf(s.id)}"></span><span class="nav-name">${esc(shortName(s.name))}</span></a>`;
  }
  html += `<div class="nav-label">Project</div><a href="#/changelog" data-route="/changelog">Changelog &amp; history</a><a href="${REPO}/tree/main/docs" target="_blank" rel="noopener">Docs ↗</a>`;
  $("#nav").innerHTML = html;
  $("#foot").innerHTML = `Build <span class="mono">${manifest.git_sha || "local"}</span><br>${fmtDate(manifest.generated_at.slice(0, 10))}`;
  strategyBadges();
}
function strategyBadges() {
  $("#badges").innerHTML =
    (manifest.synthetic ? `<span class="pill warn">Synthetic data</span> ` : "") +
    `<span class="pill">Data through ${fmtDate(manifest.data_end)}</span> <span class="pill">${manifest.cost_bps} bps costs</span>`;
}
const shortName = (n) => n.split("·").pop().trim();


function syntheticBanner() {
  return manifest.synthetic
    ? `<div class="banner"><b>Synthetic data.</b> These numbers come from randomly generated prices used for offline development. The published site is built from real market data by the daily GitHub Actions job.</div>`
    : "";
}

// range control: slices + rebases growth-of-$1 series
const RANGES = [["1Y", 252], ["3Y", 756], ["5Y", 1260], ["All", Infinity]];
function rangeSeg(id, active) {
  return `<div class="seg" id="${id}">${RANGES.map(([k]) => `<button data-k="${k}" class="${k === active ? "on" : ""}">${k}</button>`).join("")}</div>`;
}
function sliceRebase(dates, lists, days, perWeek = false) {
  const n = perWeek ? Math.ceil(days / 5) : days;
  const start = Math.max(0, dates.length - n);
  const out = { dates: dates.slice(start), lists: lists.map((l) => l.slice(start)) };
  out.lists = out.lists.map((l) => {
    const b = l.find((v) => v != null);
    return l.map((v) => (v == null || !b ? null : v / b));
  });
  return out;
}
function bindRange(id, onPick) {
  $(`#${id}`).addEventListener("click", (e) => {
    const k = e.target.dataset.k;
    if (!k) return;
    [...e.currentTarget.children].forEach((b) => b.classList.toggle("on", b.dataset.k === k));
    onPick(RANGES.find((r) => r[0] === k)[1]);
  });
}

// ------------------------------------------------------------------ strategies overview
const STATUS = { research: "Research", testing: "Testing", paper: "Paper trading", live: "Live", retired: "Retired" };
const statusTag = (s) => `<span class="tag status-${s || "research"}">${STATUS[s] || s || "Research"}</span>`;

async function overview(view) {
  $("#crumb").textContent = "Strategies";
  const p = manifest.portfolio;
  const m = p.metrics;
  const bench = manifest.strategies[0] ? (await getJSON(`data/strategies/${manifest.strategies[0].id}.json`)).benchmark_metrics : {};
  view.innerHTML = `
    ${syntheticBanner()}
    <div class="page-head"><div>
      <h1>Strategies</h1>
      <p class="sub">Create, test, evaluate and refine. Each strategy is a config entry with a lifecycle status; every change is versioned (see Changelog &amp; history). Below: equal-weight portfolio of ${manifest.strategies.length} strategies, rebalanced daily, versus ${manifest.benchmark}. Net of ${manifest.cost_bps} bps transaction costs, no cash yield.</p>
    </div></div>
    <div class="kpis">
      ${kpi("CAGR", pct(m.cagr), `${manifest.benchmark} ${pct(bench.cagr)}`, cls(m.cagr))}
      ${kpi("Sharpe", num(m.sharpe), `${manifest.benchmark} ${num(bench.sharpe)}`)}
      ${kpi("Max drawdown", pct(m.max_drawdown), `${manifest.benchmark} ${pct(bench.max_drawdown)}`, "down")}
      ${kpi("Volatility", pct(m.vol), `${manifest.benchmark} ${pct(bench.vol)}`)}
      ${kpi("YTD", sgnPct(m.ytd), "", cls(m.ytd))}
      ${kpi("Corr. to " + manifest.benchmark, num(m.correlation), `beta ${num(m.beta)}`)}
    </div>
    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Growth of $1</h2>${rangeSeg("ov-range", "All")}</div>
      <div id="ov-equity"></div>
    </div>
    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Strategies</h2><span class="hint">Click a row for details</span></div>
      <div class="table-wrap"><table>
        <thead><tr><th>Strategy</th><th>Status</th><th>Family</th><th>2y trend</th><th class="r">CAGR</th><th class="r">Sharpe</th><th class="r">Max DD</th><th class="r">Vol</th><th class="r">YTD</th><th class="r">1M</th><th class="r">Exposure</th></tr></thead>
        <tbody>${manifest.strategies.map((s) => {
          const t = s.metrics;
          return `<tr class="link" data-id="${s.id}">
            <td><span class="swatch" style="background:${colorOf(s.id)}"></span>${esc(s.name)}</td>
            <td>${statusTag(s.status)}</td>
            <td><span class="tag">${FAMILY[s.family] || s.family}</span></td>
            <td>${sparkline(s.spark, colorOf(s.id))}</td>
            <td class="r num ${cls(t.cagr)}">${pct(t.cagr)}</td>
            <td class="r num">${num(t.sharpe)}</td>
            <td class="r num">${pct(t.max_drawdown)}</td>
            <td class="r num">${pct(t.vol)}</td>
            <td class="r num ${cls(t.ytd)}">${sgnPct(t.ytd)}</td>
            <td class="r num ${cls(t.last_1m)}">${sgnPct(t.last_1m)}</td>
            <td class="r num">${pct(t.avg_gross_exposure, 0)}</td></tr>`;
        }).join("")}</tbody>
      </table></div>
    </div>
    <div class="card">
      <div class="card-head"><h2>Correlation of daily returns</h2><span class="hint">Low correlation = diversification</span></div>
      <div class="table-wrap" id="ov-corr"></div>
    </div>`;

  view.querySelectorAll("tr.link").forEach((tr) => (tr.onclick = () => (location.hash = `#/s/${tr.dataset.id}`)));

  const ps = p.series;
  const names = [
    { key: "equity", name: "Portfolio", color: cssVar("--ink"), width: 2.5 },
    { key: "benchmark", name: manifest.benchmark, color: cssVar("--ink-3"), dash: "4 4" },
    ...manifest.strategies.map((s) => ({ key: s.id, name: shortName(s.name), color: colorOf(s.id), width: 1.5 })),
  ];
  const draw = (days) => {
    const r = sliceRebase(ps.dates, names.map((n) => ps[n.key]), days, true);
    lineChart($("#ov-equity"), {
      dates: r.dates, height: 320, yFormat: (v) => `${v.toFixed(2)}×`,
      series: names.map((n, i) => ({ ...n, values: r.lists[i] })),
    });
  };
  draw(Infinity);
  bindRange("ov-range", draw);

  // correlation matrix, diverging blue (+) / red (-) around a gray midpoint
  const { ids, matrix } = manifest.correlation;
  const name = (id) => shortName(manifest.strategies.find((s) => s.id === id)?.name || id);
  $("#ov-corr").innerHTML = `<table class="heat" style="table-layout:fixed"><thead><tr><th></th>${ids.map((id) => `<th>${esc(name(id))}</th>`).join("")}</tr></thead><tbody>${
    matrix.map((row, i) => `<tr><td class="year">${esc(name(ids[i]))}</td>${row.map((v) => `<td style="${heatStyle(v, 1)}" title="${num(v)}">${num(v)}</td>`).join("")}</tr>`).join("")
  }</tbody></table>`;
}


// ------------------------------------------------------------------ strategy
async function strategy(view, id) {
  const d = await getJSON(`data/strategies/${id}.json`);
  const m = d.metrics, b = d.benchmark_metrics;
  const color = colorOf(id);
  $("#crumb").textContent = `${FAMILY[d.family] || d.family} / ${shortName(d.name)}`;
  view.innerHTML = `
    ${syntheticBanner()}
    <div class="page-head"><div>
      <h1><span class="swatch" style="background:${color};width:14px;height:14px;border-radius:4px"></span>${esc(d.name)}</h1>
      <p class="sub">${statusTag(d.status)} ${m.start ? `${fmtDate(m.start)} to ${fmtDate(m.end)}` : ""} · config <span class="mono">${d.config_hash}</span> · <a href="${REPO}/blob/main/docs/STRATEGIES.md" target="_blank" rel="noopener" style="text-decoration:underline">How it works</a></p>
    </div></div>
    <div class="kpis">
      ${kpi("CAGR", pct(m.cagr), `${d.benchmark} ${pct(b.cagr)}`, cls(m.cagr))}
      ${kpi("Sharpe", num(m.sharpe), `Sortino ${num(m.sortino)}`)}
      ${kpi("Max drawdown", pct(m.max_drawdown), `Calmar ${num(m.calmar)}`, "down")}
      ${kpi("Volatility", pct(m.vol), `beta ${num(m.beta)} · corr ${num(m.correlation)}`)}
      ${kpi("Time in market", pct(m.time_in_market, 0), `avg gross ${pct(m.avg_gross_exposure, 0)}`)}
      ${kpi("Turnover / yr", `${num(m.annual_turnover, 1)}×`, `hit rate ${pct(m.hit_rate, 0)}`)}
    </div>
    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Growth of $1</h2>${rangeSeg("st-range", "All")}</div>
      <div id="st-equity"></div>
    </div>
    <div class="grid cols-2" style="margin-bottom:16px">
      <div class="card"><div class="card-head"><h2>Drawdown</h2></div><div id="st-dd"></div></div>
      <div class="card"><div class="card-head"><h2>Rolling 6-month Sharpe</h2></div><div id="st-rs"></div></div>
    </div>
    <div id="family"></div>
    <div class="grid cols-3" style="margin-top:16px">
      <div class="card"><div class="card-head"><h2>Monthly returns</h2><span class="hint">% per month · year total</span></div><div class="table-wrap" id="st-monthly"></div></div>
      <div class="card"><div class="card-head"><h2>Current positions</h2><span class="hint">% of capital</span></div><div id="st-pos"></div></div>
    </div>
    <div class="card" style="margin-top:16px">
      <details class="params"><summary>Parameters</summary><pre>${esc(JSON.stringify(d.params, null, 2))}</pre></details>
    </div>
    <div class="card" style="margin-top:16px">
      <div class="card-head"><h2>Evolution</h2><span class="hint">headline metrics per daily run; a new config version marks a refinement</span></div>
      <div id="st-evo"></div>
    </div>`;
  evolution(id, d);

  const s = d.series;
  const drawEq = (days) => {
    const r = sliceRebase(s.dates, [s.equity, s.benchmark], days);
    lineChart($("#st-equity"), {
      dates: r.dates, height: 300, endLabels: true, yFormat: (v) => `${v.toFixed(2)}×`,
      series: [
        { name: shortName(d.name), values: r.lists[0], color },
        { name: d.benchmark, values: r.lists[1], color: cssVar("--ink-3"), dash: "4 4" },
      ],
    });
  };
  drawEq(Infinity);
  bindRange("st-range", drawEq);
  lineChart($("#st-dd"), { dates: s.dates, height: 200, yFormat: (v) => pct(v, 0),
    series: [{ name: "Drawdown", values: s.drawdown, color: cssVar("--down"), area: true }] });
  lineChart($("#st-rs"), { dates: s.dates, height: 200, zeroLine: true, yFormat: (v) => v.toFixed(1),
    series: [{ name: "Sharpe", values: s.rolling_sharpe, color }] });

  $("#st-monthly").innerHTML = monthlyTable(d.monthly);
  $("#st-pos").innerHTML = d.positions.length
    ? barList(d.positions.map((p) => ({ label: p.ticker, value: p.weight })), color, (v) => pct(v, 1))
    : `<div class="empty">Flat - no open positions</div>`;

  const fam = $("#family");
  if (d.extras.kind === "pairs") pairsPanel(fam, d);
  else if (d.extras.kind === "momentum") momentumPanel(fam, d);
  else if (d.extras.kind === "etf_tracking") etfPanel(fam, d);
}

async function evolution(id, d) {
  const hist = (await getJSON("data/history.json").catch(() => [])).filter((h) => h.strategy_id === id);
  const box = $("#st-evo");
  if (!box) return;
  const versions = [];
  for (const h of hist) if (!versions.length || versions.at(-1).config_hash !== h.config_hash) versions.push(h);
  const table = versions.length ? `<div class="table-wrap"><table><thead><tr><th>From</th><th>Config version</th><th>Build</th><th class="r">Sharpe at change</th><th class="r">CAGR at change</th></tr></thead><tbody>${
    versions.slice().reverse().map((v) => `<tr><td class="num">${fmtDate(v.date)}</td><td class="mono">${v.config_hash}${v.config_hash === d.config_hash ? " (current)" : ""}</td><td class="mono"><a href="${REPO}/commit/${v.git_sha}" target="_blank" rel="noopener">${v.git_sha || "–"}</a></td><td class="r num">${num(v.sharpe)}</td><td class="r num">${pct(v.cagr)}</td></tr>`).join("")
  }</tbody></table></div>` : "";
  if (hist.length < 2) {
    box.innerHTML = `<div class="empty">Recorded after each daily run. Current config version <span class="mono">${d.config_hash}</span>.</div>${table}`;
    return;
  }
  box.innerHTML = `<div id="st-evo-chart"></div>${table}`;
  lineChart($("#st-evo-chart"), { dates: hist.map((h) => h.date), height: 180, legend: false, yFormat: (v) => v.toFixed(2),
    series: [{ name: "Sharpe", values: hist.map((h) => h.sharpe), color: colorOf(id) }] });
}

function monthlyTable(rows) {
  const years = [...new Set(rows.map((r) => r.y))].sort((a, b) => b - a);
  const by = Object.fromEntries(rows.map((r) => [`${r.y}-${r.m}`, r.r]));
  const head = `<tr><th></th>${"JFMAMJJASOND".split("").map((c) => `<th>${c}</th>`).join("")}<th>Year</th></tr>`;
  const body = years.map((y) => {
    let tot = 1;
    const cells = Array.from({ length: 12 }, (_, i) => {
      const v = by[`${y}-${i + 1}`];
      if (v == null) return "<td></td>";
      tot *= 1 + v;
      return `<td style="${heatStyle(v, 0.06)}" title="${pct(v, 2)}">${fix1(v * 100)}</td>`;
    }).join("");
    return `<tr><td class="year">${y}</td>${cells}<td style="${heatStyle(tot - 1, 0.25)}"><b>${fix1((tot - 1) * 100)}</b></td></tr>`;
  }).join("");
  return `<table class="heat"><thead>${head}</thead><tbody>${body}</tbody></table>`;
}


// ---------------------------------------------------------------- family panels
function pairsPanel(root, d) {
  const x = d.extras;
  const posLabel = (p) => (p === 1 ? "Long spread" : p === -1 ? "Short spread" : "Flat");
  root.innerHTML = `
    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Pairs</h2><span class="hint">Trades only while cointegration p &lt; ${d.params.coint_pvalue}</span></div>
      <div class="table-wrap"><table><thead><tr><th>Pair</th><th class="r">z-score</th><th class="r">Hedge β</th><th class="r">Coint. p</th><th class="r">Half-life</th><th>Position</th><th class="r">Trades</th><th class="r">P&amp;L</th></tr></thead>
      <tbody>${x.pairs.map((p, i) => `<tr class="link" data-i="${i}">
        <td class="mono">${p.pair}</td><td class="r num">${num(p.z)}</td><td class="r num">${num(p.beta)}</td>
        <td class="r num">${num(p.coint_pvalue, 3)}</td><td class="r num">${p.half_life_days ? p.half_life_days.toFixed(0) + "d" : "–"}</td>
        <td>${posLabel(p.position)}</td><td class="r num">${p.trades}</td><td class="r num ${cls(p.pnl)}">${sgnPct(p.pnl)}</td></tr>`).join("")}</tbody></table></div>
    </div>
    <div class="grid cols-2">
      <div class="card"><div class="card-head"><h2 id="pz-title">Spread z-score</h2>${rangeSeg("pz-range", "1Y")}</div><div id="pz"></div></div>
      <div class="card"><div class="card-head"><h2 id="pp-title">Pair P&amp;L</h2></div><div id="pp"></div></div>
    </div>`;
  let sel = 0, days = 252;
  const draw = () => {
    const p = x.pairs[sel];
    if (!p) return;
    root.querySelectorAll("tr.link").forEach((tr) => tr.classList.toggle("selected", +tr.dataset.i === sel));
    $("#pz-title").textContent = `Spread z-score · ${p.pair}`;
    $("#pp-title").textContent = `P&L contribution · ${p.pair}`;
    const n = Math.min(days, p.series.dates.length), st = p.series.dates.length - n;
    const b = x.bands;
    lineChart($("#pz"), {
      dates: p.series.dates.slice(st), height: 240, yFormat: (v) => v.toFixed(1), legend: false,
      bands: [{ y: b.entry, label: `+${b.entry}` }, { y: -b.entry, label: `−${b.entry}` }, { y: b.exit }, { y: -b.exit }],
      series: [{ name: "z", values: p.series.z.slice(st), color: colorOf(d.id) }],
    });
    lineChart($("#pp"), {
      dates: p.series.dates, height: 240, yFormat: (v) => `${v.toFixed(2)}×`,
      series: [{ name: "P&L", values: p.series.pnl, color: colorOf(d.id) }],
    });
  };
  root.querySelectorAll("tr.link").forEach((tr) => (tr.onclick = () => { sel = +tr.dataset.i; draw(); }));
  bindRange("pz-range", (k) => { days = k; draw(); });
  draw();
}

function momentumPanel(root, d) {
  const x = d.extras;
  const color = colorOf(d.id);
  root.innerHTML = `
    <div class="grid cols-2">
      <div class="card"><div class="card-head"><h2>Momentum ranking</h2><span class="hint">${x.mode === "cross_sectional" ? `${d.params.lookback}d return, skipping ${d.params.skip}d` : `${d.params.lookback}d trend`}</span></div>
        ${barList(x.ranking.map((r) => ({ label: r.ticker, value: r.score })), color, (v) => sgnPct(v, 1))}
      </div>
      <div class="card"><div class="card-head"><h2>Rebalance history</h2><span class="hint">last 12 month-ends</span></div>
        <div class="table-wrap"><table><thead><tr><th>Date</th><th>Holdings</th></tr></thead><tbody>
          ${x.rebalances.slice(-12).reverse().map((r) => `<tr><td class="num">${fmtDate(r.date)}</td><td class="mono" style="white-space:normal">${r.holdings.join(" · ") || "cash"}</td></tr>`).join("")}
        </tbody></table></div>
      </div>
    </div>`;
}

function etfPanel(root, d) {
  const x = d.extras, s = x.series;
  const color = colorOf(d.id);
  root.innerHTML = `
    <div class="kpis">
      ${kpi("Basket fit R²", num(x.fit_r2), "last refit")}
      ${kpi("Tracking error", pct(x.tracking_error), "ETF vs basket, 3m annualised")}
      ${kpi("Spread z-score", num(x.z), x.position === 1 ? "long ETF / short basket" : x.position === -1 ? "short ETF / long basket" : "flat")}
      ${kpi("Basket weight sum", num(x.basket_weight_sum), `${x.basket.length} names`)}
    </div>
    <div class="grid cols-2" style="margin-bottom:16px">
      <div class="card"><div class="card-head"><h2>Spread z-score · ${x.etf} vs basket</h2>${rangeSeg("ez-range", "1Y")}</div><div id="ez"></div></div>
      <div class="card"><div class="card-head"><h2>${x.etf} vs replicating basket</h2></div><div id="eb"></div></div>
    </div>
    <div class="grid cols-2">
      <div class="card"><div class="card-head"><h2>Replicating basket</h2><span class="hint">NNLS weights, refit every ${d.params.refit_every}d</span></div>
        ${barList(x.basket.map((b) => ({ label: b.ticker, value: b.weight })), color, (v) => pct(v, 1))}</div>
      <div class="card"><div class="card-head"><h2>Rolling tracking error</h2></div><div id="ete"></div></div>
    </div>`;
  const drawZ = (days) => {
    const n = Math.min(days, s.dates.length), st = s.dates.length - n;
    lineChart($("#ez"), {
      dates: s.dates.slice(st), height: 240, legend: false, yFormat: (v) => v.toFixed(1),
      bands: [{ y: x.bands.entry, label: `+${x.bands.entry}` }, { y: -x.bands.entry, label: `−${x.bands.entry}` }, { y: x.bands.exit }, { y: -x.bands.exit }],
      series: [{ name: "z", values: s.z.slice(st), color }],
    });
  };
  drawZ(252);
  bindRange("ez-range", drawZ);
  lineChart($("#eb"), { dates: s.dates, height: 240, yFormat: (v) => `${v.toFixed(2)}×`,
    series: [{ name: x.etf, values: s.etf, color: cssVar("--ink") }, { name: "Basket", values: s.basket, color }] });
  lineChart($("#ete"), { dates: s.dates, height: 200, yFormat: (v) => pct(v, 0),
    series: [{ name: "Tracking error", values: s.tracking_error, color }] });
}

// ------------------------------------------------------------------ changelog
async function changelog(view) {
  $("#crumb").textContent = "Changelog";
  const [commits, history] = await Promise.all([
    getJSON("data/changelog.json").catch(() => []),
    getJSON("data/history.json").catch(() => []),
  ]);
  view.innerHTML = `
    <div class="page-head"><div><h1>Changelog</h1>
      <p class="sub">Every change to the code, the strategy configuration and the dashboard, straight from the git history. Tags show what a commit touched; <b>config</b> and <b>strategy</b> changes alter results.</p></div></div>
    <div class="card" style="margin-bottom:16px"><div class="card-head"><h2>Sharpe ratio over time</h2><span class="hint">recorded by the daily run</span></div><div id="hist"></div></div>
    <div class="card"><div class="timeline">${commits.length ? commits.map((c) => `
      <div class="commit"><div class="when">${fmtDate(c.date.slice(0, 10))}</div><div>
        <div class="subject">${esc(c.subject)}</div>
        ${c.body ? `<pre>${esc(c.body)}</pre>` : ""}
        <div class="meta"><a class="mono" href="${REPO}/commit/${c.full_sha}" target="_blank" rel="noopener">${c.sha}</a>${c.tags.map((t) => `<span class="tag">${t}</span>`).join("")}</div>
      </div></div>`).join("") : `<div class="empty">No commit history in this build.</div>`}</div></div>`;

  const dates = [...new Set(history.map((h) => h.date))].sort();
  if (dates.length < 2) {
    $("#hist").innerHTML = `<div class="empty">The daily job records headline metrics each run. The chart appears after the second run.</div>`;
    return;
  }
  const ids = manifest.strategies.map((s) => s.id);
  lineChart($("#hist"), {
    dates, height: 240, yFormat: (v) => v.toFixed(2),
    series: ids.map((id) => ({
      name: shortName(manifest.strategies.find((s) => s.id === id).name), color: colorOf(id),
      values: dates.map((dt) => history.find((h) => h.date === dt && h.strategy_id === id)?.sharpe ?? null),
    })),
  });
}

// ------------------------------------------------------------------ router
async function route() {
  const view = $("#view");
  const path = location.hash.replace(/^#/, "") || "/";
  document.querySelectorAll("#nav a[data-route]").forEach((a) => a.classList.toggle("active", a.dataset.route === path));
  $("#crumb").textContent = "Market";
  try {
    if (path === "/" || path.startsWith("/?")) { await marketView(view); }
    else if (!manifest) view.innerHTML = `<div class="empty">No strategy data in this build yet.</div>`;
    else {
      strategyBadges();
      if (path.startsWith("/s/")) await strategy(view, path.slice(3));
      else if (path === "/changelog") await changelog(view);
      else await overview(view);
    }
  } catch (e) {
    view.innerHTML = `<div class="empty">Could not load this view: ${esc(e.message)}</div>`;
    console.error(e);
  }
  window.scrollTo(0, 0);
}

async function init() {
  $("#theme").onclick = () => {
    const next = document.documentElement.dataset.theme === "light" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("qd-theme", next); } catch (e) {}
    if (manifest) renderShell();
    route();
  };
  manifest = await getJSON("data/manifest.json").catch(() => null);
  if (manifest) renderShell();
  else $("#nav").innerHTML = `<a class="primary" href="#/" data-route="/">Market</a>`;
  window.addEventListener("hashchange", route);
  route();
}

init();
