// The drawings of the site: pure SVG strings for the tiles, and the linked charts of the full view.
// Nothing is recomputed here (bands, cone and volatility come from the data). Colours are var(--…).

import { svg, line, text, circle, rect, path, area, ticks, dateTicks } from "./viz.js";
import { esc } from "./util.js";

const CH = 6.7; // width of one mono character at 11 px, for gutters and collisions
const SQ252 = Math.sqrt(252);
const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DOT = 'stroke="var(--surface)" stroke-width="2"';
const TODAY = 'stroke-dasharray="2 4"';

const fin = (v) => typeof v === "number" && Number.isFinite(v);
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const signed = (v) => `${v >= 0.0005 ? "+" : v <= -0.0005 ? "−" : ""}${Math.abs(v * 100).toFixed(1)}%`;
/** Prices: whole with a thousands separator from 1000, two decimals from 10, three below. */
const fmtPx = (v) => (!fin(v) ? "–" : v >= 1000 ? Math.round(v).toLocaleString("en-US") : v >= 10 ? v.toFixed(2) : v.toFixed(3));
const fmtDay = (iso) => `${+iso.slice(8, 10)} ${MONTH[+iso.slice(5, 7) - 1] || ""} ${iso.slice(0, 4)}`;

/** Lowest and highest of all finite values, never a flat range. */
function domain(values, pad = 0.03) {
  let lo = Infinity, hi = -Infinity;
  for (const v of values) if (fin(v)) { if (v < lo) lo = v; if (v > hi) hi = v; }
  if (lo === Infinity) return [0, 1];
  const m = (hi - lo) * pad || Math.abs(hi) * 0.01 || 1;
  return hi === lo ? [lo - m, hi + m] : [lo - (hi - lo) * pad, hi + (hi - lo) * pad];
}

/** Runs of points without a gap. */
function runs(values, x, y) {
  const out = [];
  let cur = null;
  for (let i = 0; i < values.length; i++) {
    if (!fin(values[i])) { cur = null; continue; }
    if (!cur) out.push((cur = []));
    cur.push([x(i), y(values[i])]);
  }
  return out;
}
/** A line that splits at gaps; a lone value is a dot. */
const lineOf = (values, x, y, color, width, attrs = "") =>
  runs(values, x, y).map((r) => (r.length > 1 ? path(r, color, width, attrs) : circle(r[0][0], r[0][1], Math.max(1, width), color))).join("");

/** A soft band between two series of the same length, split at gaps. */
function bandOf(upper, lower, x, y, opacity) {
  let out = "", top = [], bot = [];
  const flush = () => { if (top.length > 1) out += area(top, bot, "var(--text)", opacity); top = []; bot = []; };
  for (let i = 0; i < upper.length; i++) {
    if (!fin(upper[i]) || !fin(lower[i])) { flush(); continue; }
    top.push([x(i), y(upper[i])]);
    bot.push([x(i), y(lower[i])]);
  }
  flush();
  return out;
}

/** Baselines pushed apart and kept inside [top, bottom]; `items` have a y and are changed in place. */
export function spread(items, gap, top, bottom) {
  items.sort((a, b) => a.y - b.y);
  items.forEach((q, i) => { q.y = Math.max(q.y, i ? items[i - 1].y + gap : top); });
  for (let i = items.length - 1, max = bottom; i >= 0; i--, max -= gap) items[i].y = Math.min(items[i].y, max);
  return items;
}

// ------------------------------------------------------------------ tile drawings

/** 60-day line, dotted line at yesterday's close, end dot by the direction of the day. */
export function sparkTile(w, h, item) {
  const v = item?.spark || [];
  const vals = v.filter(fin);
  if (!vals.length) return svg(w, h, text(w / 2, h / 2 + 4, "–", "middle"));
  const [lo, hi] = domain(vals, 0);
  const n = v.length;
  const x = (i) => (n > 1 ? 1 + (i * (w - 5)) / (n - 1) : w - 4);
  const y = (q) => 4 + ((hi - q) / (hi - lo)) * (h - 8);
  const prev = vals.length > 1 ? vals[vals.length - 2] : null;
  let end = n - 1;
  while (end > 0 && !fin(v[end])) end--;
  const color = item.d1 > 0 ? "var(--up)" : item.d1 < 0 ? "var(--down)" : "var(--sec)";
  return svg(w, h,
    (prev == null ? "" : line(0, y(prev), w, y(prev), "var(--faint)", TODAY)) +
    lineOf(v, x, y, "var(--sec)", 1.5) + circle(x(end), y(v[end]), 3, color), "Price over the last 60 days");
}

/** Today's move against a normal day: brighter up to 1x, a tick at 2x, the dot at x. */
export function normalMeter(w, h, x, { ink } = {}) {
  const px = (m) => (m / 2.6) * w, m = h / 2, has = fin(x);
  const dot = ink || (has && x >= 2 ? "var(--note)" : "var(--text)"), base = ink || "var(--sec)";
  return svg(w, h,
    rect(0, m - 1.5, w, 3, 1.5, base, 'opacity=".22"') + rect(0, m - 1.5, px(1), 3, 1.5, base, 'opacity=".55"') +
    rect(px(2) - 0.5, m - 4, 1, 8, 0, base) + (has ? circle(clamp(px(x), 4, w - 4), m, 4, dot) : ""),
    has ? `${x.toFixed(1)} times a normal day` : "No figure");
}

/** The big figure of an unusual move with a track below. All in the tile's own colour. */
export function bigMove(w, h, x, d1) {
  const has = fin(x), fig = has ? `${x.toFixed(1)}×` : "–";
  const labelled = h >= 66 && w >= 104, tracked = h >= 42;
  const trackY = labelled ? h - 20 : h - 7; // room below for the labels and their descenders
  // figures have no descenders: the baseline sits at least 10 px above the knob of the track (radius 6)
  const room = tracked ? trackY - 16 : h - 2;
  const f = Math.max(10, Math.min(64, tracked ? 50 + ((h - 76) * 14) / 24 : h, room / 0.76, w / 2.5));
  const base = Math.min(room, f * 0.78);
  const px = (m) => (m / 2.6) * w;
  const ink = 'style="fill:currentColor"';
  let out = text(-2, base, fig, "start", "", `style="fill:currentColor;font-size:${f.toFixed(1)}px;font-weight:540;letter-spacing:-.07em"`);
  if (tracked) {
    const b = trackY;
    out += rect(0, b - 2, w, 4, 2, "currentColor", 'opacity=".25"');
    if (has) out += rect(0, b - 2, clamp(px(x), 0, w), 4, 2, "currentColor") + circle(clamp(px(x), 6, w - 6), b, 6, "currentColor");
    out += [1, 2].map((m) => line(px(m), b - 7, px(m), b + 5, "currentColor", 'opacity=".6"')).join("");
    if (labelled) {
      const unusual = Math.min(px(2), w - 24), normal = Math.min(px(1), unusual - 59);
      if (normal >= 34) out += text(normal, h - 4, "normal day", "middle", "s", ink);
      out += text(unusual, h - 4, "unusual", "middle", "s", ink);
    }
  }
  const dir = d1 > 0 ? "up" : d1 < 0 ? "down" : "";
  return svg(w, h, out, has ? `${x.toFixed(1)} times a normal day${dir ? `, ${dir}` : ""}` : "No figure");
}

/** The pieces shared by the small and the large price chart: the last n days and the cone. */
function priceData(hist, days) {
  const s = hist?.series;
  const len = s?.dates?.length || 0;
  const n = Math.min(days || len, len);
  const cut = (k) => Array.from({ length: n }, (_, i) => s[k]?.[len - n + i] ?? null);
  const c = hist?.cone?.dates?.length ? hist.cone : null;
  const F = c ? c.dates.length : 0;
  return { s, n, len, F, c, cut, dates: n ? [...s.dates.slice(len - n), ...(c ? c.dates : [])] : [] };
}

/** Bands, average, close and cone as svg, on the axis x over all n + F days. */
function priceBody(p, x, y, width, midStyle = "") {
  const { n, F, c, cut } = p;
  const close = cut("close"), mid = cut("mid");
  let out = bandOf(cut("up2"), cut("lo2"), x, y, "var(--band2)") + bandOf(cut("up1"), cut("lo1"), x, y, "var(--band1)");
  if (F) {
    // the cone starts at the last close
    const last = close[n - 1];
    const at = (k) => [...Array(n - 1).fill(null), last, ...Array.from({ length: F }, (_, i) => c[k]?.[i] ?? null)];
    out += bandOf(at("up2"), at("lo2"), x, y, "var(--band2)") + bandOf(at("up1"), at("lo1"), x, y, "var(--band1)") +
      lineOf(at("up2"), x, y, "var(--sec)", 1, TODAY) + lineOf(at("lo2"), x, y, "var(--sec)", 1, TODAY);
  }
  return out + lineOf(mid, x, y, "var(--sec)", 1.2, midStyle) + lineOf(close, x, y, "var(--text)", width);
}
const priceValues = (p) => [...["close", "mid", "up2", "lo2"].flatMap((k) => p.cut(k)), ...(p.c ? [...(p.c.up2 || []), ...(p.c.lo2 || [])] : [])];
const lastClose = (a) => { for (let i = a.length - 1; i >= 0; i--) if (fin(a[i])) return i; return -1; };

/** Close, average, bands and the cone of the next month, with end labels at the right. */
export function rangesTile(w, h, hist, last, days) {
  const p = priceData(hist, days);
  const close = p.n ? p.cut("close") : [];
  const li = lastClose(close);
  if (li < 0) return svg(w, h, text(w / 2, h / 2 + 4, "–", "middle"));
  const lastLabel = typeof last === "string" ? esc(last) : fmtPx(fin(last) ? last : close[li]);
  const ends = p.F && h >= 46 ? ["up2", "lo2"].map((k) => p.c[k]?.[p.F - 1]).filter(fin) : [];
  const gutter = Math.ceil(Math.max(lastLabel.length, ...ends.map((v) => fmtPx(v).length)) * CH) + 6;
  const xw = Math.max(10, w - gutter), N = p.n + p.F;
  const [lo, hi] = domain(priceValues(p));
  const pt = Math.min(8, h * 0.1), pb = Math.min(6, h * 0.08);
  const x = (i) => (N > 1 ? 2 + (i * (xw - 2)) / (N - 1) : xw);
  const y = (v) => pt + ((hi - v) / (hi - lo)) * (h - pt - pb);
  let out = priceBody(p, x, y, 1.7) + line(x(p.n - 1), pt, x(p.n - 1), h - pb, "var(--faint)", TODAY) + circle(x(li), y(close[li]), 3.5, "var(--text)", DOT);
  const labels = [{ y: y(close[li]) + 4, t: lastLabel, cls: "t" }, ...ends.map((v) => ({ y: y(v) + 4, t: fmtPx(v), cls: "" }))];
  for (const q of spread(labels, 13, Math.min(10, h / 2 + 4), h - 3)) out += text(w - 1, q.y, q.t, "end", q.cls);
  return svg(w, h, out, "Price with expected ranges and the next month");
}

let clipId = 0;
const hit = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;

/** The weekly positions of a sector, oldest first, ending at where it is now. */
function trailPoints(p) {
  const tail = (p.tail || []).filter((t) => fin(t?.[0]) && fin(t?.[1]));
  const end = tail[tail.length - 1];
  if (!end || Math.abs(end[0] - p.x) > 0.01 || Math.abs(end[1] - p.y) > 0.01) tail.push([p.x, p.y]);
  return tail;
}

/** The end of a path, at most `max` px long. */
function stub(pts, max) {
  const out = pts.slice(-1);
  for (let i = pts.length - 2, left = max; i >= 0 && left > 0; i--) {
    const [ax, ay] = pts[i], [bx, by] = out[0];
    const len = Math.hypot(ax - bx, ay - by), k = len > left ? left / len : 1;
    out.unshift([bx + (ax - bx) * k, by + (ay - by) * k]);
    left -= len;
  }
  return out;
}

/** Sector rotation: four quadrant fields, a dot and a short trail per sector, two names. */
export function rotationTile(w, h, points, shortName) {
  const list = (points || []).filter((p) => fin(p.x) && fin(p.y));
  const nameOf = (p) => String((typeof shortName === "function" ? shortName(p.ticker) : shortName?.[p.ticker]) || p.ticker || "");
  const g = 4, cx = w / 2, cy = h / 2, named = h >= 90 && w >= 130;
  const q = Math.min(named ? 12 : 8, h / 4);
  const boxes = [];
  let out = "";
  for (const [i, j, t, a] of [[0, 0, "Improving", 0.05], [1, 0, "Leading", 0.12], [0, 1, "Lagging", 0.03], [1, 1, "Weakening", 0.07]]) {
    out += rect(i ? cx + g / 2 : 0, j ? cy + g / 2 : 0, cx - g / 2, cy - g / 2, q, "var(--text)", `style="fill-opacity:${a}"`);
    if (!named) continue;
    const tx = i ? w - 8 : 8, ty = j ? h - 8 : 17, tw = t.length * CH;
    out += text(tx, ty, t, i ? "end" : "start", "s");
    boxes.push({ x0: i ? tx - tw : tx, x1: i ? tx : tx + tw, y0: ty - 10, y1: ty + 3 });
  }
  if (!list.length) return svg(w, h, `${out}${text(cx, cy + 4, "–", "middle")}`, "Sector rotation");

  // extent from where the sectors are now (trails may leave the box), symmetric around 100
  const ext = (k) => Math.max(0.6, ...list.map((p) => Math.abs(p[k] - 100))) * 1.05;
  const ex = ext("x"), ey = ext("y");
  const mx = 10, my = named ? 26 : 6; // the names keep their own rows
  const X = (v) => cx + ((v - 100) / ex) * Math.max(4, cx - mx);
  const Y = (v) => cy - ((v - 100) / ey) * Math.max(4, cy - my);
  const id = `rot-clip-${++clipId}-${Math.round(w)}x${Math.round(h)}`;
  const r = w >= 240 && h >= 200 ? 5 : 3.8;
  const narrow = w < 200;
  const byX = [...list].sort((a, b) => b.x - a.x);
  const marked = byX.length > 1 ? [byX[0], byX[byX.length - 1]] : byX;
  let trails = "";
  for (const p of list) {
    // only a stub behind the dot: the last two weekly steps, cut short, reads as a direction and cannot tangle
    const trail = stub(trailPoints(p).slice(-3).map(([a, b]) => [X(a), Y(b)]), narrow ? 12 : 22);
    if (trail.length > 1) trails += path(trail, "var(--sec)", 1.3, `opacity="${marked.includes(p) ? ".75" : ".4"}"`);
  }
  out += `<clipPath id="${id}"><rect x="0" y="0" width="${w}" height="${h}" rx="${q}"/></clipPath><g clip-path="url(#${id})">${trails}</g>`;
  for (const p of list) out += circle(X(p.x), Y(p.y), r, "var(--text)", marked.includes(p) || !named ? "" : 'opacity=".6"');

  if (named) {
    const dots = list.map((p) => ({ x0: X(p.x) - r, x1: X(p.x) + r, y0: Y(p.y) - r, y1: Y(p.y) + r }));
    for (const p of marked) {
      const px = X(p.x), py = Y(p.y);
      const place = (label, strict) => {
        const tw = label.length * CH;
        for (let ring = 0; ring < (narrow ? 10 : 6); ring++) {
          const d = r + 4 + ring * 8;
          const around = [[0, -d, "middle"], [0, d + 8, "middle"], [d, 4, "start"], [-d, 4, "end"]];
          if (narrow) around.push([d * 0.7, -d * 0.7, "start"], [-d * 0.7, -d * 0.7, "end"], [d * 0.7, d * 0.7 + 8, "start"], [-d * 0.7, d * 0.7 + 8, "end"]);
          for (const [dx, dy, anchor] of around) {
            let x0 = px + dx - (anchor === "start" ? 0 : anchor === "end" ? tw : tw / 2);
            x0 = clamp(x0, 3, w - 3 - tw);
            const b = { x0, x1: x0 + tw, y0: py + dy - 10, y1: py + dy + 3 };
            if (b.x0 < 0 || b.y0 < 1 || b.y1 > h - 1 || boxes.some((o) => hit(b, o))) continue;
            if (strict && dots.some((o) => hit(b, o))) continue;
            return { ...b, label, far: ring > 1 };
          }
        }
        return null;
      };
      // a small plot never writes over a dot: the ticker takes less room than the name
      const b = narrow ? place(nameOf(p), true) || place(String(p.ticker || ""), true)
        : place(nameOf(p), true) || place(nameOf(p), false);
      if (!b) continue;
      boxes.push(b);
      if (narrow && b.far) out += line(px, py, clamp(px, b.x0, b.x1), clamp(py, b.y0, b.y1), "var(--faint)");
      out += text((b.x0 + b.x1) / 2, b.y1 - 3, esc(b.label), "middle", "s t");
    }
  }
  return svg(w, h, out, `Sector rotation. Strongest ${nameOf(marked[0])}, weakest ${nameOf(marked[marked.length - 1])}`);
}

/** A ratio with its 95% range on a fixed scale and a zero mark. */
export function sharpeRange(w, h, { point, lo, hi } = {}, [min, max] = [-1.6, 1.8]) {
  const x = (v) => ((clamp(v, min, max) - min) / (max - min || 1)) * w;
  const m = h / 2, t = Math.max(2, Math.min(6, h - 2));
  const color = fin(hi) && hi < 0 ? "var(--down)" : "var(--text)";
  let out = line(0, m, w, m);
  if (min <= 0 && max >= 0) out += line(x(0), Math.max(0, m - 6), x(0), Math.min(h, m + 6), "var(--faint)");
  if (fin(lo) && fin(hi)) out += rect(x(lo), m - t / 2, x(hi) - x(lo), t, t / 2, color, 'opacity=".35"');
  if (fin(point)) out += circle(clamp(x(point), 4, w - 4), m, Math.min(4, h / 2), color);
  return svg(w, h, out, fin(point) && fin(lo) && fin(hi) ? `${point.toFixed(2)}, 95% range ${lo.toFixed(2)} to ${hi.toFixed(2)}` : "No figure");
}

/** The paper books against zero since the start, one line each, names and returns at the right. */
export function bookLines(w, h, books) {
  const list = (books || []).filter(Boolean);
  const days = [...new Set(list.flatMap((b) => b.dates || []))].sort();
  const at = new Map(days.map((d, i) => [d, i]));
  const series = list.map((b) => {
    const values = Array(days.length).fill(null);
    (b.dates || []).forEach((d, i) => { values[at.get(d)] = b.values?.[i] ?? null; });
    return { ...b, v: values, end: lastClose(values) };
  });
  const shown = series.filter((s) => s.end >= 0);
  if (!shown.length) return svg(w, h, text(w / 2, h / 2 + 4, "–", "middle"), "Paper books, nothing recorded yet");

  // names are cut when the column would take more than 60% of the width
  const room = Math.max(6, Math.floor((w * 0.6 - 10) / CH));
  const labels = shown.map((s) => {
    const fig = signed(s.v[s.end]), name = String(s.label ?? "");
    const keep = room - fig.length - 1;
    const short = name.length <= keep ? name : keep >= 3 ? `${name.slice(0, keep - 1)}…` : "";
    return { s, t: short ? `${short} ${fig}` : fig };
  });
  const gutter = Math.ceil(Math.max(...labels.map((l) => l.t.length)) * CH) + 10;
  const xw = Math.max(12, w - gutter);
  const [lo, hi] = domain([0, ...shown.flatMap((s) => s.v)], 0.06);
  const x = (i) => (days.length > 1 ? 1 + (i * (xw - 5)) / (days.length - 1) : xw - 4);
  const y = (v) => 5 + ((hi - v) / (hi - lo)) * (h - 10);
  let out = line(0, y(0), xw, y(0), "var(--faint)", TODAY);
  // the books ahead of their benchmark are drawn last, on top
  for (const s of [...shown].sort((a, b) => !!a.ahead - !!b.ahead)) {
    const color = s.ahead ? "var(--text)" : "var(--faint)";
    // a book with no value on another book's day keeps its line
    const pts = s.v.map((v, i) => (fin(v) ? [x(i), y(v)] : null)).filter(Boolean);
    if (pts.length > 1) out += path(pts, color, s.ahead ? 2 : 1.4);
    out += circle(x(s.end), y(s.v[s.end]), 3, color);
  }
  const items = labels.map((l) => ({ ...l, y: y(l.s.v[l.s.end]) + 4 })).sort((a, b) => a.y - b.y);
  // a low tile cannot name them all: keep the best, the worst and an even choice between
  const fits = Math.max(1, Math.floor((h - 12) / 13) + 1);
  const chosen = items.length <= fits ? items
    : fits === 1 ? [items[0]]
      : Array.from({ length: fits }, (_, i) => items[Math.round((i * (items.length - 1)) / (fits - 1))]);
  for (const q of spread(chosen, 13, Math.min(10, h - 2), h - 2)) out += text(xw + 9, q.y, esc(q.t), "start", q.s.ahead ? "t" : "");
  return svg(w, h, out, `Paper books since the start: ${labels.map((l) => l.t).join(", ")}`);
}

/**
 * Volatility by horizon, one row per entry: min to max, middle half, median and now.
 * All rows share one scale from zero; `max` sets it when rows are drawn one by one.
 */
export function horizonBars(w, h, cone, { max } = {}) {
  if (Array.isArray(h)) { cone = h; h = cone.length * 24; }
  const list = cone || [];
  if (!list.length) return svg(w, h || 0, "");
  const top = max || Math.max(...list.flatMap((c) => [c.max, c.current]).filter(fin), 0) * 1.05 || 1;
  const x = (v) => (v / top) * w, row = h / list.length;
  const out = list.map((c, i) => {
    const m = row * i + row / 2;
    let s = "";
    if (fin(c.min) && fin(c.max)) s += rect(x(c.min), m - 2, x(c.max) - x(c.min), 4, 2, "var(--text)", 'style="fill-opacity:var(--band1)"');
    if (fin(c.p25) && fin(c.p75)) s += rect(x(c.p25), m - 3.5, x(c.p75) - x(c.p25), 7, 3.5, "var(--text)", 'opacity=".28"');
    if (fin(c.median)) s += line(x(c.median), m - 5.5, x(c.median), m + 5.5, "var(--sec)", 'stroke-width="1.5"');
    if (fin(c.current)) s += circle(clamp(x(c.current), 4.5, w - 4.5), m, 4.5, "var(--text)", DOT);
    return s;
  }).join("");
  return svg(w, h, out, "Volatility by horizon: range, middle half, median and now");
}

// ------------------------------------------------------------------ values under the crosshair

/** Everything at index i of the shared axis (the last `days` days, then the cone dates), or null. */
export function readAt(hist, days, i) {
  const p = priceData(hist, days);
  if (i == null || i < 0 || i >= p.n + p.F) return null;
  const future = i >= p.n;
  const k = future ? i - p.n : p.len - p.n + i;
  const src = future ? p.c : p.s;
  const v = (key) => (fin(src[key]?.[k]) ? src[key][k] : null);
  const past = (key) => (future ? null : v(key));
  const day = (key) => { const q = past(key); return q == null ? null : q / SQ252; };
  return {
    date: p.dates[i], future, close: past("close"), mid: past("mid"), up1: v("up1"), lo1: v("lo1"), up2: v("up2"), lo2: v("lo2"),
    move: past("move"), rv: day("rv"), rvMean: day("rv_mean"), rvHigh: day("rv_high"), rvLow: day("rv_low"),
  };
}

// ------------------------------------------------------------------ crosshair, shared by every interactive chart

/** One point in time across several charts. */
export function linkedCharts({ onPoint } = {}) {
  const members = new Set();
  let want = null, shown = null, frame = 0, settling = false;

  const apply = () => {
    frame = 0;
    for (const m of members) m.mark(want);
    if (want === shown) return;
    shown = want;
    const owner = members.values().next().value;
    onPoint?.(want, want == null ? null : owner?.date(want) ?? null);
  };
  const group = {
    members,
    get index() { return want; },
    set(i) {
      want = i;
      frame ||= requestAnimationFrame(apply);
    },
    release() {
      if (want != null) group.set(null);
    },
    /** The widest labels decide the right edge of all. */
    gutter: () => Math.max(0, ...[...members].map((m) => m.need || 0)),
    settle() {
      if (settling) return;
      settling = true;
      const g = group.gutter();
      for (const m of members) if (m.used && m.used !== g) m.draw();
      settling = false;
    },
    drop(m) {
      members.delete(m);
      if (!members.size) { cancelAnimationFrame(frame); frame = 0; want = shown = null; }
    },
  };
  return group;
}

const charts = new WeakMap(); // element -> its chart, so a second call replaces the first

/**
 * The common part of an interactive chart (also used by charts-lab.js). `plan(o, w, h)` returns { need, paint(gutter) }
 * where paint gives { html, n, today, x(i), inv(px), top, bottom, right, dots(i), pill(i), cursor?(i) };
 * `cursor` replaces the crosshair line (bars mark their whole slot). `date(o, i)` the date at an index.
 */
export function interactive(el, opts, plan, date, fallbackHeight) {
  charts.get(el)?.dispose();
  let o = { ...opts };
  const group = o.group || linkedCharts({ onPoint: o.onPoint });
  let geo = null, xh = null, size = "", down = false;
  const member = { el, need: 0, used: 0, draw, mark, date: (i) => date(o, i) };

  el.classList.add("chart");
  el.style.touchAction = "pan-y";
  el.tabIndex = group.members.size ? -1 : 0; // one tab stop for a linked group
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", `${o.label || "Chart"}. Arrow keys move the crosshair.`);
  group.members.add(member);

  function draw() {
    const w = el.clientWidth;
    if (!w) return; // hidden or not laid out yet
    const h = el.clientHeight > 20 ? el.clientHeight : fallbackHeight;
    size = `${w}x${el.clientHeight}`;
    const p = plan(o, w, h);
    member.need = p.need;
    member.used = group.gutter();
    geo = p.paint(member.used);
    el.innerHTML = svg(w, h, geo.html);
    xh = el.querySelector(".xh");
    geo.w = w;
    geo.h = h;
    mark(group.index);
    group.settle();
  }

  function mark(i) {
    if (!xh || !geo) return;
    if (i == null || i >= geo.n) { xh.innerHTML = ""; return; }
    const px = geo.x(i);
    let s = geo.cursor ? geo.cursor(i) : line(px, geo.top, px, geo.bottom, "var(--text)", 'stroke-width="1" opacity=".7"');
    for (const [y, color] of geo.dots(i)) s += circle(px, y, 4.5, color, DOT);
    if (o.dates === true || geo.ownPill) {
      const t = geo.pill(i), bw = t.length * 6.8 + 16, bx = clamp(px - bw / 2, 0, Math.max(0, geo.right - bw));
      s += rect(bx, geo.h - 19, bw, 19, 9.5, "var(--text)") + text(bx + bw / 2, geo.h - 5.5, t, "middle", "", 'style="fill:var(--bg)"');
    }
    xh.innerHTML = s;
  }

  const point = (e) => {
    if (!geo?.n) return;
    const i = clamp(Math.round(geo.inv(e.clientX - el.getBoundingClientRect().left)), 0, geo.n - 1);
    group.set(i);
  };
  // a finger or pen shows the crosshair only while it is on the screen; a mouse while it is over the chart
  const lift = () => { down = false; group.release(); };
  const on = {
    pointerdown: (e) => { down = true; point(e); },
    pointermove: (e) => { if (e.pointerType === "mouse" || down) point(e); },
    pointerup: (e) => { down = false; if (e.pointerType !== "mouse") group.release(); },
    pointercancel: lift, // the page scrolls
    pointerleave: (e) => { if (e.pointerType === "mouse" || down) lift(); },
    touchend: lift, // also where the pointer event does not arrive
    touchcancel: lift,
    blur: (e) => { // not when the focus moves on to another chart of the group
      if (![...group.members].some((m) => m.el === e.relatedTarget || m.el.matches(":hover"))) group.release();
    },
    keydown: (e) => {
      if (!geo?.n) return;
      if (e.key === "Escape") {
        if (group.index == null) return; // the view may close
        e.preventDefault();
        e.stopPropagation();
        group.release();
        return;
      }
      const step = e.shiftKey ? 10 : 1, cur = group.index ?? geo.today;
      const next = e.key === "ArrowLeft" ? cur - step : e.key === "ArrowRight" ? cur + step
        : e.key === "Home" ? 0 : e.key === "End" ? geo.n - 1 : null;
      if (next == null || e.altKey || e.ctrlKey || e.metaKey) return;
      e.preventDefault();
      e.stopPropagation();
      group.set(clamp(next, 0, geo.n - 1));
    },
  };
  for (const [type, fn] of Object.entries(on)) el.addEventListener(type, fn, { passive: type.startsWith("touch") });

  let resizeFrame = 0;
  const ro = new ResizeObserver(() => {
    if (!el.isConnected) { dispose(); return; }
    resizeFrame ||= requestAnimationFrame(() => {
      resizeFrame = 0;
      if (`${el.clientWidth}x${el.clientHeight}` !== size) draw();
    });
  });
  function dispose() {
    ro.disconnect();
    cancelAnimationFrame(resizeFrame);
    for (const [type, fn] of Object.entries(on)) el.removeEventListener(type, fn);
    o.signal?.removeEventListener("abort", dispose);
    group.drop(member);
    geo = xh = null;
    charts.delete(el);
  }
  const api = {
    /** Draw again; `patch` changes options (e.g. { days: 126 }). */
    redraw(patch) {
      if (patch) { group.release(); o = { ...o, ...patch }; }
      draw();
    },
    dispose,
  };
  if (o.signal?.aborted) { group.drop(member); return api; }
  charts.set(el, api);
  o.signal?.addEventListener("abort", dispose);
  draw();
  ro.observe(el);
  return api;
}

// ------------------------------------------------------------------ the three linked charts

/** The shared time axis: equal plot edges, the same vertical gridlines, today, and the dates of the lowest. */
function frameOf(o, w, h, gutter, p, extra) {
  const N = p.n + p.F, left = 5, right = Math.max(left + 10, w - gutter);
  const top = 8, bottom = h - (o.dates === true ? 22 : extra);
  const x = (i) => (N > 1 ? left + (i * (right - left)) / (N - 1) : right);
  const marks = dateTicks(p.dates, x, 58);
  const under = marks.map(([px]) => line(px, top, px, bottom, "var(--line)", 'opacity=".5"')).join("");
  return {
    left, right, top, bottom, x, marks, under,
    over: p.n ? line(x(p.n - 1), top, x(p.n - 1), bottom, "var(--faint)", TODAY) : "",
    geo: {
      n: N, today: Math.max(0, p.n - 1), x, right, top, bottom,
      inv: (px) => ((px - left) / (right - left)) * (N - 1),
      pill: (i) => (i < p.n ? fmtDay(p.dates[i]) : `in ${i - p.n + 1} day${i === p.n ? "" : "s"}`),
    },
  };
}
/** Date labels that fit inside [0, right] and before `limit`. */
const dateLabels = (marks, h, right, limit = Infinity) => marks.map(([px, t]) => {
  const half = (String(t).length * CH) / 2;
  return px - half < 0 || px + half > Math.min(right, limit) ? "" : text(px, h - 6, t, "middle");
}).join("");

/** Value labels in the gutter with their gridlines; labels keep 14 px from each other and from `taken`. */
function valueAxis(marks, y, w, f, h, fmt, taken = null) {
  let out = "", last = null, seen = "";
  for (const v of marks) {
    const py = y(v), t = fmt(v);
    if (py < f.top - 1 || py > f.bottom + 1) continue;
    out += line(f.left, py, f.right, py);
    if ((taken != null && Math.abs(py - taken) < 14) || (last != null && Math.abs(last - py) < 14) || t === seen) continue;
    out += text(w - 1, clamp(py + 4, 10, h - 3), t, "end");
    last = py;
    seen = t;
  }
  return out;
}
const needFor = (labels) => Math.ceil(Math.max(0, ...labels.map((l) => l.length)) * CH) + 8;
const dateAt = (o, i) => priceData(o.hist, o.days).dates[i] ?? null;

/** Price with the average, the bands and the cone of the next month. */
export function rangesChart(el, opts) {
  return interactive(el, opts, (o, w, h) => {
    const p = priceData(o.hist, o.days);
    const [lo, hi] = domain(p.n ? priceValues(p) : []);
    const close = p.n ? p.cut("close") : [], li = lastClose(close);
    const marks = ticks(lo, hi, Math.max(3, Math.floor(h / 64)));
    return {
      need: needFor([...marks.map(fmtPx), li < 0 ? "–" : fmtPx(close[li])]),
      paint(gutter) {
        const f = frameOf(o, w, h, gutter, p, 18);
        const y = (v) => f.top + ((hi - v) / (hi - lo)) * (f.bottom - f.top);
        const mid = p.n ? p.cut("mid") : [];
        let out = f.under + valueAxis(marks, y, w, f, h, fmtPx, li < 0 ? null : y(close[li]));
        if (p.n) out += priceBody(p, f.x, y, 1.8, 'stroke-dasharray="3 4"');
        out += f.over;
        if (li >= 0) out += circle(f.x(li), y(close[li]), 3.5, "var(--text)", DOT) + text(w - 1, clamp(y(close[li]) + 4, 10, h - 3), fmtPx(close[li]), "end", "t");
        const ahead = "in a month", room = p.F > 0 && f.right > 160;
        const limit = room ? f.right - ahead.length * CH - 10 : Infinity;
        if (o.dates === true) out += dateLabels(f.marks, h, f.right, limit);
        if (room) out += text(f.right, h - 6, ahead, "end", "s");
        return {
          ...f.geo, html: out,
          dots(i) {
            const at = (v, color) => (fin(v) ? [[y(v), color]] : []);
            return i < p.n ? [...at(close[i], "var(--text)"), ...at(mid[i], "var(--sec)")]
              : [...at(p.c.up2?.[i - p.n], "var(--sec)"), ...at(p.c.lo2?.[i - p.n], "var(--sec)")];
          },
        };
      },
    };
  }, dateAt, 300);
}

/** Each day's move against a normal day, as bars from zero; accent from 2x. */
export function movesChart(el, opts) {
  return interactive(el, opts, (o, w, h) => {
    const p = priceData(o.hist, o.days);
    const move = p.n ? p.cut("move") : [];
    const big = Math.max(2.4, ...move.filter(fin).map(Math.abs)) * 1.05;
    return {
      need: needFor(["+2×", "−2×"]),
      paint(gutter) {
        const f = frameOf(o, w, h, gutter, p, 6);
        const y = (v) => f.top + ((big - v) / (2 * big)) * (f.bottom - f.top);
        const step = (f.right - f.left) / Math.max(1, f.geo.n - 1);
        const bw = clamp(step * 0.7, 1, 8);
        let out = f.under + line(f.left, y(0), f.right, y(0), "var(--faint)");
        move.forEach((v, i) => {
          if (!fin(v)) return;
          const unusual = Math.abs(v) >= 2;
          out += rect(f.x(i) - bw / 2, Math.min(y(0), y(v)), bw, Math.max(1, Math.abs(y(v) - y(0))), Math.min(2, bw / 2),
            unusual ? "var(--note)" : "var(--sec)", unusual ? "" : 'opacity=".55"');
        });
        out += line(f.left, y(2), f.right, y(2), "var(--sec)", 'stroke-dasharray="4 4"') + line(f.left, y(-2), f.right, y(-2), "var(--sec)", 'stroke-dasharray="4 4"');
        const labels = spread([{ y: y(2) + 4, t: "+2×" }, { y: y(-2) + 4, t: "−2×" }], 13, 10, h - 3);
        for (const l of labels) out += text(w - 1, l.y, l.t, "end");
        out += f.over;
        if (o.dates === true) out += dateLabels(f.marks, h, f.right);
        return { ...f.geo, html: out, dots: (i) => (fin(move[i]) ? [[y(move[i]), Math.abs(move[i]) >= 2 ? "var(--note)" : "var(--sec)"]] : []) };
      },
    };
  }, dateAt, 130);
}

/** The size of a normal day over time: its 1-year average and normal range, from zero. */
export function normalChart(el, opts) {
  return interactive(el, opts, (o, w, h) => {
    const p = priceData(o.hist, o.days);
    const day = (k) => (p.n ? p.cut(k).map((v) => (fin(v) ? v / SQ252 : null)) : []);
    const rv = day("rv"), mean = day("rv_mean"), high = day("rv_high"), low = day("rv_low");
    const all = [...rv, ...mean, ...high].filter(fin);
    const hi = (all.length ? Math.max(...all) : 0) * 1.1 || 0.01;
    const marks = ticks(0, hi, h >= 160 ? 4 : 3);
    const fmt = (v) => `${(v * 100).toFixed(1)}%`;
    return {
      need: needFor(marks.map(fmt)),
      paint(gutter) {
        const f = frameOf(o, w, h, gutter, p, 6);
        const y = (v) => f.top + ((hi - v) / hi) * (f.bottom - f.top);
        let out = f.under + valueAxis(marks, y, w, f, h, fmt) + bandOf(high, low, f.x, y, "var(--band1)") +
          lineOf(mean, f.x, y, "var(--sec)", 1.2, 'stroke-dasharray="4 4"') + lineOf(rv, f.x, y, "var(--text)", 1.6) + f.over;
        if (o.dates === true) out += dateLabels(f.marks, h, f.right);
        return {
          ...f.geo, html: out,
          dots: (i) => [[rv[i], "var(--text)"], [mean[i], "var(--sec)"]].filter(([v]) => fin(v)).map(([v, c]) => [y(v), c]),
        };
      },
    };
  }, dateAt, 150);
}

/** A single line with its own crosshair (the 60 days of a yield). `dates` may be null. */
export function seriesChart(el, opts) {
  return interactive(el, { ...opts, group: null }, (o, w, h) => {
    const values = o.values || [], n = values.length, fmt = o.fmt || fmtPx;
    const dates = o.dates?.length === n ? o.dates : null;
    const [lo, hi] = domain(values, 0.08);
    const marks = ticks(lo, hi, Math.max(3, Math.floor(h / 64)));
    const li = lastClose(values);
    return {
      need: needFor([...marks, ...(li < 0 ? [] : [values[li]])].map((v) => String(fmt(v)))),
      paint(gutter) {
        const left = 5, right = Math.max(left + 10, w - gutter), top = 8, bottom = h - (dates ? 22 : 6);
        const f = { left, right, top, bottom };
        const x = (i) => (n > 1 ? left + (i * (right - left)) / (n - 1) : right);
        const y = (v) => top + ((hi - v) / (hi - lo)) * (bottom - top);
        const xt = dates ? dateTicks(dates, x, 58) : [];
        let out = xt.map(([px]) => line(px, top, px, bottom, "var(--line)", 'opacity=".5"')).join("") +
          valueAxis(marks, y, w, f, h, (v) => esc(fmt(v)), li < 0 ? null : y(values[li])) + lineOf(values, x, y, "var(--text)", 1.8);
        if (li >= 0) out += circle(x(li), y(values[li]), 3.5, "var(--text)", DOT) + text(w - 1, clamp(y(values[li]) + 4, 10, h - 3), esc(fmt(values[li])), "end", "t");
        out += dateLabels(xt, h, right);
        return {
          html: out, n, today: Math.max(0, n - 1), x, right, top, bottom, ownPill: !!dates,
          inv: (px) => ((px - left) / (right - left)) * (n - 1),
          pill: (i) => fmtDay(dates[i]),
          dots: (i) => (fin(values[i]) ? [[y(values[i]), "var(--text)"]] : []),
        };
      },
    };
  }, (o, i) => o.dates?.[i] ?? null, 220);
}

// ------------------------------------------------------------------ lines over one axis

const hourLabels = (x, at, gap) => {
  const out = [];
  let last = -1e9;
  x.forEach((t, i) => {
    if (!String(t).endsWith(":00") || at(i) - last < gap) return;
    out.push([at(i), t]);
    last = at(i);
  });
  return out;
};

const LOG_STEPS = [[1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 8], [1, 1.5, 2, 3, 5, 7], [1, 2, 5], [1, 3], [1]];

/** Round values of a log axis, at most `count` + 1; a narrow range falls back to even steps. */
export function logTicks(lo, hi, count = 5) {
  if (!(lo > 0 && hi > lo)) return [];
  for (const mult of LOG_STEPS) {
    const out = [];
    for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) {
      for (const m of mult) {
        const v = +(m * 10 ** e).toPrecision(6);
        if (v >= lo && v <= hi) out.push(v);
      }
    }
    if (out.length >= 3 && out.length <= count + 1) return out;
  }
  const even = ticks(lo, hi, count).filter((v) => v > 0);
  if (even.length <= count + 2) return even;
  // many decades: every second, third ... power of ten
  return even.filter((_, k) => k % Math.ceil(even.length / count) === 0);
}

/** At most two points per pixel column of a run of [x, y]: the lowest and the highest, so no spike is lost. */
export function thinRun(pts) {
  if (pts.length < 3) return pts;
  const out = [pts[0]];
  let col = null, lo = null, hi = null;
  const flush = () => {
    if (!lo) return;
    for (const p of lo === hi ? [lo] : lo[0] <= hi[0] ? [lo, hi] : [hi, lo]) if (p !== out[out.length - 1]) out.push(p);
  };
  for (const p of pts) {
    const c = Math.floor(p[0]);
    if (c !== col) { flush(); col = c; lo = hi = p; continue; }
    if (p[1] < lo[1]) lo = p;
    if (p[1] > hi[1]) hi = p;
  }
  flush();
  if (out[out.length - 1] !== pts[pts.length - 1]) out.push(pts[pts.length - 1]);
  return out;
}

/** Where the span names go: at the left end of their span, pulled inside the plot, on a second row if taken. */
export function spanLabels(spans, left, right) {
  const rows = [];
  return [...spans].sort((a, b) => a.x0 - b.x0).filter((s) => s.label).map((s) => {
    const wide = String(s.label).length * 6.2 + 2;
    let x = s.x0 + 4, anchor = "start";
    if (x + wide > right) { x = Math.min(s.x1, right) - 3; anchor = "end"; }
    if (anchor === "end" && x - wide < left) { x = left + 3; anchor = "start"; }
    const x0 = anchor === "start" ? x : x - wide, box = { x0, x1: x0 + wide };
    let row = 0;
    while (rows[row]?.some((o) => box.x0 < o.x1 + 6 && box.x1 > o.x0 - 6)) row++;
    (rows[row] ||= []).push(box);
    return { ...s, x, anchor, row, box };
  });
}

/** First and last index of the ISO dates inside [from, to], or null. */
function indexSpan(dates, from, to) {
  const n = dates.length;
  let a = 0, b = n - 1;
  while (a < n && from && String(dates[a]).slice(0, 10) < from) a++;
  while (b >= 0 && to && String(dates[b]).slice(0, 10) > to) b--;
  return a < n && b >= a ? [a, b] : null;
}

/**
 * One or several series on one axis with a crosshair. opts: { x, xKind: "date"|"time", series: [{ name, short?,
 * values, color, dash, width }], base, span: { from, to }, fmt, endLabels, label, signal, onRead(i|null),
 * hidden: names of lines not drawn (also through redraw; at least one line always stays) }.
 * Further: log: true (log scale; values of 0 or less are gaps; default fmt "2×"), spans: [{ from, to (ISO dates,
 * either may be left out), label, color, opacity }] shaded and named at the top, series[].area: true (filled to 0),
 * zero: true (a line at 0), bands: [{ y, label }] dashed level lines. Long series are thinned to about two points
 * per pixel; the crosshair still reads every value.
 * The caller writes the readout in onRead. Returns { redraw(patch), dispose() }.
 */
export function linesChart(el, opts) {
  const xAt = (o, i) => o.x?.[i] ?? null;
  return interactive(el, { ...opts, group: null, onPoint: (i) => opts.onRead?.(i) }, (o, w, h) => {
    const x = o.x || [], n = x.length;
    const every = o.series || [], off = new Set(o.hidden || []);
    const shown = every.filter((s) => !off.has(s.name));
    const series = shown.length ? shown : every.slice(0, 1); // the axis follows what is visible
    const log = !!o.log, filled = !log && series.some((s) => s.area), toZero = !log && (filled || !!o.zero);
    const drawable = (v) => fin(v) && (!log || v > 0);
    const all = series.flatMap((s) => s.values || []).filter(drawable);
    if (drawable(o.base)) all.push(o.base);
    for (const b of o.bands || []) if (drawable(b.y)) all.push(b.y);
    if (toZero) all.push(0);
    let [lo, hi] = domain(log ? all.map(Math.log10) : all, 0.06);
    if (log) { lo = 10 ** lo; hi = 10 ** hi; }
    else if (toZero && all.length > 1) { // zero at the edge stays the edge
      if (all.every((v) => v <= 0) && all.some((v) => v < 0)) hi = 0;
      if (all.every((v) => v >= 0) && all.some((v) => v > 0)) lo = 0;
    }
    const count = Math.max(3, Math.floor(h / 56));
    const marks = log ? logTicks(lo, hi, count) : ticks(lo, hi, count);
    const label = o.fmt || (log ? (v) => `${+v.toPrecision(3)}×` : fmtPx);
    const gridLabels = marks.map((v) => String(label(v)));
    // the lines of the older callers are drawn point for point, as before
    const rich = log || toZero || !!o.spans?.length || !!o.bands?.length;
    // names at the right end (the value when there is one line); short names where the chart is narrow
    const ends = !o.endLabels ? [] : series.map((s) => {
      const i = lastClose(s.values || []);
      if (i < 0) return null;
      const t = every.length === 1 ? String(label(s.values[i])) : String((w < 520 && s.short) || s.name || "");
      return { s, v: s.values[i], t };
    }).filter(Boolean);
    return {
      need: ends.length ? Math.ceil(Math.max(...ends.map((e) => e.t.length)) * CH) + 10 : 6,
      paint(gutter) {
        const left = Math.ceil(Math.max(0, ...gridLabels.map((t) => t.length)) * CH) + 6;
        const right = Math.max(left + 10, w - gutter), bottom = h - 22;
        const at = (i) => (n > 1 ? left + (i * (right - left)) / (n - 1) : right);
        const named = o.xKind === "time" || !n ? [] : spanLabels((o.spans || []).map((s) => {
          const k = indexSpan(x, s.from, s.to);
          return k && { ...s, x0: at(k[0]), x1: at(k[1]) };
        }).filter(Boolean), left, right);
        // the names have their own strip inside the plot, above the highest value
        const top = named.length ? 8 + 14 * (1 + Math.max(...named.map((s) => s.row))) : 8;
        const y = log
          ? (v) => top + ((Math.log(hi) - Math.log(v)) / (Math.log(hi) - Math.log(lo))) * (bottom - top)
          : (v) => top + ((hi - v) / (hi - lo)) * (bottom - top);
        const xt = !n ? [] : o.xKind === "time" ? hourLabels(x, at, 44) : dateTicks(x, at, 58);
        let out = "";
        if (o.span && n) {
          const a = at(clamp(o.span.from, 0, n - 1)), b = at(clamp(o.span.to, 0, n - 1));
          out += rect(Math.min(a, b), top, Math.abs(b - a), bottom - top, 0, "var(--text)", 'style="fill-opacity:.06"');
        }
        if (o.xKind !== "time" && n) {
          for (const s of o.spans || []) {
            const k = indexSpan(x, s.from, s.to);
            if (!k) continue;
            out += rect(at(k[0]), named.length ? 2 : top, Math.max(1, at(k[1]) - at(k[0])), bottom - (named.length ? 2 : top), 0, esc(s.color || "var(--text)"),
              `style="fill-opacity:${fin(s.opacity) ? s.opacity : 0.06}"`);
          }
        }
        out += xt.map(([px]) => line(px, top, px, bottom, "var(--line)", 'opacity=".5"')).join("");
        for (const s of named) out += text(s.x, 13 + 14 * s.row, esc(s.label), s.anchor, "s", `style="fill:${esc(s.color || "var(--sec)")}"`);
        let last = null, seen = "";
        marks.forEach((v, k) => {
          const py = y(v), t = gridLabels[k];
          if (py < top - 1 || py > bottom + 1) return;
          out += line(left, py, right, py);
          if ((last != null && Math.abs(last - py) < 14) || t === seen) return;
          out += text(left - 6, clamp(py + 4, 10, h - 3), esc(t), "end");
          last = py;
          seen = t;
        });
        if (drawable(o.base)) out += line(left, y(o.base), right, y(o.base), "var(--sec)", 'stroke-dasharray="4 4"');
        if (o.zero && !log) out += line(left, y(0), right, y(0), "var(--faint)");
        const levels = (o.bands || []).filter((b) => drawable(b.y));
        for (const b of levels) out += line(left, y(b.y), right, y(b.y), "var(--sec)", 'stroke-dasharray="4 4"');
        const thin = (rich || n > 1500) && n > 2 * (right - left);
        const valuesOf = (s) => (log ? (s.values || []).map((v) => (drawable(v) ? v : null)) : s.values || []);
        // the first series is drawn last, on top
        for (const s of [...series].reverse()) {
          const color = s.color || "var(--text)", width = s.width || 1.6, dash = s.dash ? `stroke-dasharray="${esc(s.dash)}"` : "";
          for (const whole of runs(valuesOf(s), at, y)) {
            const r = thin ? thinRun(whole) : whole;
            if (r.length < 2) { out += circle(r[0][0], r[0][1], Math.max(1, width), color); continue; }
            if (s.area && !log) out += area(r, [[r[0][0], y(0)], [r[r.length - 1][0], y(0)]], color, 0.14);
            out += path(r, color, width, dash);
          }
        }
        for (const b of spread(levels.filter((b) => b.label).map((b) => ({ t: b.label, y: y(b.y) - 4 })), 13, top + 9, bottom - 3)) {
          out += text(right - 3, b.y, esc(b.t), "end", "s", 'style="paint-order:stroke;stroke:var(--surface);stroke-width:3px"');
        }
        const labels = spread(ends.map((e) => ({ ...e, y: y(e.v) + 4 })), 13, 10, Math.max(10, bottom + 4));
        for (const l of labels) out += text(right + 8, l.y, esc(l.t), "start", every.length === 1 ? "t" : "s", `style="fill:${esc(l.s.color || "var(--text)")}"`);
        out += xt.map(([px, t]) => {
          const half = (String(t).length * CH) / 2;
          return px - half < 0 || px + half > w ? "" : text(px, h - 6, esc(t), "middle");
        }).join("");
        return {
          html: out, n, today: Math.max(0, n - 1), x: at, right, top, bottom, ownPill: true,
          inv: (px) => ((px - left) / Math.max(1, right - left)) * (n - 1),
          pill: (i) => esc(o.xKind === "time" ? String(x[i]) : fmtDay(String(x[i]))),
          dots: (i) => series.filter((s) => drawable(s.values?.[i])).map((s) => [y(s.values[i]), s.color || "var(--text)"]),
        };
      },
    };
  }, xAt, 240);
}

/**
 * Legend buttons that hide and show the lines of a linesChart. Markup, anywhere below `root` (it may be
 * rendered again later, then call sync()):
 *   <button type="button" data-line="<series name>" aria-pressed="true">…</button>
 * aria-pressed="false" at the start means hidden. The last visible line cannot be hidden.
 * Returns { hidden: Set, sync(), dispose() }; `onChange(hidden)` runs after each change.
 */
export function legendToggles(root, chart, { onChange, signal } = {}) {
  const buttons = () => [...root.querySelectorAll("button[data-line]")];
  const hidden = new Set(buttons().filter((b) => b.getAttribute("aria-pressed") === "false").map((b) => b.dataset.line));
  const sync = () => buttons().forEach((b) => b.setAttribute("aria-pressed", String(!hidden.has(b.dataset.line))));
  const click = (e) => {
    const b = e.target.closest?.("button[data-line]");
    if (!b || !root.contains(b)) return;
    const name = b.dataset.line;
    if (hidden.has(name)) hidden.delete(name);
    else if (buttons().some((x) => x.dataset.line !== name && !hidden.has(x.dataset.line))) hidden.add(name);
    else return;
    sync();
    chart.redraw({ hidden: new Set(hidden) });
    onChange?.(hidden);
  };
  root.addEventListener("click", click, { signal });
  if (hidden.size) chart.redraw({ hidden: new Set(hidden) });
  sync();
  return { hidden, sync, dispose: () => root.removeEventListener("click", click) };
}

// ------------------------------------------------------------------ the rotation map
const LABEL_CH = 6; // one sans character at 11 px
const DIRECTIONS = [[1, 0], [-1, 0], [0, -1], [0, 1], [0.8, -0.7], [-0.8, -0.7], [0.8, 0.7], [-0.8, 0.7]];

/** The first free place around a dot, or null. */
function labelPlace(dot, width, taken, box) {
  for (let ring = 0; ring < 10; ring++) {
    const d = 8 + ring * 7;
    for (const [dx, dy] of DIRECTIONS) {
      const cx = dot.cx + dx * d, cy = dot.cy + dy * (d + (dx ? 0 : 1));
      const x0 = dx > 0 ? cx : dx < 0 ? cx - width : cx - width / 2;
      const b = { x0, x1: x0 + width, y0: cy - 6.5, y1: cy + 6.5 };
      if (b.x0 < box.x0 || b.x1 > box.x1 || b.y0 < box.y0 || b.y1 > box.y1 || taken.some((o) => hit(b, o))) continue;
      return { b, far: ring > 0, anchor: dx > 0 ? "start" : dx < 0 ? "end" : "middle", x: cx, y: cy };
    }
  }
  return null;
}

/**
 * Places a label for every dot. The order decides who finds room, so a failed dot moves to the front and
 * all are placed again; the fullest attempt wins.
 */
function placeLabels(dots, fixed, box) {
  const heads = dots.map((d) => ({ x0: d.cx - 5, x1: d.cx + 5, y0: d.cy - 5, y1: d.cy + 5 }));
  const crowd = (a) => dots.filter((o) => Math.hypot(o.cx - a.cx, o.cy - a.cy) < 44).length;
  let order = [...dots].sort((a, b) => crowd(b) - crowd(a)), best = new Map();
  for (let pass = 0; pass < 24; pass++) {
    const taken = [...fixed, ...heads], got = new Map(), missed = [];
    for (const d of order) {
      const p = labelPlace(d, d.label.length * LABEL_CH + 2, taken, box);
      if (p) { got.set(d, p); taken.push(p.b); } else missed.push(d);
    }
    if (got.size > best.size) best = got;
    if (!missed.length) break;
    order = [...missed, ...order.filter((d) => !missed.includes(d))];
  }
  return best;
}

/** Geometry of the map for a given size. Pure, so it can be checked without a page. */
export function rotationMapLayout(points, w, h, name = (t) => t) {
  const box = { x0: 20, x1: w - 2, y0: 2, y1: h - 20 };
  // extent from where the sectors are now (trails may leave the box), per axis so that a cluster spreads out
  const ext = (k) => Math.max(0.6, ...points.map((p) => Math.abs(p[k] - 100))) * 1.3;
  const ex = ext("x"), ey = ext("y");
  const X = (v) => box.x0 + ((v - (100 - ex)) / (2 * ex)) * (box.x1 - box.x0);
  const Y = (v) => box.y1 - ((v - (100 - ey)) / (2 * ey)) * (box.y1 - box.y0);
  const corners = [["Improving", 0, 0, 0.05], ["Leading", 1, 0, 0.1], ["Lagging", 0, 1, 0.02], ["Weakening", 1, 1, 0.05]].map(([title, right, low, shade]) => {
    const x = right ? box.x1 - 8 : box.x0 + 8, y = low ? box.y1 - 8 : box.y0 + 16, tw = title.length * LABEL_CH + 4;
    return { title, right, low, shade, x, y, b: { x0: right ? x - tw : x, x1: right ? x : x + tw, y0: y - 10, y1: y + 3 } };
  });
  const dots = points.map((p) => ({ p, cx: X(p.x), cy: Y(p.y), label: String(name(p.ticker) || p.ticker) }));
  const labels = placeLabels(dots, corners.map((c) => c.b), box);
  return { box, X, Y, corners, dots: dots.map((d) => ({ ...d, place: labels.get(d) || null })) };
}

const maps = new WeakMap();

/**
 * The big rotation map. A tap, click or Enter on a sector selects it (`onSelect(ticker)`): its trail turns
 * bright with a point per week and the others fade. Returns { select(ticker), redraw(), dispose() }.
 */
export function rotationMap(el, { points, name, selected = null, onSelect, signal } = {}) {
  maps.get(el)?.dispose();
  const list = (points || []).filter((p) => fin(p.x) && fin(p.y));
  const nameOf = (t) => String((typeof name === "function" ? name(t) : name?.[t]) || t);
  const id = `rot-map-${++clipId}`;
  let sel = selected, geo = null, size = "", frame = 0;

  el.style.touchAction = "pan-y";

  function draw() {
    const w = el.clientWidth, h = el.clientHeight > 20 ? el.clientHeight : 340;
    if (!w) return;
    size = `${w}x${el.clientHeight}`;
    geo = rotationMapLayout(list, w, h, nameOf);
    const { box, X, Y, corners, dots } = geo;
    const held = el.contains(document.activeElement) ? document.activeElement.dataset.t : null;
    const xm = X(100), ym = Y(100);
    let out = "";
    for (const c of corners) {
      out += rect(c.right ? xm + 1 : box.x0, c.low ? ym + 1 : box.y0, c.right ? box.x1 - xm - 1 : xm - box.x0 - 1,
        c.low ? box.y1 - ym - 1 : ym - box.y0 - 1, 10, "var(--text)", `style="fill-opacity:${c.shade}"`);
      out += text(c.x, c.y, c.title, c.right ? "end" : "start", "s");
    }
    out += line(xm, box.y0, xm, box.y1, "var(--faint)") + line(box.x0, ym, box.x1, ym, "var(--faint)");
    const mid = (box.y0 + box.y1) / 2;
    out += text((box.x0 + box.x1) / 2, h - 5, "Relative strength vs S&amp;P 500 →", "middle", "s") +
      text(11, mid, "Gaining momentum →", "middle", "s", `transform="rotate(-90 11 ${mid})"`);

    // the chosen sector is drawn last, on top
    const ordered = [...dots].sort((a, b) => (a.p.ticker === sel) - (b.p.ticker === sel));
    let trails = "";
    for (const { p } of ordered) {
      const on = p.ticker === sel;
      // beside a chosen sector the others keep two steps only, and fade far back
      const pts = trailPoints(p).slice(on ? 0 : sel ? -3 : -5).map(([a, b]) => [X(a), Y(b)]);
      if (pts.length < 2) continue;
      if (!on) { trails += path(pts, "var(--sec)", 1.2, `opacity="${sel ? 0.08 : 0.35}"`); continue; }
      // older steps fainter, so that the direction can be read
      const age = (i) => (0.25 + (0.75 * i) / (pts.length - 1)).toFixed(2);
      trails += pts.slice(1).map((q, i) => path([pts[i], q], "var(--text)", 2, `opacity="${age(i + 1)}"`)).join("") +
        pts.slice(0, -1).map(([px, py], i) => circle(px, py, 2.6, "var(--text)", `opacity="${age(i)}"`)).join("");
    }
    out += `<clipPath id="${id}"><rect x="${box.x0}" y="${box.y0}" width="${box.x1 - box.x0}" height="${box.y1 - box.y0}"/></clipPath><g clip-path="url(#${id})">${trails}</g>`;
    for (const { p, cx, cy, label, place } of ordered) {
      const on = p.ticker === sel;
      if (place?.far) out += line(cx, cy, clamp(cx, place.b.x0, place.b.x1), place.y, "var(--faint)");
      if (place) out += text(place.x, place.y + 4, esc(label), place.anchor, on ? "s t" : "s", `style="paint-order:stroke;stroke:var(--surface);stroke-width:3px${on ? ";font-weight:650" : ""}"`);
      out += circle(cx, cy, on ? 6 : 4.5, "var(--text)", DOT);
    }
    // one focus stop per sector; pointers are answered by the whole map (the nearest dot wins)
    for (const { p, cx, cy } of dots) {
      out += `<circle class="rot-hit" cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="11" fill="transparent" tabindex="0" role="button" data-t="${esc(p.ticker)}" aria-pressed="${p.ticker === sel}" aria-label="${esc(`${nameOf(p.ticker)}: ${p.quadrant}`)}"/>`;
    }
    el.innerHTML = `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="group" aria-label="Sector rotation map">${out}</svg>`;
    if (held) el.querySelector(`[data-t="${CSS.escape(held)}"]`)?.focus({ preventScroll: true });
  }

  function select(ticker, tell) {
    if (!ticker || ticker === sel) return;
    sel = ticker;
    draw();
    if (tell) onSelect?.(ticker);
  }
  /** The sector at a point of the map: its label, else the nearest dot within 22 px. */
  function at(x, y) {
    let best = null, near = 22;
    for (const d of geo?.dots || []) {
      const dist = Math.hypot(d.cx - x, d.cy - y);
      if (dist <= near) { near = dist; best = d; }
    }
    best ||= geo?.dots.find((d) => d.place && hit(d.place.b, { x0: x, x1: x, y0: y, y1: y }));
    return best?.p.ticker || null;
  }
  const point = (e) => { const r = el.getBoundingClientRect(); return at(e.clientX - r.left, e.clientY - r.top); };
  const on = {
    click: (e) => select(point(e), true),
    pointermove: (e) => { if (e.pointerType === "mouse") el.style.cursor = point(e) ? "pointer" : ""; },
    keydown: (e) => {
      const t = e.target.dataset?.t;
      if (!t || e.altKey || e.ctrlKey || e.metaKey) return;
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(t, true); return; }
      const step = e.key === "ArrowRight" || e.key === "ArrowDown" ? 1 : e.key === "ArrowLeft" || e.key === "ArrowUp" ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      e.stopPropagation();
      const all = [...el.querySelectorAll(".rot-hit")];
      all[(all.indexOf(e.target) + step + all.length) % all.length]?.focus();
    },
  };
  for (const [type, fn] of Object.entries(on)) el.addEventListener(type, fn);

  const ro = new ResizeObserver(() => {
    if (!el.isConnected) { dispose(); return; }
    frame ||= requestAnimationFrame(() => {
      frame = 0;
      if (`${el.clientWidth}x${el.clientHeight}` !== size) draw();
    });
  });
  function dispose() {
    ro.disconnect();
    cancelAnimationFrame(frame);
    for (const [type, fn] of Object.entries(on)) el.removeEventListener(type, fn);
    signal?.removeEventListener("abort", dispose);
    maps.delete(el);
    geo = null;
  }
  const api = { select: (t) => select(t, false), redraw: draw, dispose };
  if (signal?.aborted) return api;
  maps.set(el, api);
  signal?.addEventListener("abort", dispose);
  draw();
  ro.observe(el);
  return api;
}
