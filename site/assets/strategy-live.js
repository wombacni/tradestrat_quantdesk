// The live build of a strategy: the backtest of this build, signals by family, setup, research grid, returns.
import { $$, esc, getJSON, pct, sgnPct, num, fix1, cls, clamp, capCls, more, tip } from "./util.js";
import { icon } from "./icons.js";
import { swipeTabs } from "./swipe-tabs.js";
import { fmtDate, card, head, infoBtn, none, table, shortName } from "./lab-kit.js";
import { loadLive, loadManifest, loadRuns, loadLab } from "./lab-data.js";
import { tickerHtml, namedHtml, nameOf as fullName } from "./tickers.js";
import { linesChart } from "./charts.js";
import { fullTable, fPrice } from "./full-table.js";
import { pointsChart, heatStyle, readoutHtml } from "./charts-lab.js";
import { reveal } from "./reveal.js";

const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
export const STABS = [["perf", "Performance"], ["signals", "Signals"], ["setup", "Setup"], ["research", "Research"], ["returns", "Returns"], ["full", "Full history"]];
const RANGES = [["252", "1Y"], ["756", "3Y"], ["1260", "5Y"], ["all", "All"]];
const PHONE_ROWS = 8; // long lists of the live panels show this many on a phone
const NO_DATA = "The data for this strategy is not in this build.";

// ------------------------------------------------------------------ small pieces
const capRow = (grp, i, n) => ` ${capCls(i, n, PHONE_ROWS)}" data-grp="${grp}`; // goes inside class="..."
const capMore = (grp, n) => {
  const b = more(grp, n, n, { phone: PHONE_ROWS });
  return b ? `<div class="more-wrap">${b}</div>` : "";
};
const OWN = "var(--s1)"; // the strategy is blue in every research chart; the benchmark grey
const stat = (k, v, s = "", { klass = "", meter = null, meterColor = "" } = {}) => `<div class="sd-st"><small>${k}</small><b class="${klass}">${v}</b>${s ? `<span>${s}</span>` : ""}${meter == null || !Number.isFinite(meter) ? "" : `<i class="sd-meter"><i style="width:${Math.max(2, Math.min(100, meter * 100))}%${meterColor ? `;background:${meterColor}` : ""}"></i></i>`}</div>`;
const stats = (...cells) => `<div class="sd-stats">${cells.join("")}</div>`;
const segHtml = (name, items, active, label) => `<div class="seg ${name}" role="group" aria-label="${label}">${items.map(([k, l]) => `<button type="button" data-k="${k}" aria-pressed="${k === active}"><span>${l}</span></button>`).join("")}</div>`;
function onSeg(el, signal, pick) {
  el?.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b || !el.contains(b)) return;
    $$("button", el).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    pick(b.dataset.k);
  }, { signal });
}

/** A line chart with its readout above it: the date and the value of every line, the latest until one is touched. */
function lines(host, { x, series, fmt, label, signal, ...rest }) {
  host.innerHTML = `<div class="readout sd-read" aria-live="off"></div><div class="sd-plot"></div>`;
  const out = host.firstElementChild;
  let data = { x, series };
  const read = (i) => {
    const k = i ?? data.x.length - 1;
    out.innerHTML = k < 0 ? "" : readoutHtml([["Date", data.x[k] ? fmtDate(data.x[k]) : "–"], ...data.series.map((s) => [s.name, s.values[k] == null ? "–" : fmt(s.values[k])])]);
  };
  read(null);
  const chart = linesChart(host.lastElementChild, { x, series, fmt, label, signal, onRead: read, ...rest });
  return { redraw(patch) { data = { ...data, ...patch }; chart.redraw(patch); read(null); } };
}

export function sliceRebase(dates, list, k) {
  const days = k === "all" ? Infinity : +k;
  const start = Math.max(0, dates.length - days);
  return {
    dates: dates.slice(start),
    lists: list.map((l) => {
      const s = l.slice(start);
      const b = s.find((v) => v != null);
      return s.map((v) => (v == null || !b ? null : v / b));
    }),
  };
}

// ------------------------------------------------------------------ entry points
/** A strategy without a research record says so instead of showing a result. */
export const noRecord = () => `<section class="rs-card sd-norec" aria-label="Evidence"><div class="rs-h"><h3>Evidence</h3>${infoBtn("sd-no-rec", "Evidence")}<span class="rs-meta"><span>research record</span></span></div>
  <div class="info" id="sd-no-rec">No research record is on file for it yet. The backtest figures below were measured on the data it was designed on, so they say little about the future.</div>
  <p class="sd-verdict">Not yet evaluated on the large data set.</p></section>`;

/** `d` is the live file (or its id). */
export async function renderUnrecorded(root, d, sub, opts = {}) {
  root.innerHTML = `<div class="sd-tab">${noRecord()}<div class="sd-live"></div></div>`;
  await renderLive(root.querySelector(".sd-live"), typeof d === "string" ? d : d?.id, sub, opts);
}

export async function renderLive(root, id, sub, { signal, onSub } = {}) {
  const [d, man] = await Promise.all([loadLive(id).catch(() => null), loadManifest().catch(() => null)]);
  if (signal?.aborted) return;
  if (!d) { root.innerHTML = none(NO_DATA); return; }
  content(root, d, man, sub, { signal, onSub });
  swipeTabs(root, { signal });
}

/** The page of one live file; also what the Node checks render. */
export function content(root, d, man, sub, { signal, onSub } = {}) {
  const tabs = STABS.filter(([k]) => k !== "full" || d.full); // only a private build has the whole history
  let cur = tabs.some(([k]) => k === sub) ? sub : "perf";
  const m = d.metrics;
  root.innerHTML = `<div class="sd-tab">
    ${d.summary ? card("How it works", `${clamp(esc(d.summary))}${d.intraday ? `<span class="sd-tag sd-flat">Intraday · flat overnight</span>` : ""}`) : ""}
    ${card("Backtest in this build", stats(
      stat("CAGR", pct(m.cagr), `${esc(d.benchmark)} ${pct(d.benchmark_metrics.cagr)}`, { klass: cls(m.cagr) }),
      stat("Sharpe, total return", num(m.sharpe), `Sortino ${num(m.sortino)}`),
      stat("Max drawdown", pct(m.max_drawdown), `Calmar ${num(m.calmar)}`, { klass: "down" }),
      stat("Volatility", pct(m.vol), `in the market ${pct(m.time_in_market, 0)} of the time`),
    ), { meta: `${fmtDate(m.start)} – ${fmtDate(m.end)}`, info: `This strategy replayed over this build's data, after ${d.cost_bps} bps costs per unit of turnover. It is a simulation on the data the strategy was designed on, not an out-of-sample test: for that, see the research record. CAGR = average yearly growth; Sharpe ratio = return per unit of risk, here with no T-bill rate taken off, so not comparable with the figures above; max drawdown = the worst fall from a peak.` })}
    <div class="pills sd-subs" data-swipe-tabs role="group" aria-label="Live build">${tabs.map(([k, l]) => `<button type="button" class="pill" data-k="${k}" aria-pressed="${k === cur}">${l}</button>`).join("")}</div>
    <div class="sd-body" data-swipe-body></div>
  </div>`;
  const body = root.querySelector(".sd-body");
  let ctrl = null;
  const draw = () => {
    ctrl?.abort();
    ctrl = new AbortController(); // the charts of the last sub page go with it
    signal?.addEventListener("abort", () => ctrl.abort(), { signal: ctrl.signal });
    body.innerHTML = "";
    PANELS[cur](body, d, man, ctrl.signal);
  };
  onSeg(root.querySelector(".sd-subs"), signal, (k) => {
    if (k === cur) return;
    cur = k;
    onSub?.(k);
    draw();
  });
  draw();
}

// ------------------------------------------------------------------ performance
function perf(root, d, man, signal) {
  const s = d.series;
  root.innerHTML = `
    ${card("Growth of $1", `${segHtml("sd-range", RANGES, "all", "Range")}<div class="sd-eq"></div>`, { info: `Net of ${d.cost_bps} bps costs per unit of turnover. Dashed: ${esc(d.benchmark)}.` })}
    <div class="sd-pair">
      ${card("Drawdown", `<div class="sd-dd"></div>`)}
      ${card("Rolling Sharpe", `<div class="sd-rs"></div>`, { meta: "6 months" })}
    </div>`;
  const times = (v) => `${v.toFixed(2)}×`;
  const data = (k) => {
    const r = sliceRebase(s.dates, [s.equity, s.benchmark], k);
    return { x: r.dates, series: [{ name: shortName(d.name), values: r.lists[0], color: OWN }, { name: d.benchmark, values: r.lists[1], color: "var(--s8)", dash: "3 4", width: 1.25 }] };
  };
  const eq = lines(root.querySelector(".sd-eq"), { ...data("all"), fmt: times, endLabels: true, label: `Growth of $1: ${shortName(d.name)} against ${d.benchmark}`, signal });
  onSeg(root.querySelector(".sd-range"), signal, (k) => eq.redraw(data(k)));
  lines(root.querySelector(".sd-dd"), { x: s.dates, fmt: (v) => pct(v, 0), series: [{ name: "Drawdown", values: s.drawdown, color: "var(--down)", area: true, width: 1.25 }], label: "Drawdown", signal });
  lines(root.querySelector(".sd-rs"), { x: s.dates, zero: true, fmt: (v) => v.toFixed(1), series: [{ name: "Sharpe", values: s.rolling_sharpe, color: OWN, width: 1.25 }], label: "Rolling Sharpe, 6 months", signal });
}

// ------------------------------------------------------------------ signals, by family
function signals(root, d, man, signal) {
  const panel = FAMILIES[d.extras?.kind];
  if (!panel) { root.innerHTML = none("No signal view for this strategy yet."); return; }
  const nameOf = (t) => man?.names?.[t] || fullName(t) || t;
  panel(root, d, {
    signal, nameOf, legs: (pair) => pair.split("/").map(nameOf).join(" / "),
    legLinks: (pair) => pair.split("/").map((t) => tickerHtml(t, { label: nameOf(t) })).join(" / "),
    tickers: (pair) => pair.split("/").map((t) => tickerHtml(t)).join("/"),
  });
}

const assetName = (name, ticker) => `<span class="sd-nm">${name === ticker ? "" : esc(name)}${tickerHtml(ticker, { cls: "sd-tk" })}</span>`;
const main = (name, sub = "") => `<span class="sd-main">${name}${sub ? `<span class="sd-sub">${sub}</span>` : ""}</span>`;
const rows = (html) => `<div class="sd-rows">${html}</div>`;
const rowsHead = (cls, cells) => `<div class="sd-rhead ${cls}">${cells.map((c, i) => `<span${i ? ` class="sd-r"` : ""}>${c}</span>`).join("")}</div>`;
/** A round trip: what, when, how long, result. */
const tradeRow = (grp, i, n, name, sub, days, result, klass) => `<div class="sd-row sd-trade${capRow(grp, i, n)}">${main(name, sub)}<span class="sd-r sd-days">${days}d</span><span class="sd-r ${klass}">${result}</span></div>`;
const tradeList = (grp, list, row) => `${rows(list.map((t, i) => row(t, i, list.length)).join("") || none("No trades yet."))}${capMore(grp, list.length)}`;
const open = `<span class="up">open</span>`;

function pairsPanel(root, d, { signal, legs, legLinks }) {
  const x = d.extras;
  const pos = (p) => (p === 1 ? '<span class="up">Long</span>' : p === -1 ? '<span class="down">Short</span>' : '<span class="sec">Flat</span>');
  const list = x.pairs.map((p, i) => `<button type="button" class="sd-row sd-c4${capRow("sd-pairs", i, x.pairs.length)}" data-i="${i}" aria-pressed="${i === 0}">
      ${main(`<span class="sd-nm">${esc(legs(p.pair))}</span>`, `<span class="mono">${esc(p.pair)}</span> · ${pos(p.position)} · β ${num(p.beta)} · ${p.trades} trades`)}
      <span class="sd-r ${Math.abs(p.z ?? 0) >= x.bands.entry ? "note" : ""}">${num(p.z, 1)}</span>
      <span class="sd-r ${p.coint_pvalue < d.params.coint_pvalue ? "up" : "sec"}">${num(p.coint_pvalue, 2)}</span>
      <span class="sd-r ${cls(p.pnl)}">${sgnPct(p.pnl, 1)}</span></button>`).join("");
  const spans = [["252", "1Y"], ["756", "3Y"], ["100000", "All"]];
  root.innerHTML = `<div class="sd-pair">
    ${card("Pairs", `${rowsHead("sd-c4", ["Pair", "z", "p-value", "P&amp;L"])}${rows(list)}${capMore("sd-pairs", x.pairs.length)}`, { meta: `coint. p &lt; ${d.params.coint_pvalue}`, info: `z = how stretched the spread is vs its 60-day mean. Trades open beyond ±${x.bands.entry} and close inside ±${x.bands.exit}, only while the Engle-Granger cointegration p-value is below the threshold. Tap a pair for its chart.` })}
    <section class="rs-card sd-zcard"><div class="rs-h"><h3 class="sd-zt"></h3></div>${segHtml("sd-zrange", spans, "252", "Range")}<div class="sd-z"></div></section>
  </div>`;
  if (!x.pairs.length) { root.querySelector(".sd-zcard").remove(); return; }
  let sel = 0, days = 252, chart = null;
  const data = (p) => {
    const n = Math.min(days, p.series.dates.length), st = p.series.dates.length - n;
    return { x: p.series.dates.slice(st), series: [{ name: "z", values: p.series.z.slice(st), color: OWN }] };
  };
  const draw = () => {
    const p = x.pairs[sel];
    $$("button[data-i]", root).forEach((r) => r.setAttribute("aria-pressed", String(+r.dataset.i === sel)));
    root.querySelector(".sd-zt").innerHTML = `Spread z · ${legLinks(p.pair)}`;
    if (chart) { chart.redraw(data(p)); return; }
    const b = x.bands;
    chart = lines(root.querySelector(".sd-z"), { ...data(p), fmt: (v) => v.toFixed(1), label: "Spread z", signal,
      bands: [{ y: b.entry, label: `+${b.entry}` }, { y: -b.entry, label: `−${b.entry}` }, { y: b.exit }, { y: -b.exit }] });
  };
  root.addEventListener("click", (e) => {
    const r = e.target.closest("button[data-i]");
    if (r) { sel = +r.dataset.i; draw(); }
  }, { signal });
  onSeg(root.querySelector(".sd-zrange"), signal, (k) => { days = +k; draw(); });
  draw();
}

// pairs with discovery: current portfolios' pairs, formation counts, latest round trips
const EXIT = { mean_cross: "mean", time_stop: "time", window_end: "window", stop_z: "z stop", no_price: "no price", open: "open" };
function pairsAutoPanel(root, d, { legLinks, tickers }) {
  const x = d.extras, st = x.stats, f = x.formations.at(-1) || {};
  const pos = (p) => (p === 1 ? '<span class="up">Long A</span>' : p === -1 ? '<span class="down">Short A</span>' : '<span class="sec">Flat</span>');
  const ex = st.exit_share || {};
  root.innerHTML = `
    ${stats(
      stat("Round trips", `${st.trades}`, `${st.open} open now`),
      stat("Win rate", pct(st.win_rate, 0), `avg ${sgnPct(st.avg_ret, 1)} per slot, before costs`),
      stat("Held", `${num(st.avg_days, 0)} d`, `exits: mean ${pct(ex.mean_cross, 0)} · time ${pct(ex.time_stop, 0)} · window ${pct(ex.window_end, 0)}`),
      stat("Last formation", `${f.n_selected ?? 0} pairs`, `${f.n_tests ?? 0} tested · ${f.n_survivors ?? 0} passed`),
    )}
    <div class="sd-pair">
    ${card("Pairs in the live portfolios", `${rowsHead("sd-c3", ["Pair", "z", "Position"])}${rows(x.active.map((p, i) => `<div class="sd-row sd-c3${capRow("sd-pa-act", i, x.active.length)}">
        ${main(`<span class="sd-nm">${legLinks(p.pair)}</span>`, `<span class="mono">${tickers(p.pair)}</span> · β ${num(p.beta)} · half-life ${num(p.half_life, 0)} d · formed ${fmtDate(p.formation)}`)}
        <span class="sd-r ${Math.abs(p.z ?? 0) >= x.bands.entry ? "note" : ""}">${num(p.z, 1)}</span>
        <span class="sd-r">${pos(p.position)}</span></div>`).join("") || none("No pair passed the selection in the live portfolios."))}${capMore("sd-pa-act", x.active.length)}`, { meta: x.method === "coint" ? "cointegration" : "distance", info: `A new portfolio is formed every month from the past 12 months and traded for 6. Hedge ratio (β), half-life and the spread's mean and sigma are fixed at formation. z = distance of today's spread from its formation mean in formation sigmas; entry beyond ±${x.bands.entry}.` })}
    ${card("Round trips", tradeList("sd-pa-trd", x.trades, (t, i, n) => tradeRow("sd-pa-trd", i, n, `<span class="sd-nm">${legLinks(t.pair)}</span>`, `${fmtDate(t.entry)} → ${t.exit ? fmtDate(t.exit) : open} · ${EXIT[t.reason] || esc(t.reason)}`, t.days, sgnPct(t.ret, 1), cls(t.ret))), { meta: "latest 20" })}
    </div>`;
}

// pullback: watchlist of the leaders (or the whole list when small) with their stage in the setup
const PB_STATUS = {
  in: ["Holding", "in"], triggered: ["Signal", "go"], armed: ["Pulling back", "armed"],
  extended: ["Near high", "idle"], broken: ["Too deep / news", "idle"], no_trend: ["Not a leader", "idle"],
};
const PB_EXIT = { stop: "stop", failed: "not working", trail: "trailing exit", time: "time backstop", regime: "regime off", "no data": "no data", open: "open" };
function pullbackPanel(root, d, { signal, nameOf }) {
  const x = d.extras, st = x.stats, p = d.params;
  const z = x.zone || { unit: "atr", min: 0, max: 1 };
  const atr = z.unit === "atr";
  const fmtDepth = (v) => (v == null ? "–" : atr ? `${num(v, 1)} ATR` : pct(v, 0));
  const active = x.assets.filter((a) => ["in", "triggered", "armed"].includes(a.status));
  const count = (k) => x.assets.filter((a) => a.status === k).length;
  const zone = (r) => {
    const top = z.max * 1.5, lo = (z.min / top) * 100, hi = (z.max / top) * 100;
    const v = Math.max(0, Math.min(1, (r ?? 0) / top)) * 100;
    return tip(`Pullback ${fmtDepth(r)} · buy zone ${fmtDepth(z.min)}–${fmtDepth(z.max)}`, `<span class="sd-zone"><b style="left:${lo}%;width:${hi - lo}%"></b><i style="left:${v}%"></i></span>`, { title: "Pullback", cls: "sd-rz" });
  };
  const rowsFor = (list) => list.length ? list.map((a, i) => {
    const [lbl, k] = PB_STATUS[a.status] || [a.status, "idle"];
    const stopGap = a.last && a.stop ? a.last / a.stop - 1 : null;
    return `<div class="sd-row sd-pbrow${capRow("sd-pb-w", i, list.length)}">
      ${main(assetName(nameOf(a.ticker), a.ticker), `rank ${a.rank == null ? "–" : pct(a.rank, 0)} · ${a.status === "in" ? `since ${a.entry_date ? fmtDate(a.entry_date).replace(/^\d+ /, "") : "–"} · stop ${sgnPct(stopGap == null ? null : -stopGap, 0)} away${a.working ? " · working" : ""}` : `vs 10-day EMA ${sgnPct(a.ema_gap, 1)}`}`)}
      <span class="sd-r">${zone(a.depth)}<span class="sd-sub mono">${fmtDepth(a.depth)}</span></span>
      <span class="sd-r"><span class="sd-pb ${k}">${esc(lbl)}</span></span></div>`;
  }).join("") : none("Nothing in a setup right now.");
  const watch = (k) => {
    const list = k === "all" ? x.assets : active;
    return `${rows(rowsFor(list))}${capMore("sd-pb-w", list.length)}`;
  };
  root.innerHTML = `
    ${stats(
      stat("Holding", `${count("in")}`, `of ${p.slots} slots${p.idle_asset ? ` · rest in ${esc(p.idle_asset)}` : ""}`, { meter: count("in") / p.slots, meterColor: OWN }),
      stat("Setups", `${count("triggered") + count("armed")}`, `${count("armed")} pulling back · ${count("triggered")} signals${x.regime_on === false ? " · regime off" : ""}`),
      stat("Win rate", pct(st.win_rate, 0), `${st.trades} trades · ${st.open ?? 0} open`),
      stat("Avg win / loss", `${sgnPct(st.avg_win, 1)}`, `loss ${sgnPct(st.avg_loss, 1)} · held ${num(st.avg_days_win, 0)} / ${num(st.avg_days_loss, 0)} days`),
    )}
    <div class="sd-pair">
    ${card("Watchlist", `${segHtml("sd-pbf", [["active", "Active"], ["all", `All ${x.assets.length}`]], "active", "Watchlist")}${rowsHead("sd-pbrow", ["Asset", "Pullback", "Stage"])}<div class="sd-watch">${watch("active")}</div>`, { info: `Leaders are the top ${pct(p.top_pct, 0)} of the universe by momentum, ranked against each other every day. <b>Not a leader</b>: outside that slice (or below its 200-day average). <b>Near high</b>: a leader without a pullback yet. <b>Pulling back</b>: fell ${fmtDepth(z.min)}–${fmtDepth(z.max)} from a recent high, waiting for the entry trigger. <b>Too deep / news</b>: deeper than the zone, or a data or news-like crash day. <b>Signal</b>: the trigger fired; it is bought at the next close if a slot is free. The bar shows the pullback with the buy zone shaded. Trades that are not working after ${p.fail_days} days are cut; working trades run until the trailing exit.` })}
    ${card("Trades", tradeList("sd-pb-trd", x.trades, (t, i, n) => tradeRow("sd-pb-trd", i, n, assetName(nameOf(t.ticker), t.ticker), `${fmtDate(t.entry)} → ${t.exit ? `${fmtDate(t.exit)} · ${PB_EXIT[t.reason] || esc(t.reason)}` : open}`, t.days, sgnPct(t.ret, 1), cls(t.ret))), { meta: "latest 15" })}
    </div>`;
  onSeg(root.querySelector(".sd-pbf"), signal, (k) => { root.querySelector(".sd-watch").innerHTML = watch(k); });
}

// qullamaggie: trade profile in R, holdings and setups, and the local-store research result
const QM_EXIT = { stop: "stop", trail: "trailing exit", breakeven: "break-even", target: "target", partial: "partial", "no data": "no data", open: "open" };
/** Say so when the research record was recomputed after the run the live build still quotes. */
function markOldRun(root, id, lr, signal) {
  if (!lr) return;
  loadLab().then((lab) => {
    const rec = (lab?.strategies || []).find((s) => s.id === id), el = root.querySelector(".sd-old");
    if (!signal?.aborted && el && rec?.correction && rec.run_date > lr.run_date) el.innerHTML = oldRunHtml(id, rec);
  }).catch(() => {});
}
export const oldRunHtml = (id, rec) => `<span class="sd-tag">superseded</span> The research record was recomputed on ${fmtDate(rec.run_date.slice(0, 10))}. These figures are the old run's: <a class="sd-link" href="#/research/s/${esc(id)}">current record</a>.`;
function qmPanel(root, d, { signal, nameOf }) {
  const x = d.extras, st = x.stats || {}, lr = x.local_result;
  const r = (v, k = 2) => (v == null ? "–" : `${v > 0 ? "+" : ""}${num(v, k)}R`);
  const ci = (a) => (a && a[0] != null ? `[${num(a[0])}, ${num(a[1])}]` : "");
  const local = lr ? card("Local-store research", `<p class="sd-old"></p><dl class="sd-facts">${[["Walk-forward Sharpe", `${num(lr.wf_oos_sharpe)} ${ci(lr.wf_oos_sharpe_ci)}`], ["Information ratio vs SPY", `${num(lr.wf_oos_ir)} ${ci(lr.wf_oos_ir_ci)}`], ["Deflated Sharpe", `${num(lr.deflated_sharpe)} · ${lr.n_trials ?? "–"} trials`], ["CAGR dev / holdout", `${pct(lr.dev_cagr, 1)} / ${pct(lr.holdout_cagr, 1)}`], ["Win rate · expectancy", `${pct(lr.win_rate, 0)} · ${r(lr.expectancy_r)}`]].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl>`, { meta: `${esc(lr.source)} · ${fmtDate(lr.run_date)}`, info: "Walk-forward result of this run on the US stock store (development years), the deflated Sharpe over every variant tried, and the later years kept aside (holdout), which have been read more than once since. Sharpe figures here are total return, not above the T-bill. The run's data had no delisted stocks, so a positive long result is not trustworthy evidence." }) : "";
  if (x.local_only) {
    root.innerHTML = `<div class="sd-banner">${clamp(esc(x.note || "Local data only."), { lines: 2 })}</div>${local}`;
    markOldRun(root, d.id, lr, signal);
    return;
  }
  const assets = x.assets || [];
  const held = assets.map((a, i) => `<div class="sd-row sd-c2${capRow("sd-qm-h", i, assets.length)}">
      ${main(assetName(nameOf(a.ticker), a.ticker), `${esc(a.setup)} · ADR ${pct(a.adr, 1)}${a.status === "in" ? ` · since ${a.entry_date ? fmtDate(a.entry_date) : "–"} · stop ${sgnPct(a.stop == null || !a.last ? null : a.stop / a.last - 1, 1)}` : ` · trigger ${sgnPct(a.trigger == null || !a.last ? null : a.trigger / a.last - 1, 1)} away`}`)}
      <span class="sd-r"><span class="sd-pb ${a.status === "in" ? "in" : "armed"}">${a.status === "in" ? "Holding" : "Setup"}</span></span></div>`).join("") || none("No holdings or setups at the last close.");
  const trades = x.trades || [];
  root.innerHTML = `
    ${stats(
      stat("Win rate", pct(st.win_rate, 0), `${st.trades ?? 0} trades · ${st.open ?? 0} open`),
      stat("Expectancy", r(st.expectancy_r), `win ${r(st.avg_win_r, 1)} · loss ${r(st.avg_loss_r, 1)}`, { klass: cls(st.expectancy_r) }),
      stat("Holding", `${num(st.days_win, 0)} / ${num(st.days_loss, 0)} d`, "winners / losers"),
      stat("Top 5% of trades", pct(st.share_pnl_top5pct, 0), "share of total profit"),
    )}
    <div class="sd-pair">
    ${card("Holdings and setups", `${rows(held)}${capMore("sd-qm-h", assets.length)}`, { info: "Setups are buy-stops for the next session above the consolidation high; the stop is the low of the entry day, never wider than one ADR." })}
    ${card("Trades", tradeList("sd-qm-trd", trades, (t, i, n) => tradeRow("sd-qm-trd", i, n, assetName(nameOf(t.ticker), t.ticker), `${esc(t.setup)} · ${fmtDate(t.entry)} → ${t.exit ? `${fmtDate(t.exit)} · ${QM_EXIT[t.reason] || esc(t.reason)}` : open}`, t.days, r(t.r_mult, 1), cls(t.r_mult))), { meta: "latest 15" })}
    </div>${local}`;
  markOldRun(root, d.id, lr, signal);
}

// opening: session log and the stats that matter for a small intraday sample
function openingPanel(root, d) {
  const x = d.extras, st = x.stats;
  const arrow = (v) => (v > 0 ? '<span class="up">▲</span>' : v < 0 ? '<span class="down">▼</span>' : '<span class="sec">·</span>');
  const sig = st.t_stat == null ? "" : Math.abs(st.t_stat) >= 2 ? "significant" : "not significant yet";
  const list = x.sessions.map((r, i) => `<div class="sd-row sd-ses${capRow("sd-op", i, x.sessions.length)}">
    <span class="sd-date">${fmtDate(r.date).replace(/ \d{4}$/, "")}</span>
    <span>${arrow(r.side || r.first)}</span>
    <span class="sd-r"><span class="${cls(r.first)}">${sgnPct(r.first, 2)}</span> <span class="sec">·</span> <span class="${cls(r.rest)}">${sgnPct(r.rest, 2)}</span></span>
    <span class="sd-r ${cls(r.ret)}">${r.side ? sgnPct(r.ret, 2) : '<span class="sec">no trade</span>'}</span></div>`).join("");
  root.innerHTML = `
    ${stats(
      stat("Hit rate", pct(st.hit_rate, 0), `${st.trades} trades in ${st.sessions} sessions`, { meter: st.hit_rate, meterColor: OWN }),
      stat("Profit factor", num(st.profit_factor), `win ${sgnPct(st.avg_win, 2)} · loss ${sgnPct(st.avg_loss, 2)}`, { klass: st.profit_factor > 1 ? "up" : st.profit_factor != null ? "down" : "" }),
      stat("t-stat", num(st.t_stat), sig, { klass: Math.abs(st.t_stat ?? 0) >= 2 ? "note" : "" }),
      stat("Bias holds", pct(st.bias_holds, 0), "first candle → close", { meter: st.bias_holds }),
    )}
    ${card("Sessions", `${st.first_date ? `<p class="sd-foot">Sample ${fmtDate(st.first_date)} – ${fmtDate(st.last_date)}</p>` : ""}${rowsHead("sd-ses", ["Date", "Bias", "First · rest", "Result"])}${rows(list)}${capMore("sd-op", x.sessions.length)}`, { meta: "latest 20", info: "Bias = direction of the opening-range candle. Rest = move from the end of the range to the close. Result = trade P&amp;L after costs; blank when the range was never broken in the bias direction.<p>Free 5-minute data reaches back about 60 days; every close run stores the new day, so the sample grows over time. Treat results under ~250 sessions or with |t| &lt; 2 as unproven.</p>" })}`;
}

// mean reversion (index ETFs, residual reversal): trade stats, a generic signal table, latest trades
function meanrevPanel(root, d, { nameOf }) {
  const x = d.extras, st = x.stats || {}, tb = x.table;
  const side = (v) => (v > 0 ? '<span class="up">Long</span>' : v < 0 ? '<span class="down">Short</span>' : '<span class="sec">Flat</span>');
  const fmt = { num0: (v) => num(v, 0), num1: (v) => num(v, 1), num2: (v) => num(v, 2), pct1: (v) => sgnPct(v, 1), pos: side, text: (v) => esc(v ?? "–") };
  const signalsTable = () => (tb.rows.length ? `${table({
    head: ["Asset", ...tb.columns.map((c) => esc(c.label))], cls: "sd-sig",
    rows: tb.rows.map((r, i) => ({ cls: capCls(i, tb.rows.length, PHONE_ROWS), grp: "sd-mr-sig", cells: [`${assetName(nameOf(r.ticker), r.ticker)}${r.since ? `<span class="sd-sub">since ${fmtDate(r.since)}</span>` : ""}`, ...tb.columns.map((c) => (r[c.key] == null ? "–" : (fmt[c.fmt] || fmt.text)(r[c.key])))] })),
  })}${capMore("sd-mr-sig", tb.rows.length)}` : none("No positions."));
  const trades = x.trades || [];
  root.innerHTML = `
    ${x.note ? `<div class="sd-banner">${clamp(esc(x.note), { lines: 2 })}</div>` : ""}
    ${stats(
      stat("Trades", `${st.trades ?? 0}`, `${st.open ?? 0} open now`),
      stat("Win rate", pct(st.win_rate, 0), `avg ${sgnPct(st.avg_ret, 2)} per position, before costs`),
      stat("Held", `${num(st.avg_days, 1)} d`, `median ${num(st.median_days, 0)} d`),
      stat("Rule", esc((x.variant || "").toUpperCase()), "pre-registered, research only"),
    )}
    <div class="sd-pair">
    ${tb ? card(tb.title, signalsTable(), { meta: `${tb.rows.length}` }) : ""}
    ${card("Trades", tradeList("sd-mr-trd", trades, (t, i, n) => tradeRow("sd-mr-trd", i, n, assetName(nameOf(t.ticker), t.ticker), `${side(t.side)} · ${fmtDate(t.entry)} → ${t.exit ? fmtDate(t.exit) : open}`, t.days, sgnPct(t.ret, 2), cls(t.ret))), { meta: "latest 15", cls: tb ? "" : "sd-wide" })}
    </div>`;
}

const FAMILIES = { pairs: pairsPanel, pairs_auto: pairsAutoPanel, pullback: pullbackPanel, opening: openingPanel, qullamaggie: qmPanel, meanrev: meanrevPanel };

// ------------------------------------------------------------------ setup
function setup(root, d, man, signal) {
  const fact = (k, v) => `<div><dt>${k}</dt><dd>${v}</dd></div>`;
  const ext = (href, label, cls = "sd-ext") => `<a class="${cls}" href="${href}" target="_blank" rel="noopener">${label}${icon("external", 14)}</a>`;
  root.innerHTML = `
    <div class="sd-pair">
    ${card("Rules", `<ol class="sd-steps">${(d.rules || []).map((r, i) => `<li>
        <span class="sd-sn">${String(i + 1).padStart(2, "0")}</span>
        <div><div class="sd-sk">${esc(r.step)}</div><div>${esc(r.label)}</div>
          <div class="sd-sv">${String(r.value).split(" · ").map((v) => `<span>${esc(v)}</span>`).join("")}</div></div>
      </li>`).join("")}</ol>`, { meta: "what triggers a trade", info: "The full rule set, step by step, with the parameters that drive it. Parameters live in config/strategies.yaml; the Research tab shows how alternatives would have done.", cls: d.references?.length ? "" : "sd-wide" })}
    ${d.references?.length ? card("Research basis", `<div class="sd-refs">${d.references.map((r) => `<a class="sd-ref" href="${esc(r.url || "#")}" target="_blank" rel="noopener">
        <span class="sd-ref-top"><span>${r.year ?? "–"}</span><span class="sd-ref-v">${esc(r.venue || "")}</span><span class="sd-ref-go">${icon("external", 14)}</span></span>
        <span class="sd-ref-t">${esc(r.title)}</span><span class="sd-ref-a">${esc(r.authors)}</span>
        ${r.takeaway ? `<span class="sd-ref-k">${esc(r.takeaway)}</span>` : ""}</a>`).join("")}</div>`, { meta: `${d.references.length} papers` }) : ""}
    </div>
    <div class="sd-pair">
    ${card("Evolution", `<div class="sd-evo"></div>`, { meta: `config ${esc(d.config_hash)}`, info: "Headline metrics recorded after each daily close run. A new config version marks a refinement of the strategy's parameters or logic." })}
    <div class="sd-stack">
    <section class="rs-card"><dl class="sd-facts">
      ${d.intraday ? "" : fact("Turnover / year", `${num(d.metrics.annual_turnover, 1)}×`)}
      ${fact("Hit rate (days)", pct(d.metrics.hit_rate, 0))}
      ${fact("Costs", `${d.cost_bps} bps`)}
      ${fact("Backtest", `${fmtDate(d.metrics.start)} – ${fmtDate(d.metrics.end)}`)}
      ${fact("Method", ext(`${REPO}/blob/main/docs/STRATEGIES.md`, "docs"))}
    </dl></section>
    <details class="sd-sec sd-raw"><summary><h3>Raw parameters</h3>${icon("chev-down", 16)}</summary><div class="sd-b"><pre class="sd-code">${esc(JSON.stringify(d.params, null, 2))}</pre>
      ${ext(`${REPO}/blob/main/config/strategies.yaml`, "edit in config")}</div></details>
    </div>
    </div>`;
  evolution(root.querySelector(".sd-evo"), d, signal);
}

/** The list of config versions and, from the second record on, the Sharpe of every run. */
export function evoModel(hist, d) {
  const own = hist.filter((h) => h.strategy_id === d.id), versions = [];
  for (const h of own) if (!versions.length || versions.at(-1).config_hash !== h.config_hash) versions.push(h);
  const list = versions.length ? `<div class="sd-rows">${versions.slice().reverse().map((v, i) => `<div class="sd-row sd-ver${capRow("sd-evo", i, versions.length)}"><span class="mono">${esc(v.config_hash)}${v.config_hash === d.config_hash ? ' <span class="sec">current</span>' : ""}</span><span class="sd-r sec">${fmtDate(v.date)}</span><span class="sd-r">${num(v.sharpe)}</span></div>`).join("")}</div>${capMore("sd-evo", versions.length)}` : "";
  return { own, list };
}

async function evolution(box, d, signal) {
  const { own, list } = evoModel((await loadRuns().catch(() => [])) || [], d);
  if (signal.aborted) return;
  if (own.length < 2) { box.innerHTML = `${none("Builds up with each daily close run.")}${list}`; return; }
  box.innerHTML = `<div class="sd-evoc"></div>${list}`;
  lines(box.firstElementChild, { x: own.map((h) => h.date), fmt: (v) => v.toFixed(2), series: [{ name: "Sharpe", values: own.map((h) => h.sharpe), color: OWN }], label: "Sharpe after each daily close run", signal });
}

// ------------------------------------------------------------------ research: grid, in-sample vs out-of-sample
function research(root, d, man, signal) {
  const rs = d.research;
  if (!rs || !rs.trials?.length) { root.innerHTML = `<section class="rs-card">${none("No parameter research yet. It runs after each daily close and is saved to history/research.")}</section>`; return; }
  const same = (a, b) => Object.keys(a).every((k) => JSON.stringify(a[k]) === JSON.stringify(b?.[k]));
  const cur = rs.trials.find((t) => same(t.params, rs.current));
  const best = rs.best;
  const keys = Object.keys(best.params);
  const fmtP = (k, v) => (v == null ? "none" : typeof v === "boolean" ? (v ? "MA cross" : "low") : Array.isArray(v) ? v.join("/") : typeof v === "number" && v > 0 && v < 1 && !/_z$|stop_atr/.test(k) ? pct(v, 0) : String(v));
  const LBL = { fail_days: "cut after", depth_min: "min pullback", top_pct: "leaders", entry_z: "entry z", z_lookback: "window", max_half_life: "max HL", or_minutes: "range", stop_atr: "stop ATR" };
  const label = (k) => LBL[k] || k.replace(/_/g, " ");
  const dsr = rs.deflated_sharpe;
  const split = typeof rs.split === "string" && /^\d{4}-/.test(rs.split) ? fmtDate(rs.split.slice(0, 10)) : rs.split;
  const sets = rs.trials.map((t, i) => `<div class="sd-row sd-set${t === cur ? " sel" : capRow("sd-rs", i, rs.trials.length)}">
      <span class="sd-chips">${i === 0 ? '<span class="sd-pc best">best</span>' : ""}${t === cur ? '<span class="sd-pc live">live</span>' : ""}${keys.map((k) => tip(`${k.replace(/_/g, " ")}: ${fmtP(k, t.params[k])}`, `<em>${esc(label(k))}</em>${esc(fmtP(k, t.params[k]))}`, { title: "Parameter", cls: "sd-pc" })).join("")}</span>
      <span class="sd-r">${num(t.is_sharpe)}</span><span class="sd-r ${cls(t.oos_sharpe)}">${num(t.oos_sharpe)}</span><span class="sd-r sec">${t.trades ?? "–"}</span></div>`).join("");
  root.innerHTML = `
    ${stats(
      stat("Best in-sample", num(best.is_sharpe), "Sharpe, training period"),
      stat("Same, out-of-sample", num(best.oos_sharpe), "Sharpe, data after the split", { klass: cls(best.oos_sharpe) }),
      stat("Deflated Sharpe", dsr == null ? "–" : pct(dsr, 0), dsr == null ? "" : dsr >= 0.95 ? "above zero, not above the market" : "could be luck", { meter: dsr }),
      stat("Trials", `${rs.n_trials}`, `split ${esc(split ?? "–")}`),
    )}
    <div class="sd-pair">
    ${card("In-sample vs out-of-sample", `<div class="sd-sq"></div><div class="readout sd-read sd-col" aria-live="polite"></div>
      <div class="sd-legend"><span><i style="background:var(--text)"></i>Best</span><span><i style="background:${OWN}"></i>Live config</span><span><i style="background:var(--faint)"></i>Other</span></div>`, { meta: "Sharpe", info: `Each dot is one parameter set from the grid. Parameters are scored on data before the split (x) and then checked on data after it (y). Dots near the diagonal hold up; dots far right but low are overfit. The deflated Sharpe (Bailey &amp; López de Prado 2014) asks how likely the best in-sample Sharpe is above zero after accounting for ${rs.n_trials} trials. It tests against zero, not against the market, so a high value alone is not evidence of skill. Live parameters are never switched automatically.` })}
    ${card("Parameter sets", `${rowsHead("sd-set", ["Parameters", "IS", "OOS", "Trades"])}${rows(sets)}${capMore("sd-rs", rs.trials.length)}`, { meta: `ranked by in-sample · run ${fmtDate(String(rs.run_at).slice(0, 10))}` })}
    </div>`;
  const out = root.querySelector(".sd-read");
  const axis = (v) => String(+v.toFixed(2));
  const read = (t) => `<b class="sd-rt">${t === best ? "Best" : t === cur ? "Live config" : "Parameter set"}</b>${readoutHtml([...Object.entries(t.params).map(([k, v]) => [k, v == null ? "none" : String(v)]), ["IS", num(t.is_sharpe)], ["OOS", num(t.oos_sharpe)]])}`;
  const points = rs.trials.map((t, i) => ({
    id: i, x: t.is_sharpe, y: t.oos_sharpe, label: "", accent: t === best || t === cur, r: t === best || t === cur ? 5.5 : 4,
    color: t === best ? "var(--text)" : t === cur ? OWN : "var(--faint)",
  }));
  const start = rs.trials.indexOf(best);
  if (start >= 0) out.innerHTML = read(rs.trials[start]);
  pointsChart(root.querySelector(".sd-sq"), { points, diag: true, diagLabel: "OOS = IS", xFmt: axis, yFmt: axis, xLabel: "in-sample Sharpe →", yLabel: "out-of-sample Sharpe ↑", selected: start >= 0 ? start : null, onSelect: (p) => { if (p) { out.innerHTML = read(rs.trials[p.id]); reveal(out, { from: root.querySelector(".sd-sq"), signal }); } }, label: "In-sample against out-of-sample Sharpe", signal });
}

// ------------------------------------------------------------------ returns and positions
export function monthlyTable(monthly) {
  const years = [...new Set(monthly.map((r) => r.y))].sort((a, b) => b - a);
  const by = Object.fromEntries(monthly.map((r) => [`${r.y}-${r.m}`, r.r]));
  const headRow = `<tr><th class="stick1"></th>${"JFMAMJJASOND".split("").map((c) => `<th>${c}</th>`).join("")}<th>Y</th></tr>`;
  return `<table class="sd-heat"><thead>${headRow}</thead><tbody>${years.map((y) => {
    let tot = 1;
    const cells = Array.from({ length: 12 }, (_, i) => {
      const v = by[`${y}-${i + 1}`];
      if (v == null) return "<td></td>";
      tot *= 1 + v;
      return `<td style="${heatStyle(v, 0.06)}">${fix1(v * 100)}</td>`;
    }).join("");
    return `<tr><th class="stick1">${y}</th>${cells}<td class="sd-year" style="${heatStyle(tot - 1, 0.25)}">${fix1((tot - 1) * 100)}</td></tr>`;
  }).join("")}</tbody></table>`;
}

/** Weights as bars from zero (from the middle when there are shorts). */
function barList(items, col, fmt) {
  const max = Math.max(...items.map((i) => Math.abs(i.value)), 1e-9);
  const hasNeg = items.some((i) => i.value < 0);
  return rows(items.map((i, k) => {
    const w = (Math.abs(i.value) / max) * (hasNeg ? 50 : 100);
    const left = hasNeg ? (i.value >= 0 ? 50 : 50 - w) : 0;
    return `<div class="sd-row sd-bar${capRow("sd-pos", k, items.length)}">${main(`<span class="sd-nm">${i.html ?? esc(i.label)}</span>`)}<span class="sd-track"><i style="left:${left}%;width:${w}%;background:${hasNeg && i.value < 0 ? "var(--down)" : col}"></i></span><span class="sd-r">${fmt(i.value)}</span></div>`;
  }).join("")) + capMore("sd-pos", items.length);
}

function returns(root, d) {
  root.innerHTML = `
    ${card("Monthly returns", `<div class="scroll-x">${monthlyTable(d.monthly)}</div>`, { meta: "%" })}
    ${card("Positions now", d.intraday ? none("Intraday only: no position is held overnight.") : d.positions.length ? barList(d.positions.map((p) => ({ label: p.ticker, html: namedHtml(p.ticker), value: p.weight })), OWN, (v) => pct(v, 1)) : none("Flat"), { meta: "% of capital" })}`;
}

// ------------------------------------------------------------------ the whole history (private build)
function full(root, d, man, signal) {
  const f = d.full, names = Object.keys(f.prices || {}), min = pct(f.min_change, 1);
  const part = (title, index, cls, empty, info) => card(title, index ? `<div class="${cls}"></div>` : none(empty), { meta: index ? `${index.rows.toLocaleString("en-US")} rows, newest first` : "", info });
  const flat = d.intraday ? "Intraday only: no position is held overnight." : "This strategy held nothing in this build.";
  root.innerHTML = `
    ${part("All trades", f.trades, "sd-ft", d.extras?.local_only ? "This build has only closing prices for the strategy, so it made no trades here." : "The strategy made no round trips in this build.", `Every round trip of the backtest in this build. ${esc(f.trade_basis)} Prices: ${esc(f.price_note)}.`)}
    ${part("Holdings over time", f.holdings, "sd-fh", flat, `What the book was set to hold after the close of each day on which it changed: a name came in, went out or turned round, or a weight moved by ${min} of the capital or more. Smaller drifts are not listed.`)}
    ${part("Orders", f.orders, "sd-fo", d.intraday ? "The trades above are the orders." : f.holdings ? "This strategy fills its own orders during the day: see the trades." : flat, `Every change of a weight by ${min} of the capital or more, at the close, with the cost charged for it as a share of the capital. Prices: ${esc(f.price_note)}.`)}
    ${names.length ? card("Prices of what it held", `<select class="ft-pick" aria-label="Instrument">${names.map((t) => `<option value="${esc(t)}">${esc(man?.names?.[t] || fullName(t) ? `${t} · ${man?.names?.[t] || fullName(t)}` : t)}</option>`).join("")}</select><div class="sd-fp"></div>`, { meta: `${names.length} instruments`, info: `${esc(f.price_note[0].toUpperCase() + f.price_note.slice(1))}.` }) : ""}`;
  for (const [sel, index, label] of [[".sd-ft", f.trades, "trades"], [".sd-fh", f.holdings, "holdings"], [".sd-fo", f.orders, "orders"]]) {
    if (index) fullTable(root.querySelector(sel), index, { signal, label });
  }
  const pick = root.querySelector(".ft-pick");
  if (!pick) return;
  let chart = null;
  const draw = async () => {
    const t = pick.value, host = root.querySelector(".sd-fp");
    const p = await getJSON(`data/${f.prices[t]}`).catch(() => null);
    if (signal.aborted || t !== pick.value) return;
    if (!p) { host.innerHTML = none("These prices are not in this build."); chart = null; return; }
    const data = { x: p.dates, series: [{ name: t, values: p.close, color: OWN }] };
    if (chart) chart.redraw(data); else chart = lines(host, { ...data, fmt: fPrice, label: "Daily closes", signal });
  };
  pick.addEventListener("change", draw, { signal });
  draw();
}

const PANELS = { perf, signals, setup, research, returns, full };
