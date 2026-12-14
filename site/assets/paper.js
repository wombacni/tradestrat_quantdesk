// The paper book: a compact card per book on the desk (#/strategies) and a detail page (#/paper/<book>).
// Fed by data/paper.json (schema in docs/DASHBOARD.md, "Paper book"). Paper trading only: no real money.
import { getJSON, esc, bindInfo } from "./util.js";
import { lineChart, cssVar } from "./charts.js";
import { isNum, fNum, fPct, fSgnPct, dir, dLong, dShort, thousands, figStrip, bindFigs, table, bindTable, more, bindMore } from "./lab-kit.js";

const NOTE = "Paper trading: simulated and paper-account results only, no real money.";
const short = (n) => String(n || "").replace(/^Index-ETF reversal.*/, "Index-ETF reversal");
const hasRows = (b) => (b.model?.nav?.length || 0) > 0;
const load = () => getJSON("data/paper.json").catch(() => null);

function holdChips(list, basis) {
  if (!list?.length) return `<span class="mu">${basis === "none" ? "" : "No positions."}</span>`;
  return list.slice().sort((a, b) => b.weight - a.weight).map((h) => `<span class="pc"><em>${esc(h.symbol)}</em>${fPct(h.weight, 0)}</span>`).join("");
}

function signalLine(b) {
  const s = b.signals || {};
  if (s.target) {
    const t = s.target.map((x) => x.symbol).join(", ");
    return s.rebalance_today ? `Rebalance today. Target: ${esc(t)}.` : `No trade today. Next rebalance about ${s.next_rebalance ? dLong(s.next_rebalance) : "at month end"}.`;
  }
  if (s.signals) {
    const ent = s.signals.filter((x) => x.entry).map((x) => x.symbol), held = s.signals.filter((x) => x.weight > 0).map((x) => x.symbol);
    return `${held.length ? `Long ${esc(held.join(", "))}.` : "Flat."}${ent.length ? ` New entry signal: ${esc(ent.join(", "))}.` : " No new entry signal."}`;
  }
  return "No signal information yet.";
}

function shortfallLine(b) {
  const sf = b.implementation_shortfall;
  if (!sf || !isNum(sf.cumulative)) return b.alpaca ? "Shortfall: not measurable yet." : "Alpaca paper account: no fills yet, so no shortfall to measure.";
  return `Alpaca minus model: <b class="n ${dir(sf.cumulative)}">${fSgnPct(sf.cumulative, 2)}</b> since ${dLong(sf.since)}`;
}

function card(b, start) {
  const r = b.return_since_start || {};
  const fig = (k, v) => `<div class="pf"><div class="pk">${k}</div><div class="pv n ${isNum(v) ? dir(v) : ""}">${isNum(v) ? fSgnPct(v, 2) : "–"}</div></div>`;
  if (!hasRows(b)) {
    return `<a class="pcard" href="#/paper/${esc(b.id)}"><div class="pt"><b>${esc(short(b.name))}</b><span class="mu">vs ${esc(b.benchmark)}</span></div>
      <p class="mu pwait">Started ${dLong(b.start || start)}, first close pending.</p></a>`;
  }
  return `<a class="pcard" href="#/paper/${esc(b.id)}"><div class="pt"><b>${esc(short(b.name))}</b><span class="mu">vs ${esc(b.benchmark)}</span></div>
    <div class="pfs">${fig("Model", r.model)}${fig("Alpaca paper", r.alpaca)}${fig(esc(b.benchmark), r.benchmark)}</div>
    <div class="ph2">Holding <span class="mu">(share of this book)</span></div><div class="pchips">${holdChips(b.model.holdings)}</div>
    <p class="pl">${signalLine(b)}</p>
    <p class="pl mu">${shortfallLine(b)}</p></a>`;
}

/** The compact section under the desk headline; nothing at all when the build has no paper.json. */
export async function paperSection(slot) {
  const d = await load();
  if (!d?.books?.length) { slot.innerHTML = ""; return; }
  const waiting = d.books.every((b) => !hasRows(b));
  slot.innerHTML = `<section class="pane paper" aria-label="Paper book">
    <div class="ph"><h2>Paper book</h2><span class="r">${waiting ? `Started ${dLong(d.start)}, first close pending` : `since ${dLong(d.start)} · as of ${dLong(d.asof)}`}</span><button class="info-btn" data-info="info-paper" aria-label="Explain">i</button></div>
    <div class="info" id="info-paper">${NOTE} Two frozen research results are run forward from ${dLong(d.start)}, with nothing tuned afterwards. The <b>model</b> applies the rules exactly at each close from free data. The <b>Alpaca paper</b> account sends the same signals as real market-on-close orders to a paper account. Their gap is the <b>implementation shortfall</b>: what fills, slippage and timing cost compared with the rules on paper.</div>
    <div class="pad"><div class="pgrid">${d.books.map((b) => card(b, d.start)).join("")}</div>
    <p class="foot-note">${NOTE}</p></div></section>`;
  bindInfo(slot);
}

// ------------------------------------------------------------------ detail
export async function paperDetail(view, id) {
  const d = await load();
  const b = d?.books?.find((x) => x.id === id);
  if (!b) {
    view.innerHTML = `<div class="say"><div class="crumb"><a href="#/strategies">Strategies</a> / Paper book</div><h1 class="wide">Paper book</h1></div><div class="note">${d ? "No book called this in the paper book." : "The paper book is not in this build."} It is written by <code>python -m quantdesk.paper build</code>.</div>`;
    return;
  }
  const r = b.return_since_start || {}, sf = b.implementation_shortfall, al = b.alpaca;
  const items = [
    { k: "Model", v: isNum(r.model) ? fSgnPct(r.model, 2) : "–", klass: dir(r.model), s: "rules applied at each close", info: "The strategy's rules applied exactly at each daily close from free data, with research-assumed costs and no execution risk." },
    { k: "Alpaca paper", v: isNum(r.alpaca) ? fSgnPct(r.alpaca, 2) : "–", klass: dir(r.alpaca), s: al ? "market-on-close orders" : "no fills yet", info: "The same signals sent as market-on-close orders to an Alpaca paper account, valued from the actual fills. Paper money only." },
    { k: esc(b.benchmark), v: isNum(r.benchmark) ? fSgnPct(r.benchmark, 2) : "–", klass: dir(r.benchmark), s: "the yardstick", info: `Simply holding ${esc(b.benchmark)} over the same days.` },
    { k: "Shortfall", v: sf && isNum(sf.cumulative) ? fSgnPct(sf.cumulative, 2) : "–", klass: sf ? dir(sf.cumulative) : "", s: sf && isNum(sf.avg_slippage_bp) ? `avg fill ${fNum(sf.avg_slippage_bp, 1)} bp` : "Alpaca minus model", info: "Implementation shortfall: the Alpaca book minus the model book over the same days. Negative means the paper account trailed the rules on paper, because of fills, slippage and timing." },
  ];
  const n = b.model?.nav?.length || 0;
  view.innerHTML = `
    <div class="say"><div class="crumb"><a href="#/strategies">Strategies</a> / Paper book</div>
      <h1 class="wide">${esc(b.name)}</h1>
      <div class="ts-pills"><span class="pill stage">Paper trading</span><span class="pill stage">vs ${esc(b.benchmark)}</span><span class="pill stage">${b.status === "running" ? "running" : "first close pending"}</span></div>
      <p class="lede">${NOTE} Started ${dLong(b.start || d.start)}${hasRows(b) ? `, ${n} ${n === 1 ? "close" : "closes"} recorded, as of ${dLong(d.asof)}` : ", first close pending"}. <a class="linkb" href="#/s/${esc(b.record)}">Research record</a></p></div>
    <section class="pane ts-strip"><div class="ph"><h2>Return since start</h2></div><div id="pp-figs"></div></section>
    <div class="ts-body" style="margin-top:16px">
      <section class="card"><div class="card-head"><div class="title-row"><h2>NAV since start</h2></div><span class="meta">model, Alpaca paper, ${esc(b.benchmark)}</span></div><div id="pp-nav"></div><p class="foot-note" id="pp-nnote"></p></section>
      <div class="split mt">
        <section class="card"><div class="card-head"><div class="title-row"><h2>Holdings</h2></div><span class="meta">share of this book</span></div><div id="pp-hold"></div></section>
        <section class="card"><div class="card-head"><div class="title-row"><h2>Today's signals</h2></div><span class="meta">after the last close</span></div><div id="pp-sig"></div></section>
      </div>
      <section class="card mt"><div class="card-head"><div class="title-row"><h2>Fills</h2></div><span class="meta">Alpaca paper account</span></div><div id="pp-fills"></div></section>
      ${b.leaders?.length ? `<section class="card mt"><div class="card-head"><div class="title-row"><h2>Momentum leaders</h2></div><span class="meta">top ${b.leaders.length} by 6-1 return</span></div><div id="pp-lead"></div></section>` : ""}
      ${(d.notes || []).length ? `<section class="card mt"><div class="card-head"><div class="title-row"><h2>Notes</h2></div></div><ul class="caveats">${d.notes.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></section>` : ""}
    </div>`;
  const root = view.querySelector("#pp-figs");
  root.innerHTML = figStrip("kf-paper", items, "k4");
  bindFigs(view, "kf-paper", items);

  // NAV chart: percent since start, three lines on the union of dates
  const nav = (a) => Object.fromEntries((a || []).map((x) => [x.date, x.nav / 100 - 1]));
  const m = nav(b.model?.nav), a = nav(al?.nav), bm = nav(b.benchmark_nav);
  const dates = [...new Set([...Object.keys(m), ...Object.keys(a), ...Object.keys(bm)])].sort();
  const col = (k) => cssVar(`--s${k}`);
  if (dates.length < 2) $nav(view, `<div class="empty">${hasRows(b) ? "The chart appears after the second close." : `Started ${dLong(b.start || d.start)}, first close pending.`}</div>`);
  else {
    lineChart(view.querySelector("#pp-nav"), { dates, height: 280, zeroLine: true, yFormat: (v) => fSgnPct(v, 1), series: [
      { name: "Model", values: dates.map((x) => m[x] ?? null), color: col(1), width: 2 },
      ...(al ? [{ name: "Alpaca paper", values: dates.map((x) => a[x] ?? null), color: col(2), width: 1.75 }] : []),
      ...(b.benchmark_nav?.length ? [{ name: b.benchmark, values: dates.map((x) => bm[x] ?? null), color: col(8), width: 1.5 }] : []),
    ] });
    view.querySelector("#pp-nnote").textContent = al ? "" : "The Alpaca line starts with its first fill.";
  }
  // holdings
  const hold = new Map();
  (b.model?.holdings || []).forEach((h) => hold.set(h.symbol, { m: h.weight }));
  (al?.holdings || []).forEach((h) => hold.set(h.symbol, { ...(hold.get(h.symbol) || {}), a: h.weight, q: h.qty }));
  view.querySelector("#pp-hold").innerHTML = hold.size
    ? table({ head: ["Symbol", "Model", "Alpaca", "Shares"], rows: [...hold].sort((x, y) => (y[1].m ?? 0) - (x[1].m ?? 0)).map(([s, h]) => ({ cells: [`<b>${esc(s)}</b>`, fPct(h.m, 1), fPct(h.a, 1), isNum(h.q) ? thousands(h.q) : "–"] })) })
    : `<div class="empty">${hasRows(b) ? "No positions: the book is in cash." : "Nothing held yet."}</div>`;
  // signals
  const sg = b.signals || {};
  view.querySelector("#pp-sig").innerHTML = `<p class="lede-s" style="color:var(--ink)">${signalLine(b)}</p>` + (sg.signals
    ? table({ head: ["ETF", "IBS", "Rule says"], rows: sg.signals.map((x) => ({ cells: [`<b>${esc(x.symbol)}</b>`, fNum(x.ibs, 2), x.entry ? `<span class="hot">buy (IBS below the entry level)</span>` : x.hold ? "hold" : "flat"] })) }) + `<p class="foot-note">IBS = where the close sits in the day's range (0 = at the low). The rule buys when it is below 0.15 and sells above 0.5.</p>`
    : sg.target ? table({ head: ["Target symbol", "Weight"], rows: sg.target.map((x) => ({ cells: [`<b>${esc(x.symbol)}</b>`, fPct(x.weight, 0)] })) }) : "");
  // fills
  const fills = (al?.fills || []).slice().reverse();
  view.querySelector("#pp-fills").innerHTML = fills.length
    ? table({ head: ["Date", "Symbol", "Side", "Qty", "Fill time", "Slippage"], align: ["l", "l", "l", "r", "r", "r"], rows: fills.map((f, i) => ({ cls: i >= 10 ? "hid" : "", cells: [dShort(f.date), `<b>${esc(f.symbol)}</b>`, esc(f.side), thousands(f.qty), esc(String(f.fill_time || "–").slice(-8, -3) || "–"), isNum(f.slippage_bp) ? `${fNum(f.slippage_bp, 1)} bp` : "–"] })) }) + `<div class="more-wrap">${more("fills", fills.length, 10)}</div><p class="foot-note">Slippage is positive when the fill was worse than the official close (a buy above it, a sell below). Times are New York time.</p>`
    : `<div class="empty">No fills yet. Orders go in as market-on-close orders in the last minutes of each session.</div>`;
  view.querySelectorAll("#pp-fills tr.hid").forEach((tr) => { tr.dataset.grp = "fills"; });
  const mb = view.querySelector("#pp-fills [data-more]"); if (mb) mb.dataset.total = `${fills.length}`;
  // leaders
  if (b.leaders?.length) {
    view.querySelector("#pp-lead").innerHTML = table({ head: ["#", "Symbol", "6-1 month return", "Near 52-week high", "In the book"], align: ["l", "l", "r", "r", "r"], rows: b.leaders.map((l) => ({ cls: l.in_book ? "heldrow" : "", cells: [String(l.rank), `<b>${esc(l.symbol)}</b>`, `<span class="${dir(l.score_6_1)}">${fSgnPct(l.score_6_1, 0)}</span>`, `<span class="hibar"><i style="width:${Math.max(2, Math.min(100, (l.high_52w ?? 0) * 100))}%"></i></span> <span class="n">${isNum(l.high_52w) ? fPct(l.high_52w, 0) : "–"}</span>`, l.in_book ? `<span class="pill stage held">held</span>` : ""] })) })
      + `<p class="foot-note">The strategy buys the five names with the highest 6-1 month return (the past six months, skipping the latest one) at each month-end rebalance. 52-week-high proximity (100% = at the high) is shown for context and is not part of the score.</p>`;
  }
  bindInfo(view); bindTable(view); bindMore(view);
}
function $nav(view, html) { view.querySelector("#pp-nav").innerHTML = html; }
