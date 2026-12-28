// The drawings of the paper book, for the tiles and (with `big: true`, about 340 to 1100 px wide and 300 to
// 420 px high) for the full views. Pure functions: a box of w x h pixels in, an svg string out (viz.js).
// Returns, shares and shortfall are decimals (0.012 is 1.2%), slippage is in basis points. Colours are var(--…).
import { svg, line, text, circle, rect, path, ticks, dateTicks } from "./viz.js";
import { isNum, esc, fPct, fSgnPct } from "./lab-kit.js";
import { bookLabel } from "./paper-data.js";

const MONO = 6.7, SANS = 5.7; // px per character at 11 px, rather generous
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lin = ([a, b], p, q) => (v) => p + ((v - a) / (b - a || 1)) * (q - p);
const domain = (values, pad = 0.08) => {
  const lo = Math.min(...values), hi = Math.max(...values), p = (hi - lo) * pad || 0.001;
  return [lo - p, hi + p];
};
/** A name in `px` pixels: whole, else its first word, else cut. */
function fit(name, px, ch = SANS) {
  const s = String(name), room = Math.floor(px / ch);
  if (s.length <= room) return s;
  const first = s.split(/[\s,:]+/)[0];
  if (first.length <= room) return first;
  return room >= 3 ? `${s.slice(0, room - 1)}.` : s.slice(0, Math.max(1, room));
}
const dashed = 'stroke-dasharray="3 3"';
/** Keeps a figure readable where a gridline runs behind it. */
const HALO = 'style="paint-order:stroke;stroke:var(--surface);stroke-width:4px"';
const hollow = 'stroke="var(--text)" stroke-width="1.6"';

/**
 * A book against its benchmark: model bright, benchmark dashed grey, one scale, a dot at the end.
 * A single close is drawn as dots. Returns "" without any figure.
 * @param {number} w
 * @param {number} h
 * @param {{dates?: string[], model: (number|null)[], benchmark?: (number|null)[]|null, alpaca?: (number|null)[]|null}} series
 *   the result of bookSeries(b); returns since start.
 * @param {{big?: boolean, label?: string}} [opts] big: grid with percent labels, dates below, the account line
 *   (`alpaca`, grey) if there is one.
 */
export function bookMini(w, h, series, { big = false, label = "Model against its benchmark since the start" } = {}) {
  const model = series?.model || [], bench = series?.benchmark || [], account = (big && series?.alpaca) || [];
  const all = [...model, ...bench, ...account].filter(isNum);
  if (!all.length) return "";
  const days = model.length;
  const left = big ? 50 : 1, right = big ? 8 : 4, top = big ? 8 : 4, bottom = big ? 20 : 4;
  const [lo, hi] = domain([0, ...all]);
  const x = (i) => (days > 1 ? left + (i * (w - left - right)) / (days - 1) : w - right);
  const y = lin([lo, hi], h - bottom, top);
  let out = "";
  if (big) {
    for (const v of ticks(lo, hi, 4)) out += line(left, y(v), w, y(v), Math.abs(v) < 1e-9 ? "var(--faint)" : "var(--line)") + text(left - 6, y(v) + 4, fSgnPct(v, 1), "end");
    if (series.dates) out += dateTicks(series.dates, x).map(([px, s]) => text(px, h - 4, s, "middle")).join("");
  }
  const draw = (values, color, width, attrs, r) => {
    const pts = values.map((v, i) => (isNum(v) ? [x(i), y(v)] : null)).filter(Boolean);
    if (!pts.length) return "";
    const [ex, ey] = pts[pts.length - 1];
    return (pts.length > 1 ? path(pts, color, width, attrs) : "") + (r ? circle(ex, ey, r, color) : "");
  };
  out += draw(bench, "var(--sec)", 1.2, dashed, days > 1 ? 0 : 2.5);
  out += draw(account, "var(--sec)", 1.4, "", 2.5);
  out += draw(model, "var(--text)", big ? 2 : 1.8, "", 3);
  return svg(w, h, out, label);
}

/**
 * The course of an account or book as one line around its dashed starting level, a dot at the end; `bench` is a
 * second, dashed line. Returns "" without two values.
 * @param {number} w
 * @param {number} h
 * @param {(number|null)[]} values
 * @param {{base?: number, bench?: (number|null)[]|null, label?: string}} [opts] base: the level at the start.
 */
export function courseLine(w, h, values, { base = 0, bench = null, label = "" } = {}) {
  const has = (values || []).filter(isNum);
  if (has.length < 2) return "";
  const n = values.length, [lo, hi] = domain([base, ...has, ...(bench || []).filter(isNum)]);
  const x = (i) => 1 + (i * (w - 6)) / (n - 1), y = lin([lo, hi], h - 4, 4);
  const pts = (list) => list.map((v, i) => (isNum(v) ? [x(i), y(v)] : null)).filter(Boolean);
  const own = pts(values), [ex, ey] = own.at(-1);
  return svg(w, h, line(0, y(base), w, y(base), "var(--faint)", 'stroke-dasharray="2 4"') + (bench ? path(pts(bench), "var(--sec)", 1.2, dashed) : "")
    + path(own, "var(--text)", 1.8) + circle(ex, ey, 3, "var(--text)"), label);
}

/**
 * Model against account, one row per book: model a filled dot, account a hollow dot, the bar between them is
 * the shortfall (account minus model; down colour when it trailed), its figure at the right in percent.
 * A row with alpaca null is greyed and says "no fills".
 * @param {number} w
 * @param {number} h
 * @param {{label: string, name: string, model: number|null, alpaca: number|null, shortfall: number|null}[]} rows
 *   from gapOf(b); label = bookLabel(b), name = shortBook(b.name), both plain text.
 * @param {{big?: boolean}} [opts] big: full names, the return axis below, and each dot's return.
 */
export function gapRows(w, h, rows, { big = false } = {}) {
  if (!rows?.length) return "";
  const has = (r) => isNum(r.alpaca) && isNum(r.model) && isNum(r.shortfall);
  const names = big ? Math.min(Math.round(w * 0.3), 200) : Math.min(64, Math.round(w * 0.32));
  const figs = big ? 58 : 48;
  const values = rows.filter(has).flatMap((r) => [r.model, r.alpaca]);
  const [lo, hi] = domain([0, ...values], 0.02);
  const inset = big ? 26 : 6;
  const x0 = names + 4, x1 = w - figs, x = lin([lo, hi], x0 + inset, x1 - inset);
  const top = big ? 22 : 0, bottom = big ? 22 : 0;
  const g = (h - top - bottom) / rows.length;
  let out = line(x(0), top, x(0), h - bottom, "var(--faint)", 'stroke-dasharray="2 4"');
  if (big) {
    out += text(w, 13, "shortfall", "end", "s"); // the key of the dots stands above the drawing, with its explanations
    for (const v of ticks(lo, hi, w < 520 ? 3 : 6)) {
      if (x(v) < x0 + 14 || x(v) > x1 - 14) continue;
      out += text(x(v), h - 4, fSgnPct(v, 1), "middle");
    }
  }
  rows.forEach((r, i) => {
    const y = top + g * (i + 0.5), ok = has(r);
    out += text(0, y + 4, esc(fit(big && r.name && r.name.length * SANS <= names ? r.name : r.label, names)), "start", ok ? "s t" : "s");
    out += line(x0, y, x1, y);
    if (!ok) {
      out += rect((x0 + x1) / 2 - 27, y - 8, 54, 16, 8, "var(--raised)") + text((x0 + x1) / 2, y + 4, "no fills", "middle", "s");
      return;
    }
    // below 0.005% the figure reads 0.00%: no colour of a direction then
    const tone = r.shortfall < -5e-5 ? "var(--down)" : r.shortfall > 5e-5 ? "var(--up)" : "var(--sec)";
    const m = x(r.model), a = x(r.alpaca);
    out += rect(Math.min(m, a), y - 2, Math.abs(m - a), 4, 2, tone) + circle(m, y, 3.6, "var(--text)") + circle(a, y, 5.6, "none", hollow);
    out += text(w, y + 4, fSgnPct(r.shortfall, 2), "end", "", `style="fill:${tone}"`);
    if (big && g >= 34) {
      const at = (v) => clamp(v, x0 + 20, x1 - 20);
      out += text(at(m), y - 10, fSgnPct(r.model, 2), "middle", "t", HALO) + text(at(a), y + 19, fSgnPct(r.alpaca, 2), "middle", "", HALO);
    }
  });
  const said = rows.map((r) => (has(r) ? `${r.label}: model ${fSgnPct(r.model, 2)}, account ${fSgnPct(r.alpaca, 2)}, shortfall ${fSgnPct(r.shortfall, 2)}` : `${r.label}: no fills`)).join("; ");
  return svg(w, h, out, said);
}

/**
 * Share of each book that is invested, one column per book, the share at the top and the name below.
 * @param {number} w
 * @param {number} h
 * @param {{label: string, name?: string, model: number|null, alpaca: number|null}[]} items from investedOf(b);
 *   a book with both null (no close yet) is an empty column.
 * @param {{big?: boolean}} [opts] small: the account's share where there is one, else the model's (fainter).
 *   big: model and account side by side with their figures, a percent scale and a legend.
 */
export function workColumns(w, h, items, { big = false } = {}) {
  if (!items?.length) return "";
  const n = items.length;
  const share = (it) => (isNum(it.alpaca) ? it.alpaca : it.model);
  const said = items.map((it) => `${it.label} ${isNum(share(it)) ? `${fPct(share(it), 0)} in the ${isNum(it.alpaca) ? "account" : "model"}` : "no close yet"}`).join(", ");
  let out = "";
  if (!big) {
    const gap = n > 8 ? 3 : 6, cw = (w - gap * (n - 1)) / n, H = h - 16;
    items.forEach((it, i) => {
      const x = i * (cw + gap), v = share(it);
      out += rect(x, 0, cw, H, Math.min(8, cw / 3), "var(--text)", 'style="fill-opacity:.08"');
      if (isNum(v)) {
        const fh = H * clamp(v, 0, 1);
        out += rect(x, H - fh, cw, fh, Math.min(8, cw / 3, fh / 2), "var(--text)", `style="fill-opacity:${isNum(it.alpaca) ? 0.32 : 0.2}"`);
        const s = `${Math.round(v * 100)}${cw >= 34 ? "%" : ""}`;
        if (cw >= s.length * MONO && H >= 18) out += text(x + cw / 2, 14, s, "middle", "t");
      }
      out += text(x + cw / 2, h - 3, esc(fit(it.label, cw + gap - 4, 6.4)), "middle", "s");
    });
    return svg(w, h, out, said);
  }
  const two = items.some((it) => isNum(it.alpaca));
  const left = 38, top = two ? 36 : 20, bottom = 34;
  const hi = Math.max(1, ...items.flatMap((it) => [it.model, it.alpaca]).filter(isNum));
  const y = lin([0, hi], h - bottom, top), slot = (w - left) / n;
  for (const v of [0, 0.25, 0.5, 0.75, 1]) out += line(left, y(v), w, y(v)) + text(left - 6, y(v) + 4, `${v * 100}%`, "end");
  if (two) {
    out += rect(left, 3, 10, 10, 3, "var(--text)", 'style="fill-opacity:.35"') + text(left + 16, 12, "model", "start", "s") +
      rect(left + 66, 3, 10, 10, 3, "var(--text)") + text(left + 82, 12, "account", "start", "s");
  }
  const bar = clamp(slot * (two ? 0.34 : 0.5), 4, 46);
  const figures = slot >= (two ? 66 : 34);
  items.forEach((it, i) => {
    const mid = left + slot * (i + 0.5);
    const bars = two ? [[it.model, mid - bar - 1, 0.35], [it.alpaca, mid + 1, 1]] : [[it.model, mid - bar / 2, 0.55]];
    for (const [v, x, op] of bars) {
      if (!isNum(v)) continue;
      const fh = y(0) - y(v);
      out += rect(x, y(v), bar, fh, Math.min(5, bar / 3, fh / 2), "var(--text)", `style="fill-opacity:${op}"`);
      if (figures) out += text(x + bar / 2, y(v) - 5, `${Math.round(v * 100)}%`, "middle", "t");
    }
    // the full name on up to two lines where the column has the room, else the short label
    const name = String(it.name || it.label), room = Math.floor((slot - 6) / SANS);
    const lines = [""];
    for (const word of name.split(" ")) {
      const last = lines.length - 1, next = lines[last] ? `${lines[last]} ${word}` : word;
      if (next.length <= room || !lines[last]) lines[last] = next; else lines.push(word);
    }
    const use = lines.length <= 2 && lines.every((s) => s.length <= room) ? lines : [fit(it.label, slot - 4)];
    use.forEach((s, k) => { out += text(mid, h - bottom + 16 + k * 13, esc(s), "middle", "s t"); });
  });
  return svg(w, h, out, said);
}

const TONES = ["var(--text)", "var(--sec)", "var(--faint)"];
/**
 * The largest net positions as bars with their share of the account. The bar of a name held by several books
 * is cut into one segment per book (largest first, three tones).
 * @param {number} w
 * @param {number} h as many names are drawn as fit (22 px each, big: 26 px); give rows * 26 to show them all.
 * @param {{symbol: string, total: number, books: Object<string, number>}[]} rows accountOf(d).net
 * @param {{big?: boolean}} [opts] big: the books' names inside their segments where they fit and, from 640 px,
 *   listed beside each row.
 */
export function positionBars(w, h, rows, { big = false } = {}) {
  const list = [...(rows || [])].filter((r) => isNum(r.total)).sort((a, b) => b.total - a.total);
  if (!list.length) return "";
  const each = big ? 26 : 22;
  const shown = list.slice(0, Math.max(1, Math.floor(h / each)));
  const g = Math.min(h / shown.length, big ? 34 : 30);
  const names = big ? 58 : 46, figs = big ? 50 : 42;
  const books = big && w >= 640 ? 230 : 0;
  const room = Math.max(10, w - names - figs - books);
  const max = Math.max(...shown.map((r) => Math.abs(r.total)), 1e-9);
  const nameOf = (id) => bookLabel({ id });
  let out = "";
  const said = [];
  shown.forEach((r, i) => {
    const y = g * (i + 0.5), t = big ? 12 : 8;
    const parts = Object.entries(r.books || {}).filter(([, v]) => isNum(v)).sort((a, b) => b[1] - a[1]);
    const whole = (Math.abs(r.total) / max) * room, sum = parts.reduce((s, [, v]) => s + Math.abs(v), 0);
    out += text(0, y + 4, esc(r.symbol), "start", "t");
    if (parts.length < 2 || !sum) out += rect(names, y - t / 2, Math.max(3, whole), t, 3, "var(--text)", 'style="fill-opacity:.6"');
    else {
      let at = names;
      parts.forEach(([id, v], k) => {
        const width = (Math.abs(v) / sum) * whole;
        out += rect(at, y - t / 2, Math.max(1.5, width - 1.5), t, Math.min(3, width / 3), TONES[k % 3], k ? "" : 'style="fill-opacity:.85"');
        if (big && width >= nameOf(id).length * 6.4 + 8) out += text(at + 4, y + 4, esc(nameOf(id)), "start", "s", 'style="fill:var(--bg)"');
        at += width;
      });
    }
    out += text(w - books, y + 4, fPct(r.total, 1), "end", "t");
    if (books) out += text(w - books + 14, y + 4, esc(fit(parts.map(([id]) => nameOf(id)).join(", "), books - 14)), "start", "s");
    said.push(`${r.symbol} ${fPct(r.total, 1)}${parts.length > 1 ? `, ${parts.length} books` : ""}`);
  });
  return svg(w, h, out, `Largest positions, share of the account: ${said.join("; ")}`);
}

/**
 * Slippage of the fills as a dot histogram around the official close (0 bp; right of it: worse than the close).
 * The scale is symmetric and covers 95% of the fills (at least 5 bp); the rest sit at its edges.
 * @param {number} w
 * @param {number} h
 * @param {(number|null)[]} values slippage in bp; missing ones are not drawn.
 * @param {{big?: boolean}} [opts] big: axis ticks, gridlines and the axis title.
 */
export function fillDots(w, h, values, { big = false } = {}) {
  const list = (values || []).filter(isNum);
  if (!list.length) return svg(w, h, text(w / 2, h / 2 + 4, "no figures", "middle", "s"), "No fill has a slippage figure");
  const sizes = list.map(Math.abs).sort((a, b) => a - b);
  const limit = Math.max(5, Math.ceil(sizes[Math.floor((sizes.length - 1) * 0.95)] / 5) * 5);
  const d = big ? 9 : 7, bottom = big ? 36 : 17, edge = big ? 16 : d / 2 + 1;
  const half = Math.max(1, Math.floor((w / 2 - edge) / (d + 1)));
  const x = lin([-limit, limit], edge, w - edge), base = h - bottom;
  const bins = new Map();
  for (const v of list) {
    const k = Math.round((clamp(v, -limit, limit) / limit) * half);
    bins.set(k, (bins.get(k) || 0) + 1);
  }
  const most = Math.max(...bins.values());
  const step = most > 1 ? Math.min(d + 1, (base - d - 4) / (most - 1)) : d + 1;
  let out = "";
  if (big) {
    for (const v of [-limit, -limit / 2, limit / 2, limit]) out += line(x(v), 4, x(v), base) + text(x(v), base + 15, `${v > 0 ? "+" : "−"}${+Math.abs(v).toFixed(1)}`, "middle");
    out += text(w / 2, h - 4, "slippage in bp, right is worse than the close", "middle", "s");
  }
  out += line(0, base, w, base) + line(x(0), 2, x(0), base, "var(--sec)");
  out += text(x(0), base + 15, "close", "middle", "s");
  if (!big) {
    if (w >= 170) out += text(0, base + 15, `−${limit}`, "start");
    out += text(w, base + 15, `+${limit} bp`, "end");
  }
  for (const [k, count] of bins) {
    for (let i = 0; i < count; i++) out += circle(x((k / half) * limit), base - d / 2 - 2 - i * step, d / 2 - 0.3, "var(--text)", 'fill-opacity=".8"');
  }
  return svg(w, h, out, `Slippage of ${list.length} fills against the official close, from ${Math.min(...list).toFixed(1)} to ${Math.max(...list).toFixed(1)} basis points`);
}
