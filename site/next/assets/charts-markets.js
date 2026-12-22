// The drawings of the Markets board and its readings: SVG strings for the tiles, two small html pieces.
// Nothing is computed here but positions. Colours are var(--…).
import { svg, line, text, circle, rect } from "./viz.js";
import { esc, price, sgnPct } from "./util.js";
import { fmtLevel } from "./market-data.js";

const SANS = 6; // about the width of one sans character at 11 px
const MONO = 6.7;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const fit = (s, width) => {
  const n = Math.max(3, Math.floor(width / SANS));
  return esc(s.length > n ? `${s.slice(0, n - 1).trimEnd()}…` : s);
};

/** A price as the market view writes it: thousands separator from 10, three decimals below. */
export const px = (v) => (v == null ? "–" : Math.abs(v) >= 10 ? fmtLevel(v) : price(v));

/** Moves against a normal day, largest first: [{ name, x, move }]. Middle = no change. The scale is the largest move, 2.6x to 4x. */
export function movesTile(w, h, rows) {
  const n = Math.max(1, Math.min(rows.length, Math.floor(h / 19)));
  const shown = rows.slice(0, n), g = Math.min(30, h / n), b = 34;
  // the names take what the longest needs, the plot has all the rest
  const a = Math.round(Math.min(w * 0.45, Math.max(...shown.map((r) => r.name.length)) * SANS + 4));
  const scale = clamp(Math.max(...shown.map((r) => r.x)) * 1.08, 2.6, 4);
  const q = Math.max(8, (w - a - b) / 2), c = a + q, band = q / scale;
  let out = rect(c - band, 0, band * 2, g * n, 6, "var(--text)", 'style="fill-opacity:.07"') + line(c, 0, c, g * n, "var(--faint)");
  shown.forEach((r, i) => {
    const y = g * i + g / 2, far = r.x >= 2, d = (r.move < 0 ? -1 : r.move > 0 ? 1 : 0) * (Math.min(r.x, scale) / scale) * q;
    out += text(0, y + 4, fit(r.name, a), "start", far ? "s t" : "s") +
      rect(Math.min(c, c + d), y - 4.5, Math.max(1.5, Math.abs(d)), 9, 3, far ? "var(--note)" : "var(--sec)") +
      text(w, y + 4, `${r.x.toFixed(1)}×`, "end", far ? "" : "t", far ? 'style="fill:var(--note)"' : "");
  });
  const said = shown.map((r) => `${r.name} ${r.move < 0 ? "down" : "up"} ${r.x.toFixed(1)}`).join(", ");
  return svg(w, h, out, `Moves against a normal day: ${said}`);
}

/** Sectors sorted by the 1-day return: [{ ticker, name, v }], the S&P 500 as a dashed line. */
export function sectorsTile(w, h, list, index) {
  const all = [0, ...list.map((s) => s.v), index ?? 0];
  const lo = Math.min(...all), hi = Math.max(...all);
  const cw = w / list.length, tickers = cw >= 29;
  const top = 14, bottom = 18 + (tickers ? 13 : 0), H = Math.max(10, h - top - bottom);
  const y = (v) => top + ((hi - v) / (hi - lo || 1)) * H;
  const bw = Math.max(4, Math.min(34, cw - 5));
  let out = line(0, y(0), w, y(0));
  list.forEach((s, i) => {
    const x = cw * i + (cw - bw) / 2;
    out += rect(x, Math.min(y(0), y(s.v)), bw, Math.max(2, Math.abs(y(s.v) - y(0))), 3, s.v < 0 ? "var(--down)" : "var(--up)");
    if (tickers) out += text(cw * i + cw / 2, h - 2, esc(s.ticker), "middle");
  });
  const first = list[0], last = list[list.length - 1];
  const best = `${first.name} ${sgnPct(first.v, 1)}`, worst = `${last.name} ${sgnPct(last.v, 1)}`;
  out += text(0, y(Math.max(0, first.v)) - 4, esc(best), "start", "s t") +
    text(w, y(Math.min(0, last.v)) + 14, esc(worst), "end", "s t");
  if (index != null) {
    out += line(0, y(index), w, y(index), "var(--sec)", 'stroke-dasharray="3 3"');
    const label = `S&amp;P 500 ${sgnPct(index, 1)}`;
    if (w - best.length * SANS > 100) out += text(w, 10, label, "end", "s");
  }
  return svg(w, h, out, `Sectors, one day. Strongest ${best}, weakest ${worst}${index == null ? "" : `, S&P 500 ${sgnPct(index, 1)}`}`);
}

/** Unusual stocks: [{ ticker, name, fig, kind, x, hot }]. A bar only where the data states a multiple. */
export function stocksTile(w, h, rows) {
  const n = Math.max(1, Math.min(rows.length, Math.floor(h / 24)));
  const g = Math.min(52, h / n), wide = w >= 220, two = g >= 29;
  const a = wide ? 118 : 48, b = 8 + Math.max(...rows.slice(0, n).map((r) => r.fig.length)) * MONO;
  const room = Math.max(10, w - a - b), max = Math.max(4, ...rows.map((r) => r.x || 0));
  const shown = rows.slice(0, n);
  let out = "";
  shown.forEach((r, i) => {
    const y = g * i + g / 2, up = two ? y - 3 : y + 4, low = y + (wide ? 11 : 13);
    out += text(0, up, esc(r.ticker), "start", "t");
    // the second line runs below the bar, so it may be wider than the ticker's column
    if (two) out += text(0, low, fit(wide ? r.name : r.kind, wide ? w - r.kind.length * SANS - 10 : w), "start", "s");
    if (r.x != null) out += rect(a, up - 7.5, (Math.min(r.x, max) / max) * room, 7, 2.5, r.hot ? "var(--note)" : "var(--sec)");
    out += text(w, up, esc(r.fig), "end", "t", r.hot ? 'style="fill:var(--note)"' : "");
    if (two && wide) out += text(w, low, esc(r.kind), "end", "s");
  });
  return svg(w, h, out, `Unusual stocks: ${shown.map((r) => `${r.ticker} ${r.kind} ${r.fig}`).join(", ")}`);
}

/** Where today's volatility sits in its normal range: positions 0 to 1 on a scale from zero. */
export function rangeParts(a) {
  if (a.rv == null || a.rv_mean == null) return null;
  const max = Math.max(a.rv_high, a.rv) * 1.1, pos = (v) => clamp(v / max, 0, 1);
  return { lo: pos(Math.max(a.rv_low, 0)), hi: pos(a.rv_high), mean: pos(a.rv_mean), now: pos(a.rv), state: a.rv > a.rv_high ? "above" : a.rv < a.rv_low ? "below" : "inside" };
}
const DOT = { above: "var(--note)", below: "var(--sec)", inside: "var(--text)" };

/** The same bar as html, for the rows of the full view. */
export function rangeBar(a) {
  const r = rangeParts(a);
  if (!r) return '<span class="mk-bar"></span>';
  const at = (v) => `${(v * 100).toFixed(1)}%`;
  return `<span class="mk-bar" role="img" aria-label="Volatility now ${r.state} its normal range of the past year">` +
    `<u style="left:${at(r.lo)};width:${at(Math.max(0, r.hi - r.lo))}"></u><s style="left:${at(r.mean)}"></s><i class="${r.state}" style="left:${at(r.now)}"></i></span>`;
}

/** Assets on their 1-year range: [{ name, a, day }]; `day` is the normal daily move as written. */
export function volTile(w, h, rows) {
  const g = Math.min(34, h / rows.length), a = Math.round(clamp(w * 0.34, 72, 104)), b = 48;
  const x0 = a + 4, W = Math.max(10, w - a - b - 10);
  let out = "";
  rows.forEach((r, i) => {
    const y = g * i + g / 2, p = rangeParts(r.a);
    out += text(0, y + 4, fit(r.name, a), "start", "s") + rect(x0, y - 1, W, 2, 1, "var(--text)", 'style="fill-opacity:.12"') +
      rect(x0 + W * p.lo, y - 3.5, W * (p.hi - p.lo), 7, 3.5, "var(--text)", 'style="fill-opacity:.2"') +
      rect(x0 + W * p.mean - 1, y - 6, 2, 12, 1, "var(--sec)") + circle(x0 + W * p.now, y, 4.5, DOT[p.state]) +
      text(w, y + 4, esc(r.day), "end", "t");
  });
  return svg(w, h, out, `Volatility in its 1-year range: ${rows.map((r) => `${r.name} ${r.day} a day, ${rangeParts(r.a).state}`).join("; ")}`);
}

/** One lane per exchange over the Berlin day: [{ id, open, spans: [[from, to, current]] }], `now` 0 to 1. */
export function hoursTile(w, h, lanes, now) {
  const cols = w > 520 ? 2 : 1, per = Math.ceil(lanes.length / cols), gap = 24;
  const cw = (w - gap * (cols - 1)) / cols, g = h / per, a = 62, t = Math.min(7, g - 4);
  let out = "";
  for (let c = 0; c < cols; c++) {
    const x = c * (cw + gap), from = x + a, W = cw - a;
    lanes.slice(c * per, (c + 1) * per).forEach((e, i) => {
      const y = g * i + g / 2;
      out += text(x, y + 4, esc(e.id), "start", e.open ? "s t" : "s") + rect(from, y - t / 2, W, t, t / 2, "var(--text)", 'style="fill-opacity:.07"');
      for (const [o, z, current] of e.spans) out += rect(from + W * o, y - t / 2, Math.max(1.5, W * (z - o)), t, Math.min(t / 2, 3), current ? "var(--up)" : "var(--faint)");
    });
    out += line(from + W * now, 0, from + W * now, g * Math.min(per, lanes.length - c * per), "var(--text)", 'stroke-width="1.5"');
  }
  const open = lanes.filter((e) => e.open).map((e) => e.id);
  return svg(w, h, out, `Trading hours today in Berlin time. ${open.length ? `Open now: ${open.join(", ")}` : "All closed"}`);
}

/** A dot on the past year: grey middle half, blue in the top or bottom 5%. */
export function gauge(p) {
  const far = p <= 0.05 || p >= 0.95;
  return `<span class="mk-gauge" role="img" aria-label="${Math.round(p * 100)}th percentile of the past year"><u></u><i class="${far ? "far" : ""}" style="left:${(clamp(p, 0, 1) * 100).toFixed(1)}%"></i></span>`;
}
