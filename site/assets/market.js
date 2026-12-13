// Market overview (home page): rotation, volatility ranges, risk appetite.
import { lineChart, rotationChart, sparkline, cssVar, fmtDate } from "./charts.js";
import { $, getJSON, pct, sgnPct, num, cls, esc, kpi, price } from "./util.js";

const state = { asset: "SPY", days: 252, group: "All" };
const QCOLOR = () => ({
  Leading: cssVar("--up"), Weakening: cssVar("--s4"), Lagging: cssVar("--down"), Improving: cssVar("--s1"),
});
const DAYS = [["6M", 126], ["1Y", 252], ["2Y", 504]];

export async function marketView(view) {
  $("#crumb").textContent = "Market";
  let m;
  try {
    m = await getJSON("data/market.json");
  } catch (e) {
    view.innerHTML = `<div class="empty">No market data in this build yet. Run <code>python -m quantdesk.pipeline</code>.</div>`;
    return;
  }
  const intra = m.intraday;
  $("#badges").innerHTML =
    (m.synthetic ? `<span class="pill warn">Synthetic data</span> ` : "") +
    `<span class="pill">Daily data ${fmtDate(m.asof)}</span>` +
    (intra ? ` <span class="pill">Intraday ${fmtDate(intra.session)} · ${intra.last_bar} ET</span>` : "");

  const r = m.regime;
  const bench = m.assets.find((a) => a.ticker === m.benchmark) || {};
  const qc = QCOLOR();
  const sectors = [...m.sectors].sort((a, b) => b.score - a.score);

  view.innerHTML = `
    ${m.synthetic ? `<div class="banner"><b>Synthetic data.</b> Randomly generated prices for offline development. The published site uses real market data.</div>` : ""}
    <div class="page-head"><div>
      <h1>Market</h1>
      <p class="sub">Where money is moving and how unusual today's moves are. All ranges adapt every run: EWMA volatility (λ ${m.method.ewma_lambda}) and trailing ${m.method.baseline_window}-day baselines. <a href="https://github.com/wombacni/tradestrat_quantdesk/blob/main/docs/MARKET.md" target="_blank" rel="noopener" style="text-decoration:underline">Methods</a></p>
    </div></div>

    <div class="card notes" style="margin-bottom:16px">
      <div class="card-head"><h2>What stands out</h2><span class="hint">rule-based reading of the statistics below, not advice</span></div>
      ${m.notes.length ? `<ul>${m.notes.map((n) => `<li>${esc(n)}</li>`).join("")}</ul>` : `<div class="empty">Nothing statistically unusual right now.</div>`}
    </div>

    <div class="kpis">
      ${kpi(`${m.benchmark} today`, sgnPct(bench.ret_1d, 2), bench.sigma_move != null ? `${num(bench.sigma_move, 1)}σ move${Math.abs(bench.sigma_move) >= 2 ? " · unusual" : ""}` : "", cls(bench.ret_1d))}
      ${r.vix != null ? kpi("VIX", num(r.vix, 1), `${pct(r.vix_pct_1y, 0)} percentile (1y) · ${r.vix_change_1d >= 0 ? "+" : ""}${num(r.vix_change_1d, 1)}`) : ""}
      ${r.vix_term != null ? kpi("VIX / VIX3M", num(r.vix_term, 2), r.vix_term > 1 ? "inverted: near-term stress" : "contango: normal") : ""}
      ${kpi(`${m.benchmark} realized vol`, pct(r.bench_rv), `${pct(r.bench_rv_pct_1y, 0)} percentile (1y)`)}
      ${kpi("Sector correlation", num(r.avg_corr), `60d avg · ${pct(r.avg_corr_pct_1y, 0)} pctl (1y)`)}
      ${kpi("Breadth", pct(r.breadth_50, 0), `above 50d avg · ${pct(r.breadth_200, 0)} above 200d`)}
    </div>

    <div class="grid cols-rot" style="margin-bottom:16px">
      <div class="card"><div class="card-head"><h2>Sector rotation map</h2><span class="hint">vs ${m.benchmark}, tails = last ${m.rotation[0]?.tail.length || 8} weeks</span></div><div id="mk-rrg"></div></div>
      <div class="card"><div class="card-head"><h2>Where the money is going</h2><span class="hint">sorted by relative move + volume-share shift</span></div>
        <div class="table-wrap"><table>
          <thead><tr><th>Sector</th><th class="r">1D vs ${m.benchmark}</th><th class="r">5D</th><th class="r">20D</th><th class="r" title="Share of total sector dollar volume today minus its 20-day average">Vol. share Δ</th><th class="r" title="${intra ? "Volume so far vs the average volume by this time of day" : "Volume vs 20-day average"}">RVOL</th><th>Quadrant</th></tr></thead>
          <tbody>${sectors.map((s) => `<tr class="link" data-t="${s.ticker}">
            <td><span class="mono">${s.ticker}</span> <span class="sector-name">${esc(s.name)}</span></td>
            <td class="r num ${cls(s.rel_1d)}">${sgnPct(s.rel_1d, 2)}</td>
            <td class="r num ${cls(s.rel_5d)}">${sgnPct(s.rel_5d)}</td>
            <td class="r num ${cls(s.rel_20d)}">${sgnPct(s.rel_20d)}</td>
            <td class="r num ${cls(s.shift)}">${s.shift == null ? "–" : `${s.shift > 0 ? "+" : ""}${(s.shift * 100).toFixed(1)} pp`}</td>
            <td class="r num">${rvolCell(s.tod_rvol ?? s.rvol)}</td>
            <td>${s.quadrant ? `<span class="tag" style="border-color:${qc[s.quadrant]};color:${qc[s.quadrant]}">${s.quadrant}</span>` : ""}</td></tr>`).join("")}</tbody>
        </table></div>
      </div>
    </div>

    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Intraday: sectors vs ${m.benchmark}</h2><span class="hint">${intra ? `${fmtDate(intra.session)}, since prior close · leaders and laggards · ${m.benchmark} ${sgnPct(intra.bench_return, 2)}` : ""}</span></div>
      <div id="mk-intra"></div>
    </div>

    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Risk appetite</h2><span class="hint">long-short spreads; z = 5-day move vs its past-year distribution</span></div>
      <div class="table-wrap"><table>
        <thead><tr><th>Spread</th><th>Long / short</th><th class="r">1D</th><th class="r">5D</th><th class="r">20D</th><th class="r">5D z-score</th><th>1 year</th></tr></thead>
        <tbody>${m.spreads.map((s) => `<tr>
          <td>${esc(s.name)}</td><td class="mono" style="color:var(--ink-2)">${s.long.length > 3 ? "cyclicals" : s.long.join("+")} / ${s.short.length > 3 ? "defensives" : s.short.join("+")}</td>
          <td class="r num ${cls(s.d1)}">${sgnPct(s.d1, 2)}</td><td class="r num ${cls(s.d5)}">${sgnPct(s.d5)}</td><td class="r num ${cls(s.d20)}">${sgnPct(s.d20)}</td>
          <td class="r">${zCell(s.z5)}</td>
          <td>${sparkline(s.series.value, cssVar("--s1"))}</td></tr>`).join("")}</tbody>
      </table></div>
    </div>

    <div class="card" style="margin-bottom:16px">
      <div class="card-head"><h2>Volatility monitor</h2>
        <div class="seg" id="mk-group">${["All", ...m.groups].map((g) => `<button data-k="${g}" class="${g === state.group ? "on" : ""}">${g}</button>`).join("")}</div></div>
      <p class="sub" style="margin:-4px 0 12px;font-size:12px">Bar = normal range of ${m.method.realized_window}-day realized volatility (1-year mean ± 2 SD), tick = mean, dot = now. σ move = today's return in units of yesterday's EWMA daily volatility; |σ| ≥ 2 is flagged. A normal distribution would put ~4.6% of days beyond 2σ; the 2σ-days column shows the real rate.</p>
      <div class="table-wrap" id="mk-vol"></div>
    </div>

    <div class="card" id="mk-detail-card">
      <div class="card-head"><h2 id="mk-detail-title"></h2><div class="seg" id="mk-days">${DAYS.map(([k, d]) => `<button data-d="${d}" class="${d === state.days ? "on" : ""}">${k}</button>`).join("")}</div></div>
      <div id="mk-detail-kpis" class="kpis"></div>
      <div id="mk-price"></div>
      <div class="grid cols-2" style="margin-top:16px">
        <div><h2 style="margin-bottom:8px">Daily move in σ</h2><div id="mk-moves"></div></div>
        <div><h2 style="margin-bottom:8px">Realized volatility vs normal range</h2><div id="mk-rv"></div></div>
      </div>
      <div style="margin-top:16px"><h2 style="margin-bottom:8px">Volatility cone</h2><p class="sub" style="margin:0 0 8px;font-size:12px">Realized volatility at each horizon over the past 5 years: full range, interquartile range (box) and median; dot = now.</p><div id="mk-cone"></div></div>
    </div>`;

  rotationChart($("#mk-rrg"), {
    height: 380, colors: qc,
    points: m.rotation.map((p) => ({ ...p, label: p.ticker, name: m.sectors.find((s) => s.ticker === p.ticker)?.name, color: qc[p.quadrant] })),
  });

  if (intra) {
    const pick = [...intra.leaders, ...intra.laggards];
    const palette = [1, 2, 3, 4, 5, 6].map((i) => cssVar(`--s${i}`));
    lineChart($("#mk-intra"), {
      dates: intra.times, timeAxis: true, height: 240, zeroLine: true, yFormat: (v) => sgnPct(v, 2), endLabels: true,
      series: pick.map((t, i) => ({ name: t, values: intra.rel[t], color: palette[i] })),
    });
  } else {
    $("#mk-intra").innerHTML = `<div class="empty">Intraday bars unavailable in this build.</div>`;
  }

  view.querySelectorAll("tr.link[data-t]").forEach((tr) => (tr.onclick = () => selectAsset(m, tr.dataset.t, true)));
  $("#mk-group").addEventListener("click", (e) => {
    if (!e.target.dataset.k) return;
    state.group = e.target.dataset.k;
    [...e.currentTarget.children].forEach((b) => b.classList.toggle("on", b.dataset.k === state.group));
    volTable(m);
  });
  $("#mk-days").addEventListener("click", (e) => {
    if (!e.target.dataset.d) return;
    state.days = +e.target.dataset.d;
    [...e.currentTarget.children].forEach((b) => b.classList.toggle("on", +b.dataset.d === state.days));
    selectAsset(m, state.asset, false);
  });
  volTable(m);
  if (!m.assets.some((a) => a.ticker === state.asset)) state.asset = m.benchmark;
  selectAsset(m, state.asset, false);
}

const rvolCell = (v) => (v == null ? "–" : `<span class="${v >= 1.5 ? "hot" : ""}">${v.toFixed(2)}×</span>`);

function zCell(z) {
  if (z == null) return "–";
  const w = Math.min(Math.abs(z), 3) / 3 * 50;
  const c = z >= 0 ? cssVar("--up") : cssVar("--down");
  return `<span class="zbar"><span class="ztrack"><span style="left:${z >= 0 ? 50 : 50 - w}%;width:${w}%;background:${c}"></span></span><b class="num ${Math.abs(z) >= 2 ? "hot" : ""}">${z > 0 ? "+" : ""}${z.toFixed(1)}</b></span>`;
}

function sigmaCell(v) {
  if (v == null) return "–";
  const big = Math.abs(v) >= 2;
  return big ? `<span class="sig">${v > 0 ? "+" : ""}${v.toFixed(1)}σ</span>` : `<span class="num">${v > 0 ? "+" : ""}${v.toFixed(1)}σ</span>`;
}

function rangeBar(a) {
  if (a.rv == null || a.rv_mean == null) return "";
  const max = Math.max(a.rv_high, a.rv) * 1.1;
  const pos = (v) => `${Math.max(0, Math.min(100, (v / max) * 100))}%`;
  const state = a.rv > a.rv_high ? "above" : a.rv < a.rv_low ? "below" : "inside";
  return `<span class="rangebar" title="normal ${pct(a.rv_low, 0)}–${pct(a.rv_high, 0)}, mean ${pct(a.rv_mean, 0)}, now ${pct(a.rv, 0)}">
    <span class="rb-band" style="left:${pos(Math.max(a.rv_low, 0))};width:calc(${pos(a.rv_high)} - ${pos(Math.max(a.rv_low, 0))})"></span>
    <span class="rb-mean" style="left:${pos(a.rv_mean)}"></span>
    <span class="rb-dot ${state}" style="left:${pos(a.rv)}"></span></span>`;
}

function volTable(m) {
  const rows = m.assets.filter((a) => state.group === "All" || a.group === state.group);
  $("#mk-vol").innerHTML = `<table><thead><tr><th>Asset</th><th class="r">Last</th><th class="r">1D</th><th class="r">σ move</th><th class="r">Realized vol</th><th style="min-width:160px">Normal range</th><th class="r">Vol z</th><th class="r">Pctl 1y</th><th class="r" title="Days beyond 2σ in the past year (normal ≈ 4.6%)">2σ days 1y</th><th class="r" title="Position inside the 20-day Bollinger band, in standard deviations">Band pos.</th></tr></thead>
    <tbody>${rows.map((a) => `<tr class="link ${a.ticker === state.asset ? "selected" : ""}" data-a="${a.ticker}">
      <td><span class="mono">${esc(a.ticker)}</span> <span style="color:var(--ink-2)">${esc(a.name)}</span></td>
      <td class="r num">${price(a.last)}</td>
      <td class="r num ${cls(a.ret_1d)}">${sgnPct(a.ret_1d, 2)}</td>
      <td class="r">${sigmaCell(a.sigma_move)}</td>
      <td class="r num">${pct(a.rv)}</td>
      <td>${rangeBar(a)}</td>
      <td class="r num ${a.rv_z != null && Math.abs(a.rv_z) >= 2 ? "hot" : ""}">${a.rv_z == null ? "–" : (a.rv_z > 0 ? "+" : "") + a.rv_z.toFixed(1)}</td>
      <td class="r num">${pct(a.rv_pct_1y, 0)}</td>
      <td class="r num">${a.two_sigma_days_1y} <span style="color:var(--ink-3)">(${pct(a.two_sigma_rate_1y, 1)})</span></td>
      <td class="r num ${a.band_z != null && Math.abs(a.band_z) >= 2 ? "hot" : ""}">${a.band_z == null ? "–" : (a.band_z > 0 ? "+" : "") + a.band_z.toFixed(1) + "σ"}</td>
    </tr>`).join("")}</tbody></table>`;
  $("#mk-vol").querySelectorAll("tr.link").forEach((tr) => (tr.onclick = () => selectAsset(m, tr.dataset.a, true)));
}

async function selectAsset(m, ticker, scroll) {
  state.asset = ticker;
  document.querySelectorAll("#mk-vol tr.link").forEach((tr) => tr.classList.toggle("selected", tr.dataset.a === ticker));
  const a = m.assets.find((x) => x.ticker === ticker);
  if (!a) return;
  const d = await getJSON(`data/market/${ticker.replace("^", "_")}.json`);
  $("#mk-detail-title").textContent = `${a.ticker} · ${a.name}`;
  $("#mk-detail-kpis").innerHTML = `
    ${kpi("Last", price(a.last), `${sgnPct(a.ret_1d, 2)} today · ${sgnPct(a.ret_ytd)} YTD`, "")}
    ${kpi("Today's move", a.sigma_move == null ? "–" : `${a.sigma_move > 0 ? "+" : ""}${a.sigma_move.toFixed(2)}σ`, Math.abs(a.sigma_move ?? 0) >= 2 ? "beyond the 2σ range" : "inside the 2σ range")}
    ${kpi("Expected daily range", a.ewma_vol == null ? "–" : `±${(a.ewma_vol / Math.sqrt(252) * 100).toFixed(2)}%`, `1σ, EWMA · 2σ ±${(2 * a.ewma_vol / Math.sqrt(252) * 100).toFixed(2)}%`)}
    ${kpi("Realized vol (20d)", pct(a.rv), `normal ${pct(a.rv_low, 0)}–${pct(a.rv_high, 0)} · z ${num(a.rv_z, 1)}`)}
    ${kpi("Vol percentile", pct(a.rv_pct_1y, 0), `1y · ${pct(a.rv_pct_5y, 0)} over 5y`)}
    ${kpi("2σ days, past year", `${a.two_sigma_days_1y}`, `${pct(a.two_sigma_rate_1y, 1)} vs 4.6% if normal`)}`;

  const s = d.series;
  const n = Math.min(state.days, s.dates.length);
  const st = s.dates.length - n;
  const cut = (arr) => arr.slice(st);
  const fut = d.cone.dates.length;
  const pad = (arr, k) => [...arr, ...Array(k).fill(null)];
  const lead = (arr) => [...Array(n - 1).fill(null), cut(s.close).at(-1), ...arr];
  const dates = [...cut(s.dates), ...d.cone.dates];
  const accent = cssVar("--s1");
  lineChart($("#mk-price"), {
    dates, height: 300, yFormat: price,
    ranges: [
      { name: "±2σ band", upper: pad(cut(s.up2), fut), lower: pad(cut(s.lo2), fut), color: accent, opacity: 0.08 },
      { name: "±1σ band", upper: pad(cut(s.up1), fut), lower: pad(cut(s.lo1), fut), color: accent, opacity: 0.12 },
      { name: "2σ expected move", upper: lead(d.cone.up2), lower: lead(d.cone.lo2), color: cssVar("--s2"), opacity: 0.10 },
      { name: "1σ expected move", upper: lead(d.cone.up1), lower: lead(d.cone.lo1), color: cssVar("--s2"), opacity: 0.16 },
    ],
    series: [
      { name: a.ticker, values: pad(cut(s.close), fut), color: cssVar("--ink") },
      { name: "20d mean", values: pad(cut(s.mid), fut), color: accent, width: 1, dash: "4 4" },
    ],
  });

  const serious = "#f18a59";
  lineChart($("#mk-moves"), {
    dates: cut(s.dates), height: 200, legend: false, yFormat: (v) => `${v.toFixed(1)}σ`,
    bands: [{ y: 2, label: "+2σ" }, { y: -2, label: "−2σ" }],
    series: [{ name: "Move", values: cut(s.move), bars: true, color: cssVar("--ink-3"), colorFn: (v) => (Math.abs(v) >= 2 ? serious : cssVar("--axis")) }],
  });
  lineChart($("#mk-rv"), {
    dates: cut(s.dates), height: 200, yFormat: (v) => pct(v, 0), yMin: 0,
    ranges: [{ name: "Normal range", upper: cut(s.rv_high), lower: cut(s.rv_low), color: accent, opacity: 0.14 }],
    series: [
      { name: "Realized vol", values: cut(s.rv), color: accent },
      { name: "1y mean", values: cut(s.rv_mean), color: cssVar("--ink-3"), width: 1, dash: "4 4" },
    ],
  });
  coneTable(d.vol_cone);
  if (scroll) $("#mk-detail-card").scrollIntoView({ behavior: "smooth", block: "start" });
}

function coneTable(cone) {
  if (!cone?.length) { $("#mk-cone").innerHTML = ""; return; }
  const max = Math.max(...cone.map((c) => Math.max(c.max, c.current))) * 1.05;
  const pos = (v) => `${(v / max) * 100}%`;
  $("#mk-cone").innerHTML = `<table><thead><tr><th>Horizon</th><th class="r">Min</th><th class="r">25%</th><th class="r">Median</th><th class="r">75%</th><th class="r">Max</th><th class="r">Now</th><th class="r">Pctl</th><th style="width:40%"></th></tr></thead><tbody>${
    cone.map((c) => `<tr><td>${c.window} days</td><td class="r num">${pct(c.min, 0)}</td><td class="r num">${pct(c.p25, 0)}</td><td class="r num">${pct(c.median, 0)}</td><td class="r num">${pct(c.p75, 0)}</td><td class="r num">${pct(c.max, 0)}</td><td class="r num"><b>${pct(c.current, 0)}</b></td><td class="r num">${pct(c.percentile, 0)}</td>
      <td><span class="cone">
        <span class="c-range" style="left:${pos(c.min)};width:calc(${pos(c.max)} - ${pos(c.min)})"></span>
        <span class="c-iqr" style="left:${pos(c.p25)};width:calc(${pos(c.p75)} - ${pos(c.p25)})"></span>
        <span class="c-med" style="left:${pos(c.median)}"></span>
        <span class="rb-dot ${c.current > c.p75 ? "above" : c.current < c.p25 ? "below" : "inside"}" style="left:${pos(c.current)}"></span>
      </span></td></tr>`).join("")
  }</tbody></table>`;
}
