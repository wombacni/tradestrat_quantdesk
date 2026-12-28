// The paper account during the day (data/paper_live.json, quantdesk/paper_live.py): value, today's course and
// every position, read from Alpaca with each build, about every 30 minutes. Paper trading only: no real money.
import { $, esc, isNum, fPct, fSgnPct, dLong, dShort, figStrip, card } from "./lab-kit.js";
import { linesChart } from "./charts.js";
import { isoHome, homeZone } from "./util.js";
import { tone, usd } from "./paper-data.js";
import { nameOf } from "./tickers.js";
import { positionHead, positionRow } from "./desk-account-kit.js";

const sign = (v) => (v > 0 ? "+" : v < 0 ? "−" : "");
const usdSigned = (v) => (isNum(v) ? `${sign(v)}$${Math.abs(Math.round(v)).toLocaleString("en-US")}` : "–");

/** The live part of a loaded paper book, or null when this build has none. */
export const liveOf = (d) => (d?.live?.schema === 1 && isNum(d.live.equity) ? d.live : null);

/** "16:07 CET", with the day when it was not read today. */
export function liveTime(l) {
  const ms = Date.parse(l.generated);
  const today = new Date(ms).toDateString() === new Date().toDateString();
  return `${today ? "" : `${dShort(l.generated.slice(0, 10))}, `}${isoHome(l.generated)} ${homeZone(ms)}`;
}

/** The cards at the top of the positions tab; empty without live data. */
export function liveHtml(d) {
  const l = liveOf(d);
  if (!l) return "";
  const invested = l.positions.reduce((s, p) => s + (p.value || 0), 0);
  const figs = figStrip("pl-now", [
    { k: "Account now", v: usd(l.equity), s: `${l.open ? "market open" : "market closed"} · read ${liveTime(l)}` },
    { k: l.open ? "Today" : "Last session", v: fSgnPct(l.today, 2), klass: tone(l.today), s: `${usdSigned(l.today_usd)} against the close before` },
    { k: "Stocks", v: usd(invested), s: `${fPct(l.equity ? invested / l.equity : null, 1)} of the account` },
    { k: "Cash", v: usd(l.cash), s: "not invested" },
  ], "k4");
  const course = l.course.length < 2 ? "" : card("Account during the day", '<div class="readout pl-read" aria-live="off"></div><div class="plot pl-plot"></div>', { meta: l.session ? dLong(l.session) : "" });
  const rows = l.positions.map((p) => positionRow({ ...p, name: nameOf(p.symbol), side: p.qty < 0 ? "short" : "long", pnl: p.since_entry, pnl_usd: p.since_entry_usd, weight: null }, {
    extra: [["Share of the account", l.equity && isNum(p.value) ? fPct(p.value / l.equity, 1) : ""]],
  }));
  const info = `<p>Prices are the last trades Alpaca knows on the free plan (${esc(String(l.feed).toUpperCase())}, one exchange), so they can differ a little from other sites; new ones come about every ${l.every_minutes} minutes. The small line runs from the close before to now.</p><p>The books decide by the official record of the last close below, not by these figures.</p>`;
  const list = !rows.length ? "" : card("Positions now", `${positionHead()}<ul class="dk-list">${rows.join("")}</ul>`, { meta: `read ${liveTime(l)}`, info });
  return `${figs}${course}${list}`;
}

/** Draws the account's course once the html is in the page. */
export function mountLive(box, d, signal) {
  const l = liveOf(d), el = $(".pl-plot", box);
  if (!l || !el) return;
  const x = l.course.map((c) => isoHome(c[0])), v = l.course.map((c) => c[1]);
  const base = isNum(l.before) ? l.before : v[0], read = $(".pl-read", box);
  const show = (i) => {
    const k = i ?? v.length - 1, r = v[k] / base - 1;
    read.innerHTML = `<span>${esc(x[k])}</span> <b class="mono">${usd(v[k])}</b> <b class="mono ${tone(r)}">${fSgnPct(r, 2)}</b>`;
  };
  show(null);
  linesChart(el, {
    x, xKind: "time", base: 0, signal, onRead: show, fmt: (q) => fSgnPct(q, 2),
    series: [{ name: "Account", values: v.map((q) => q / base - 1), color: v.at(-1) >= base ? "var(--up)" : "var(--down)", width: 2 }],
    label: `Value of the paper account during the session of ${l.session}, against the close before`,
  });
}
