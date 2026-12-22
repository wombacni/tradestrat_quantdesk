// The drawings on the Research board's tiles: each returns an svg string for a box of w x h pixels (viz.js).
import { svg, line, text, circle, rect } from "./viz.js";
import { isNum, esc, VCOLOR, VORDER } from "./lab-kit.js";

const extent = (values, pad = 0.08) => {
  const lo = Math.min(...values), hi = Math.max(...values), p = (hi - lo) * pad || 0.01;
  return [lo - p, hi + p];
};
const lin = ([a, b], p, q) => (v) => p + ((v - a) / (b - a)) * (q - p);

/** Return against volatility: references hollow, the closest record bright. `points` from mapPoints(). */
export function mapTile(w, h, points, hiId, label) {
  const pts = points.filter((p) => isNum(p.x) && isNum(p.y));
  if (!pts.length) return "";
  const x = lin(extent(pts.map((p) => p.x)), 6, w - 20), y = lin(extent(pts.map((p) => p.y)), h - 18, 14);
  const dots = [...pts].sort((a, b) => (a.id === hiId) - (b.id === hiId)).map((p) => {
    if (p.hollow) return circle(x(p.x), y(p.y), 4.5, "none", 'stroke="var(--text)" stroke-width="1.5"') + text(Math.min(x(p.x) + 7, w), y(p.y) + 4, esc(p.id), x(p.x) + 30 > w ? "end" : "start", "s");
    return p.id === hiId ? circle(x(p.x), y(p.y), 6, "var(--text)", 'stroke="var(--deep)" stroke-width="2"') : circle(x(p.x), y(p.y), 3, "var(--sec)", 'fill-opacity=".65"');
  }).join("");
  const zero = y(0) > 14 && y(0) < h - 18 ? line(0, y(0), w, y(0)) : "";
  return svg(w, h, zero + dots + text(w, h - 2, "volatility →", "end", "s") + text(0, 9, "CAGR ↑", "start", "s"), label);
}

/** The correlation matrix as small squares, no numbers: brighter is more alike, red is opposite. */
export function corTile(w, h, vals, label) {
  const n = vals.length;
  const step = Math.min(w, h) / n, gap = step > 5 ? 1 : 0;
  const left = (w - step * n) / 2, top = (h - step * n) / 2;
  let out = "";
  vals.forEach((row, i) => row.forEach((v, j) => {
    if (!isNum(v)) return;
    const mix = `color-mix(in srgb, var(${v >= 0 ? "--text" : "--down"}) ${Math.round(Math.min(1, Math.abs(v)) * 82) + 6}%, var(--raised))`;
    out += rect(left + j * step, top + i * step, step - gap, step - gap, Math.min(2, step / 4), "none", `style="fill:${mix}"`);
  }));
  return svg(w, h, out, label);
}

/** Sharpe before (ring) and later (dot) of every idea, one line each on one axis with its zero. */
export function ideasTile(w, h, list, label) {
  const values = list.flatMap((r) => [r.dev, r.later]).filter(isNum);
  if (!values.length) return "";
  const names = Math.min(Math.round(w * 0.56), 220);
  const x = lin(extent([0, ...values], 0.03), names + 8, w - 6);
  const step = h / list.length;
  const fit = Math.floor(names / 6); // characters of the sans at 11px
  const rows = list.map((r, i) => {
    const y = step * (i + 0.5), name = r.name.length > fit ? `${r.name.slice(0, fit - 1).trimEnd()}…` : r.name;
    return text(0, y + 4, esc(name), "start", "s t") +
      (isNum(r.dev) && isNum(r.later) ? line(x(r.dev), y, x(r.later), y, "var(--faint)", 'stroke-width="2"') : "") +
      (isNum(r.dev) ? circle(x(r.dev), y, 3, "var(--surface)", 'stroke="var(--sec)" stroke-width="1.4"') : "") +
      (isNum(r.later) ? circle(x(r.later), y, 3.4, "var(--text)") : "");
  }).join("");
  return svg(w, h, line(x(0), 0, x(0), h, "var(--faint)", 'stroke-dasharray="2 3"') + rows, label);
}

/** One bar per day of the research log, stacked by test result; superseded entries are dimmed. */
export function logDays(rows) {
  const days = new Map();
  for (const l of rows) {
    if (!days.has(l.date)) days.set(l.date, []);
    days.get(l.date).push(l);
  }
  return [...days].sort(([a], [b]) => (a < b ? -1 : 1)).map(([date, list]) => ({ date, list }));
}
export function logTile(w, h, days, dayName, label) {
  if (!days.length) return "";
  const most = Math.max(...days.map((d) => d.list.length));
  const base = h - 16, slot = w / days.length, bar = Math.min(28, Math.max(2, slot - 3));
  const unit = (base - 14) / most;
  const rank = (l) => VORDER.indexOf(l.verdict) + (l.superseded ? 0.5 : 0);
  const bars = days.map((d, i) => {
    let y = base;
    const left = i * slot + (slot - bar) / 2;
    const parts = [...d.list].sort((a, b) => rank(a) - rank(b)).map((l) => {
      y -= unit;
      return rect(left, y, bar, Math.max(1, unit - (unit > 4 ? 1 : 0)), Math.min(2, unit / 2), VCOLOR[l.verdict] || "var(--sec)", l.superseded ? 'fill-opacity=".35"' : "");
    }).join("");
    return parts + (d.list.length === most ? text(left + bar / 2, y - 4, String(most), "middle") : "");
  }).join("");
  const ends = days.length > 1
    ? text(0, h - 2, dayName(days[0].date), "start", "s") + text(w, h - 2, dayName(days.at(-1).date), "end", "s")
    : text(w / 2, h - 2, dayName(days[0].date), "middle", "s");
  return svg(w, h, line(0, base, w, base) + bars + ends, label);
}
