// QuantDesk: hash router + Strategies and History views. Market lives in market.js.
import { lineChart, cssVar, fmtDate } from "./charts.js";
import { $, $$, getJSON, pct, sgnPct, num, fix1, cls, esc, stat, head, bindInfo, seg, bindSeg, spark, heatStyle, barList, haptic, chips, isoHome, homeZone } from "./util.js";
import { marketView } from "./market.js";
import { startGlobe } from "./globe.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
const FAMILY = { pairs: "Pairs", trend_pullback: "Momentum", opening: "Opening" };
const STATUS = { research: "Research", testing: "Testing", paper: "Paper", live: "Live", retired: "Retired" };
const RANGES = [["252", "1Y"], ["756", "3Y"], ["1260", "5Y"], ["all", "All"]];

let manifest = null;
const series = (i) => cssVar(`--s${(i % 8) + 1}`);
const colorOf = (id) => series(Math.max(0, manifest.strategies.findIndex((s) => s.id === id)));
const shortName = (n) => n.split("·").pop().trim();
const nameOf = (t) => manifest?.names?.[t] || t;
const legs = (pair) => pair.split("/").map(nameOf).join(" / ");
const firstSentence = (t) => (String(t).match(/^.*?[.!?](\s|$)/) || [t])[0].trim();
const statusTag = (s) => `<span class="status-tag">${STATUS[s] || "Research"}</span>`;

function setStatus() {
  if (!manifest) return;
  const at = manifest.generated_at ? ` · ${isoHome(manifest.generated_at)} ${homeZone(Date.parse(manifest.generated_at))}` : "";
  $("#status").innerHTML = `${manifest.synthetic ? '<span class="pill-warn">Synthetic</span>' : ""}<span class="live-dot stale"></span><span>${fmtDate(manifest.data_end).replace(/ \d{4}$/, "")}${at}</span>`;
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
        ${s.summary ? `<div class="sum">${esc(firstSentence(s.summary))}</div>` : ""}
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
const STABS = [["perf", "Performance"], ["signals", "Signals"], ["setup", "Setup"], ["research", "Research"], ["returns", "Returns"]];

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
    ${d.summary ? `<div class="how mt"><span class="how-k">How it works</span><p>${esc(d.summary)}</p>${d.intraday ? `<span class="how-tag">Intraday · flat overnight</span>` : ""}</div>` : ""}
    <div class="subnav mt st-tabs">${seg("st-tabs", STABS, tab)}</div>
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
    else if (d.extras.kind === "pullback") pullbackPanel(root, d);
    else if (d.extras.kind === "opening") openingPanel(root, d);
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
        <div class="row" style="grid-template-columns:1fr auto"><span class="muted">Method</span><a class="r" href="${REPO}/blob/main/docs/STRATEGIES.md" target="_blank" rel="noopener" style="color:var(--accent)">docs ↗</a></div>
      </div></div>
      <details class="card more mt"><summary>Raw parameters</summary><pre class="code">${esc(JSON.stringify(d.params, null, 2))}</pre>
        <a class="meta" href="${REPO}/blob/main/config/strategies.yaml" target="_blank" rel="noopener" style="color:var(--accent)">edit in config ↗</a></details>`;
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

// pullback: watchlist of every asset in the universe with its stage in the setup
const PB_STATUS = {
  in: ["Holding", "in"], triggered: ["Crossed", "go"], armed: ["Armed", "armed"],
  extended: ["No pullback", "idle"], broken: ["Too deep", "idle"], no_trend: ["No trend", "idle"],
};
function pullbackPanel(root, d) {
  const x = d.extras, st = x.stats, p = d.params, color = colorOf(d.id);
  const active = x.assets.filter((a) => ["in", "triggered", "armed"].includes(a.status));
  const count = (k) => x.assets.filter((a) => a.status === k).length;
  const zone = (r) => {
    const lo = Math.min(1, p.retrace) * 100, hi = Math.min(1, p.max_retrace ?? 1) * 100;
    const v = Math.max(0, Math.min(1, r ?? 0)) * 100;
    return `<span class="rzone" title="Pullback ${pct(r, 0)} · zone ${pct(p.retrace, 0)}–${pct(p.max_retrace ?? 1, 0)}"><b style="left:${lo}%;width:${hi - lo}%"></b><i style="left:${v}%"></i></span>`;
  };
  const cols = "minmax(0,1fr) 78px 64px";
  const rowsFor = (list) => list.length ? list.map((a) => {
    const [lbl, k] = PB_STATUS[a.status] || [a.status, "idle"];
    const stopGap = a.last && a.stop ? a.last / a.stop - 1 : null;
    return `<div class="row" style="grid-template-columns:${cols}">
      <div style="min-width:0"><div class="nm-main">${esc(nameOf(a.ticker))}<span class="tk">${esc(a.ticker)}</span></div>
        <div class="sub">up ${sgnPct(a.up_move, 0)} · ${a.status === "in" ? `since ${fmtDate(a.entry_date).replace(/^\d+ /, "")} · stop ${sgnPct(-stopGap, 0)} away` : `MA gap ${sgnPct(a.ma_gap, 1)}`}</div></div>
      <div class="r">${zone(a.retrace)}<div class="sub mono">${pct(a.retrace, 0)}</div></div>
      <div class="r"><span class="pb ${k}">${lbl}</span></div></div>`;
  }).join("") : `<div class="empty">Nothing in a setup right now.</div>`;
  root.innerHTML = `
    <div class="stats">
      ${stat("Holding", `${count("in")}`, `of max ${p.max_positions}`, { meter: count("in") / p.max_positions, meterColor: color })}
      ${stat("Setups", `${count("triggered") + count("armed")}`, `${count("armed")} armed · ${count("triggered")} crossed`)}
      ${stat("Win rate", pct(st.win_rate, 0), `${st.trades} trades · ${st.open ?? 0} open`)}
      ${stat("Avg win / loss", `${sgnPct(st.avg_win, 0)}`, `loss ${sgnPct(st.avg_loss, 0)} · ${num(st.avg_days, 0)} days held`)}
    </div>
    <div class="card mt">${head("Watchlist", { right: chips("pb-f", [["active", "Active"], ["all", `All ${x.assets.length}`]], "active"), info: `Every asset in the universe and where it stands. <b>No trend</b>: up-move below ${pct(p.min_return, 0)}. <b>No pullback</b>: correction smaller than ${pct(p.retrace, 0)} of the move. <b>Too deep</b>: more than ${pct(p.max_retrace ?? 1, 0)}. <b>Armed</b>: in the zone, waiting for the ${p.fast}-day MA to cross above the ${p.slow}-day. <b>Crossed</b>: signal fired but no free slot or already past entry. The bar shows the pullback with the buy zone shaded. Win rate counts open trades at today's price, because the stop-only exit closes mostly losers.` })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Asset</span><span class="r">Pullback</span><span class="r">Stage</span></div>
      <div class="rows" id="pb-rows"></div></div>
    <div class="card mt">${head("Trades", { meta: "latest 15" })}
      <div class="rows">${x.trades.map((t) => `<div class="row" style="grid-template-columns:minmax(0,1fr) auto 64px">
        <div style="min-width:0"><div class="nm-main">${esc(nameOf(t.ticker))}<span class="tk">${esc(t.ticker)}</span></div>
          <div class="sub">${fmtDate(t.entry)} → ${t.exit ? fmtDate(t.exit) : '<span class="up">open</span>'}</div></div>
        <span class="r faint mono" style="font-size:12px">${t.days}d</span><span class="r ${cls(t.ret)}">${sgnPct(t.ret, 1)}</span></div>`).join("") || `<div class="empty">No trades yet.</div>`}</div></div>`;
  const draw = (k) => { $("#pb-rows").innerHTML = rowsFor(k === "all" ? x.assets : active); };
  draw("active");
  bindSeg("pb-f", draw);
}

// opening: session log and the stats that matter for a small intraday sample
function openingPanel(root, d) {
  const x = d.extras, st = x.stats;
  const orb = x.mode === "orb";
  const arrow = (v) => (v > 0 ? '<span class="up">▲</span>' : v < 0 ? '<span class="down">▼</span>' : '<span class="faint">·</span>');
  const sig = st.t_stat == null ? "" : Math.abs(st.t_stat) >= 2 ? "significant" : "not significant yet";
  const cols = "84px 34px minmax(0,1fr) 64px";
  root.innerHTML = `
    <div class="stats">
      ${stat("Hit rate", pct(st.hit_rate, 0), `${st.trades} trades in ${st.sessions} sessions`, { meter: st.hit_rate, meterColor: colorOf(d.id) })}
      ${stat("Profit factor", num(st.profit_factor), `win ${sgnPct(st.avg_win, 2)} · loss ${sgnPct(st.avg_loss, 2)}`, { klass: st.profit_factor > 1 ? "up" : st.profit_factor != null ? "down" : "" })}
      ${stat("t-stat", num(st.t_stat), sig, { klass: Math.abs(st.t_stat ?? 0) >= 2 ? "hot" : "" })}
      ${stat(orb ? "Bias holds" : "Direction holds", pct(st.bias_holds, 0), orb ? "first candle → close" : "first 30 min → last 30 min", { meter: st.bias_holds })}
    </div>
    <div class="note mt">${st.first_date ? `Sample ${fmtDate(st.first_date)} – ${fmtDate(st.last_date)}.` : ""} Free 5-minute data reaches back about 60 days; every close run stores the new day, so the sample grows over time. Treat results under ~250 sessions or with |t| &lt; 2 as unproven.</div>
    <div class="card mt">${head("Sessions", { meta: "latest 20", info: orb ? "Bias = direction of the opening-range candle. Rest = move from the end of the range to the close. Result = trade P&L after costs; blank when the range was never broken in the bias direction." : "Bias = move from yesterday's close to the end of the first 30 minutes. Rest = move over the rest of the day. Result = P&L of trading the final window in the bias direction, after costs." })}
      <div class="rows-head" style="grid-template-columns:${cols}"><span>Date</span><span>Bias</span><span class="r">First · rest</span><span class="r">Result</span></div>
      <div class="rows">${x.sessions.map((r) => `<div class="row" style="grid-template-columns:${cols}">
        <span class="faint mono" style="font-size:12px">${fmtDate(r.date).replace(/ \d{4}$/, "")}</span>
        <span>${arrow(r.side || r.first)}</span>
        <span class="r mono" style="font-size:12px"><span class="${cls(r.first)}">${sgnPct(r.first, 2)}</span> <span class="faint">·</span> <span class="${cls(r.rest)}">${sgnPct(r.rest, 2)}</span></span>
        <span class="r ${cls(r.ret)}">${r.side ? sgnPct(r.ret, 2) : '<span class="faint">no trade</span>'}</span></div>`).join("")}</div></div>`;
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
  const LBL = { min_return: "trend", retrace: "pullback", fast__slow: "MA", fast: "fast MA", exit_on_cross_down: "exit", entry_z: "entry z", z_lookback: "window", max_half_life: "max HL", min_move: "min move", last_minutes: "trade last", or_minutes: "range", stop_atr: "stop ATR" };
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
      <div class="rows-head" style="grid-template-columns:minmax(0,1fr) 48px 48px 44px"><span>Parameters</span><span class="r">IS</span><span class="r">OOS</span><span class="r">${d.intraday ? "Trades" : "Moves"}</span></div>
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
