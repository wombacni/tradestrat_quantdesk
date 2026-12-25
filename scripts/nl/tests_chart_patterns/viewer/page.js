"use strict";
(() => {
const $ = id => document.getElementById(id);
const load = id => { const e = $(id); return e ? JSON.parse(e.textContent) : null; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num = x => typeof x === "number" && isFinite(x);
const fix = (x, d = 2) => num(x) ? x.toFixed(d) : "n/a";
const pct = (x, d = 1) => num(x) ? (100 * x).toFixed(d) + "%" : "n/a";
const signed = (x, d = 1) => num(x) ? (x >= 0 ? "+" : "") + (100 * x).toFixed(d) + "%" : "n/a";
const MODELS = {engine: "engine", picture_small: "L1 pictures, 20 days", picture_large: "L1 pictures, 60 days",
  daily: "L2 daily bars", half_hour: "L3 half-hours", daily_levels: "L2 with levels", half_hour_levels: "L3 with levels"};
const RULES = {base: "tight base", flag: "flag", cup: "cup with handle", double_bottom: "double bottom",
  triangle: "ascending triangle", hammer: "hammer", engulfing: "engulfing", break: "break of resistance",
  rejection: "rejection at resistance", bounce: "bounce on support", leave_zone: "leaves volume zone",
  air_above: "thin air above", round_surge: "round price, volume surge", round_quiet: "round price, quiet",
  in_range: "a range", inverse_head_shoulders: "inverse head and shoulders", head_shoulders: "head and shoulders",
  double_top: "double top", triple_top: "triple top", triple_bottom: "triple bottom", rounding_bottom: "rounding bottom",
  pennant: "pennant", rectangle: "rectangle", symmetrical_triangle: "symmetrical triangle", descending_triangle: "descending triangle",
  rising_wedge: "rising wedge", falling_wedge: "falling wedge", channel_up: "up channel broken", channel_down: "down channel broken",
  bear_flag: "bear flag", breakaway_gap: "breakaway gap", exhaustion_gap: "exhaustion gap", gap_filled: "gap filled", doji: "doji",
  morning_star: "morning star", evening_star: "evening star", shooting_star: "shooting star", bearish_engulfing: "bearish engulfing",
  three_soldiers: "three white soldiers", inside_bar: "inside bar", outside_bar: "outside bar", narrow_seven: "narrowest range of 7",
  selling_climax: "selling climax", buying_climax: "buying climax", quiet_surge: "volume surge after quiet"};
/* the plan's groups; what is in none of them points nowhere and starts switched off */
const GROUPS = {continuation: ["flag", "cup", "triangle", "pennant", "breakaway_gap", "quiet_surge"],
  "bullish reversal": ["double_bottom", "hammer", "engulfing", "inverse_head_shoulders", "triple_bottom", "rounding_bottom", "falling_wedge",
    "channel_down", "morning_star", "three_soldiers", "selling_climax"],
  range: ["base", "rectangle", "symmetrical_triangle", "in_range"],
  bearish: ["head_shoulders", "double_top", "triple_top", "descending_triangle", "rising_wedge", "channel_up", "bear_flag", "evening_star",
    "shooting_star", "bearish_engulfing", "exhaustion_gap", "buying_climax"],
  "no direction": ["gap_filled", "doji", "inside_bar", "outside_bar", "narrow_seven"]};
const COLORS = {continuation: "#9db2ff", "bullish reversal": "#58d39b", range: "#e6c36a", bearish: "#ff9d6b", "no direction": "#a8a8a8"};
const groupOf = r => Object.keys(GROUPS).find(g => GROUPS[g].includes(r)) || "levels";
const colorOf = r => COLORS[groupOf(r)] || "#9db2ff";
const dot = r => `<i class="dot" style="background:${colorOf(r)}"></i>`;
const grouped = (o, row, span) => [...Object.keys(GROUPS), "levels"].map(g => {
  const own = Object.entries(o).filter(([k]) => groupOf(k) === g);
  return own.length ? `<tr><th colspan="${span}"><i class="dot" style="background:${COLORS[g] || "#9db2ff"}"></i>${esc(g)}</th></tr>` + own.map(row).join("") : "";
}).join("");
const mname = m => MODELS[m] || m;
const rname = r => RULES[r] || r;

const {meta, records} = load("index");
const byId = new Map(records.map(r => [r.id, r]));
const S = {model: "", id: null, later: false, limit: 200, filtered: [],
  show: {range: true, zones: true, profile: true, patterns: true, heat: true}, off: new Set()};

/* ---------------------------------------------------------------- header and filters */
$("meta").textContent = `Records dated ${meta.first || "n/a"} to ${meta.last || "n/a"} · development data ` +
  `(plan period ${meta.dev[0]} to ${meta.dev[1]}) · plan ${meta.plan} · local use only`;
$("madeup").hidden = !meta.made_up;
const models = [...new Set(records.flatMap(r => Object.keys(r.rank).concat(r.exit_up === null ? [] : ["engine"])))];
models.sort((a, b) => Object.keys(MODELS).indexOf(a) - Object.keys(MODELS).indexOf(b));
S.model = models[0] || "";
$("f-model").innerHTML = models.map(m => `<option value="${esc(m)}">${esc(mname(m))}</option>`).join("");
$("f-pattern").innerHTML = `<option value="">any</option>` + [...new Set(records.flatMap(r => r.patterns))].sort()
  .map(p => `<option value="${esc(p)}">${esc(rname(p))}</option>`).join("");

const score = r => S.model === "engine" ? r.exit_up : r.rank[S.model];

function filter() {
  const why = $("f-why").value, pat = $("f-pattern").value, stock = $("f-stock").value.trim().toLowerCase(),
    from = $("f-from").value, to = $("f-to").value, sort = $("f-sort").value;
  const reason = w => !why || (why === "sample" ? w === "sample" : why === "signal" ? w.startsWith("signal ")
    : w === `${S.model} ${why}`);
  const got = records.filter(r => r.why.some(reason) && (!pat || r.patterns.includes(pat))
    && r.stock.toLowerCase().includes(stock) && (!from || r.day >= from) && (!to || r.day <= to));
  if (sort !== "day") {
    const sign = sort === "high" ? -1 : 1;
    got.sort((a, b) => !num(score(a)) - !num(score(b)) || sign * (score(a) - score(b)));
  }
  S.filtered = got;
}

function drawList() {
  const rows = S.filtered.slice(0, S.limit).map(r => {
    const v = score(r), label = S.model === "engine" ? (num(v) ? "up " + pct(v, 0) : "") : (num(v) ? "rank " + fix(v) : "");
    return `<button data-id="${esc(r.id)}" class="${r.id === S.id ? "on" : ""}"><b>${esc(r.stock)} <span class="sec mono">${esc(r.day)}</span></b>` +
      `<span class="mono sec">${label}</span><span class="why">${esc(r.why.map(whyText).join(", "))}</span></button>`;
  });
  if (S.filtered.length > S.limit) rows.push(`<button id="more">show more</button>`);
  $("list").innerHTML = rows.join("");
  $("count").textContent = `${S.filtered.length} of ${records.length} records`;
}
function whyText(w) {
  if (w === "sample") return "sample";
  if (w.startsWith("signal ")) return "signal: " + rname(w.slice(7));
  const k = w.lastIndexOf(" ");
  return (w.slice(k + 1) === "top" ? "highest: " : "lowest: ") + mname(w.slice(0, k));
}
function refresh() { S.limit = 200; filter(); drawList(); }

/* ---------------------------------------------------------------- svg helpers */
const line = (x1, y1, x2, y2, stroke, extra = "") => `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${stroke}" ${extra}/>`;
const rect = (x, y, w, h, fill, extra = "") => `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${Math.max(0, w).toFixed(1)}" height="${Math.max(0, h).toFixed(1)}" fill="${fill}" ${extra}/>`;
const text = (x, y, s, extra = "") => `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" ${extra}>${esc(s)}</text>`;
const svg = (w, h, body, label) => `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(label)}">${body}</svg>`;
const extent = values => { const v = values.filter(num); return v.length ? [Math.min(...v), Math.max(...v)] : [0.99, 1.01]; };
function scale(lo, hi, top, bottom) { const pad = (hi - lo) * 0.05 || 0.01; lo -= pad; hi += pad; return v => bottom - (v - lo) / (hi - lo) * (bottom - top); }
function ticks(lo, hi) {
  const span = (hi - lo) || 0.01, step = [0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1].find(s => span / s <= 6) || 2;
  const out = [];
  for (let v = Math.ceil((lo - 1) / step) * step; v <= hi - 1 + 1e-9; v += step) out.push(1 + v);
  return out;
}
const heatColor = v => v >= 0 ? "#58d39b" : "#ff7b72";
function heat(values, x, width, y, h, title) {
  return values.map((v, k) => num(v) ? rect(x(k), y, width, h, heatColor(v), `fill-opacity="${Math.min(1, Math.abs(v)).toFixed(2)}"`)
    .replace("/>", `><title>${esc(title(k))}: ${fix(v)}</title></rect>`) : "").join("");
}

/* ---------------------------------------------------------------- daily chart */
const anchorPrice = {"left rim": "high", "right rim": "high", "top": "high", "first high": "high", "second high": "high", "neck": "high",
  "bottom": "low", "foot": "low", "flag low": "low", "first low": "low", "second low": "low", "start": "high", "signal": "close", "covered day": "close",
  "third low": "low", "third high": "high", "neck low": "low", "second neck": "high", "second neck low": "low",
  "left shoulder low": "low", "head low": "low", "right shoulder low": "low", "left shoulder high": "high", "head high": "high",
  "right shoulder high": "high", "upper start": "high", "upper end": "high", "lower start": "low", "lower end": "low",
  "pole start": "high", "flag high": "high", "gap day": "low", "day before": "high"};
/* shapes between two lines are drawn as two lines, the others as one path through their points */
const strokes = points => points.some(a => a.name === "upper start")
  ? ["upper", "lower"].map(w => points.filter(a => a.name.startsWith(w))) : [points];
const patternKey = p => `${p.rule}|${p.day}`;

function mainChart(r, after, width) {
  const d = r.daily, n = d.close.length, extra = after ? after.dates.length : 0, slots = n + (after ? Math.max(extra, 1) : 0);
  const left = 4, axis = 52, gutter = S.show.profile ? 84 : 8, plot = width - left - axis - gutter;
  const step = plot / slots, body = Math.max(1, step * 0.65);
  // the profile sits in its own column between the bars and the price axis, never over later bars
  const x = k => left + k * step + step / 2;
  const PT = 26, PB = 380, VT = 392, VB = 452, HT = 468, H = S.show.heat ? 500 : 472;
  const values = [...d.high, ...d.low, ...(after ? [...after.high, ...after.low] : [])];
  if (S.show.range && r.range) values.push(r.range.top, r.range.bottom);
  const [lo, hi] = extent(values), y = scale(lo, hi, PT, PB);
  const at = new Map(d.dates.map((date, k) => [date, k]));
  const cut = left + n * step;
  let g = "";
  for (const v of ticks(lo, hi)) g += line(left, y(v), left + plot + gutter, y(v), "#262626") + text(width - axis + 6, y(v) + 4, signed(v - 1, 0));
  if (after) g += rect(cut, 14, left + plot - cut, H - 30, "#9db2ff", 'fill-opacity="0.06"');

  if (S.show.range && r.range && num(r.range.top) && num(r.range.bottom)) {
    const len = r.range.in_range ? r.range.length : 10, a = left + Math.max(0, n - len) * step;
    g += rect(a, y(r.range.top), cut - a, y(r.range.bottom) - y(r.range.top), "#f4f4f4", `fill-opacity="${r.range.in_range ? 0.09 : 0.04}" stroke="#a8a8a8" stroke-dasharray="${r.range.in_range ? "none" : "3 3"}"`);
    g += text(a + 4, y(r.range.top) - 4, r.range.in_range ? `range, ${r.range.length} sessions` : "not in a range: band of the last 10 closes");
    if (after) for (const v of [r.range.top, r.range.bottom]) g += line(cut, y(v), left + plot, y(v), "#a8a8a8", 'stroke-dasharray="4 4"');
  }
  if (S.show.zones) for (const z of r.zones || []) {
    if (z.high < lo || z.low > hi) continue;
    const c = z.side === "resistance" ? "#ff7b72" : "#58d39b", a = left + Math.max(0, n - 60) * step;
    g += rect(a, y(z.high), cut - a, Math.max(2, y(z.low) - y(z.high)), c, 'fill-opacity="0.2"') + line(a, y(z.side === "resistance" ? z.high : z.low), cut, y(z.side === "resistance" ? z.high : z.low), c, 'stroke-opacity="0.7"');
    g += text(a + 4, y(z.side === "resistance" ? z.high : z.low) + (z.side === "resistance" ? -3 : 11), z.side);
  }

  const vmax = Math.max(1, ...d.volume.filter(num), ...(after ? after.volume.filter(num) : []));
  for (let k = 0; k < n; k++) {
    if (![d.open[k], d.high[k], d.low[k], d.close[k]].every(num)) continue;
    const up = d.close[k] >= d.open[k], c = up ? "#58d39b" : "#ff7b72";
    g += line(x(k), y(d.high[k]), x(k), y(d.low[k]), c);
    g += rect(x(k) - body / 2, y(Math.max(d.open[k], d.close[k])), body, Math.max(1, Math.abs(y(d.open[k]) - y(d.close[k]))), c)
      .replace("/>", `><title>${esc(d.dates[k])}  O ${signed(d.open[k] - 1)}  H ${signed(d.high[k] - 1)}  L ${signed(d.low[k] - 1)}  C ${signed(d.close[k] - 1)}  volume ${fix(d.volume[k])}x</title></rect>`);
    if (num(d.volume[k])) g += rect(x(k) - body / 2, VB - d.volume[k] / vmax * (VB - VT), body, d.volume[k] / vmax * (VB - VT), c, 'fill-opacity="0.55"');
  }
  g += text(width - axis + 6, VT + 10, `${fix(vmax, 1)}x`) + text(width - axis + 6, VB, "vol");
  g += line(left, VB - 1 / vmax * (VB - VT), cut, VB - 1 / vmax * (VB - VT), "#6a6a6a", 'stroke-dasharray="2 3"');

  if (after) for (let k = 0; k < extra; k++) {
    const h = after.high[k], l = after.low[k], c = after.close[k], o = after.open[k], v = after.volume[k];
    if (![o, h, l, c].every(num)) continue;
    const color = c >= o ? "#7fa695" : "#b08a86";
    g += line(x(n + k), y(h), x(n + k), y(l), color);
    g += rect(x(n + k) - body / 2, y(Math.max(o, c)), body, Math.max(1, Math.abs(y(o) - y(c))), color)
      .replace("/>", `><title>${esc(after.dates[k])}  O ${signed(o - 1)}  H ${signed(h - 1)}  L ${signed(l - 1)}  C ${signed(c - 1)}  volume ${fix(v)}x</title></rect>`);
    if (num(v)) g += rect(x(n + k) - body / 2, VB - v / vmax * (VB - VT), body, v / vmax * (VB - VT), color, 'fill-opacity="0.55" class="after-volume"');
  }

  if (S.show.profile && r.profile && num(r.profile.bucket_width)) {
    const w = r.profile.bucket_width, share = r.profile.share, most = Math.max(...share.filter(num), 1e-9), x0 = left + plot + 4;
    share.forEach((v, k) => {
      const a = Math.exp((k - 12) * w), b = Math.exp((k - 11) * w);
      if (!num(v) || b < lo || a > hi) return;
      g += rect(x0, y(b) + 0.5, v / most * (gutter - 10), y(a) - y(b) - 1, "#9db2ff", 'fill-opacity="0.45"').replace("/>", `><title>volume by price: ${pct(v)} of 20 sessions, ${signed(a - 1)} to ${signed(b - 1)}</title></rect>`);
    });
    g += text(x0, VT + 30, "volume") + text(x0, VT + 43, "by price");
  }

  if (S.show.patterns) {
    let stack = 0;
    const named = new Set(), taken = [];        // one label per name and bar; labels move apart
    for (const p of r.patterns || []) {
      if (S.off.has(patternKey(p))) continue;
      const points = Object.entries(p.anchors).map(([name, date]) => ({name, k: at.get(date)})).filter(a => a.k !== undefined)
        .map(a => ({...a, v: d[anchorPrice[a.name] || "close"][a.k]})).filter(a => num(a.v)).sort((a, b) => a.k - b.k);
      if (!points.length) continue;
      const color = colorOf(p.rule);
      if (points.length > 1) for (const part of strokes(points))
        g += `<polyline fill="none" stroke="${color}" stroke-width="1.5" points="${part.map(a => `${x(a.k).toFixed(1)},${y(a.v).toFixed(1)}`).join(" ")}"/>`;
      for (const a of points) {
        g += `<circle cx="${x(a.k).toFixed(1)}" cy="${y(a.v).toFixed(1)}" r="3" fill="${color}"><title>${esc(rname(p.rule))}: ${esc(a.name)}</title></circle>`;
        if (a.name !== "signal" && !/^(upper|lower) /.test(a.name) && points.length > 1 && !named.has(a.name + a.k) && named.add(a.name + a.k)) {
          const below = anchorPrice[a.name] === "low", lx = x(a.k), half = a.name.length * 3.4 + 2;
          let ly = y(a.v) + (below ? 15 : -8);
          while (taken.some(([tx, ty, th]) => Math.abs(tx - lx) < th + half && Math.abs(ty - ly) < 11)) ly += below ? 12 : -12;
          taken.push([lx, ly, half]);
          g += text(lx, ly, a.name, 'class="p" text-anchor="middle"');
        }
      }
      const sig = points.find(a => a.name === "signal") || points[points.length - 1];
      const ty = PT + 8 + (stack++ % 8) * 13;
      g += line(x(sig.k), ty + 3, x(sig.k), y(sig.v) - 4, color, 'stroke-opacity="0.35" stroke-dasharray="2 3"');
      g += text(x(sig.k) - 3, ty, `${rname(p.rule)} ${p.day.slice(5)}`, 'class="p" text-anchor="end"');
    }
  }

  if (S.show.heat) {
    const v = (r.importance && r.importance[S.model] || {}).daily;
    if (v) {
      const first = n - v.length;
      g += heat(v, k => x(first + k) - step / 2, Math.max(1, step - 0.5), HT, 18, k => `importance ${d.dates[first + k] || ""}`);
      g += rect(x(first) - step / 2, HT, v.length * step, 18, "none", 'stroke="#333"');
      g += text(x(first) - step / 2, HT + 30, `weight of each bar, ${mname(S.model)} (last ${v.length} sessions)`);
    } else g += text(left, HT + 13, `${mname(S.model)} has no daily-bar importance for this record` +
      ((r.importance && r.importance[S.model] || {}).half_hours ? ": see the half-hour chart" : ""));
  }

  g += line(cut, 14, cut, H - 16, "#f4f4f4", 'stroke-width="1.5"');
  g += text(cut - 6, 11, `the engine sees up to here · day t = ${r.day}`, 'class="t" text-anchor="end"');
  if (after) g += text(cut + 6, 11, width > 700 ? "after day t: unknown to it" : "after t");
  for (let k = 0; k < n - 8; k += Math.ceil(n / 6)) g += text(x(k), VB + 12, d.dates[k], 'text-anchor="middle" dx="32"');
  return svg(width, H, g, `Daily chart of ${r.stock} to ${r.day}`);
}

function halfChart(r, width) {
  const h = r.half_hours;
  if (!h) return `<p class="sec">No half-hour bars in this record.</p>`;
  const flat = k => h[k].flat(), hi_ = flat("high"), lo_ = flat("low"), c = flat("close"), v = flat("volume");
  const n = c.length, per = h.close[0].length, axis = 52, plot = width - axis - 4, step = plot / n;
  const x = k => 4 + k * step + step / 2;
  const [lo, hi] = extent([...hi_, ...lo_]), y = scale(lo, hi, 8, 180), vmax = Math.max(1, ...v.filter(num));
  const imp = (r.importance && r.importance[S.model] || {}).half_hours;
  let g = "";
  for (const t of ticks(lo, hi)) g += line(4, y(t), 4 + plot, y(t), "#262626") + text(width - axis + 6, y(t) + 4, signed(t - 1, 0));
  for (let s = 0; s < h.dates.length; s++) {
    g += line(4 + s * per * step, 4, 4 + s * per * step, 232, "#333");
    g += text(4 + (s + 0.5) * per * step, 264, h.dates[s].slice(5), 'text-anchor="middle"');
    if (h.close[s].every(a => !num(a))) g += text(4 + (s + 0.5) * per * step, 90, "no data", 'text-anchor="middle"');
  }
  for (let k = 0; k < n; k++) {
    if (!num(c[k])) continue;
    g += line(x(k), y(hi_[k]), x(k), y(lo_[k]), "#a8a8a8") + line(x(k) - step * 0.3, y(c[k]), x(k) + step * 0.4, y(c[k]), "#f4f4f4", 'stroke-width="1.5"');
    if (num(v[k])) g += rect(x(k) - step * 0.35, 228 - v[k] / vmax * 40, step * 0.7, v[k] / vmax * 40, "#6a6a6a");
  }
  if (S.show.heat && imp) g += heat(imp.flat(), k => x(k) - step / 2, Math.max(1, step - 0.3), 234, 14, k => `importance ${h.dates[Math.floor(k / per)]}, half-hour ${k % per + 1}`);
  else g += text(4, 245, imp ? "" : `${mname(S.model)} has no half-hour importance here`);
  g += line(4 + plot, 4, 4 + plot, 250, "#f4f4f4", 'stroke-width="1.5"');
  return svg(width, 270, g, "Half-hour bars of the last 10 sessions");
}

function heatLegend() {
  const way = S.model === "engine" ? ["towards “the range breaks upward” (rather than downward)", "towards “downward”"]
    : ["its 5-session forecast up", "its 5-session forecast down"];
  return `<p class="legend"><b>Heat strip.</b> How much the values of each bar moved the output of the selected model, ${esc(mname(S.model))} (gradient times input).
    <i style="background:var(--up)"></i>pushed ${way[0]} <i style="background:var(--down)"></i>pushed ${way[1]}. Stronger colour, more weight; the heaviest bar of the record is 1.
    It shows what moved the model, not why the price moved, and it does not say the model is right.</p>`;
}

/* ---------------------------------------------------------------- numbers */
function engineTable(r) {
  const e = r.engine;
  if (!e) return `<p class="sec">No engine output for this record.</p>`;
  const place = v => num(v) ? Math.min(1, Math.max(0, v / Math.sqrt(12) + 0.5)) : null;
  const row = (name, value, note) => `<tr><td>${name}</td><td class="n">${value}</td><td class="sec">${note}</td></tr>`;
  const inr = r.range && r.range.in_range;
  return `<div class="scroll"><table><tr><th>Output</th><th>Value</th><th>Meaning</th></tr>` +
    row("Exit upward", pct(e.exit.up, 0), `Estimated probability that the first close outside the band within 21 sessions is above it.${inr ? "" : " This stock is in no range: the figure rests on the 10-close band and the test does not read it."}`) +
    row("Exit downward", pct(e.exit.down, 0), "The same, below the band.") +
    row("No exit", pct(e.exit.none, 0), "No close outside the band in 21 sessions.") +
    Object.entries(e.moves || {}).map(([k, v]) => row(`Expected size, ${k.slice(5)} sessions after the exit`, fix(place(v)), "Predicted place of the move after the exit among the day’s stocks: 0 lowest, 0.5 middle, 1 highest. A rank, not a percent return.")).join("") +
    Object.entries(e.returns || {}).map(([k, v]) => row(`Return, next ${k.slice(7)} sessions`, fix(place(v)), "Predicted place of the return among the day’s stocks, same scale.")).join("") +
    `</table></div><h2 style="margin-top:14px">Forming patterns<span>probability that the rule signals soon after t</span></h2><div class="scroll"><table><tr><th>Pattern</th><th>within 10 sessions</th><th>within 21</th></tr>` +
    grouped(e.formation || {}, ([k, v]) => `<tr><td>${esc(rname(k))}</td><td class="n">${pct(v["10"])}</td><td class="n">${pct(v["21"])}</td></tr>`, 3) +
    `</table></div>${inr ? `<p class="legend">“A range” is not asked of a stock already in one; its figure has no meaning here.</p>` : ""}`;
}

function forecastTable(r) {
  const rows = Object.entries(r.forecasts || {}).map(([m, v]) => `<tr><td>${m === S.model ? "<b>" + esc(mname(m)) + "</b>" : esc(mname(m))}</td>` +
    ["return_5", "return_10", "return_21"].map(k => `<td class="n">${num(v[k]) ? fix(v[k]) + `<svg width="60" height="4">${rect(0, 0, 60, 4, "#333")}${rect(v[k] * 58, 0, 2, 4, "#9db2ff")}</svg>` : '<span class="sec">not read</span>'}</td>`).join("") + "</tr>");
  return `<div class="scroll"><table><tr><th>Model</th><th>5 sessions</th><th>10</th><th>21</th></tr>${rows.join("")}</table></div>
    <p class="legend">Each figure is this stock’s rank among all stocks of the day by that model’s forecast of the return: 0 lowest, 0.5 middle, 1 highest.</p>`;
}

function buildUp(r) {
  const b = r.build_up;
  if (!b) return `<p class="sec">No build-up in this record.</p>`;
  const signals = new Set((r.patterns || []).map(patternKey));
  const one = (key, name, values) => {
    const known = values.filter(num);
    if (!known.length) return `<div class="mini"><p><span>${esc(name)}</span></p><p class="sec">no fit in force</p></div>`;
    const w = 180, h = 54, top = Math.max(0.02, ...known), x = k => 3 + k * (w - 6) / Math.max(1, values.length - 1), y = v => h - 3 - v / top * (h - 8);
    let path = "", pen = false, dots = "";
    values.forEach((v, k) => {
      if (!num(v)) { pen = false; return; }
      path += `${pen ? "L" : "M"}${x(k).toFixed(1)} ${y(v).toFixed(1)} `; pen = true;
      dots += `<circle cx="${x(k).toFixed(1)}" cy="${y(v).toFixed(1)}" r="5" fill="transparent"><title>${esc(b.dates[k])}: ${pct(v)}</title></circle>`;
      if (signals.has(`${key}|${b.dates[k]}`)) dots += `<circle cx="${x(k).toFixed(1)}" cy="${y(v).toFixed(1)}" r="3" fill="#f4f4f4"><title>the rule signalled on ${esc(b.dates[k])}</title></circle>`;
    });
    return `<div class="mini"><p><span>${esc(name)}</span><span class="mono">${pct(values[values.length - 1])}</span></p>` +
      svg(w, h, line(3, h - 3, w - 3, h - 3, "#333") + `<path d="${path}" fill="none" stroke="#9db2ff" stroke-width="1.5"/>` + dots, `${name} over 20 days`) +
      `<p class="sec small"><span>t-${values.length - 1}</span><span>top of scale ${pct(top, 0)}</span><span>t</span></p></div>`;
  };
  return `<div class="small-multiples">${one("exit_up", "exit upward", b.exit_up)}</div>${Object.keys(GROUPS).map(g => {
      const own = Object.entries(b.formation).filter(([k]) => groupOf(k) === g);
      return own.length ? `<p class="small" style="margin:12px 0 6px"><i class="dot" style="background:${COLORS[g]}"></i>${esc(g)}</p><div class="small-multiples">${own.map(([k, v]) => one(k, rname(k), v)).join("")}</div>` : "";
    }).join("")}
    <p class="legend">Probability, as forecast on each of the 21 days ending at t, that the rule signals within 10 sessions of that day (exit upward: of the band of that day). White dot: the rule did signal that day. Each chart has its own scale; rare patterns have small figures.</p>`;
}

function thumbnail(id) {
  const o = load("r-" + id), bars = o ? o.daily : load("t-" + id), meta_ = byId.get(id), now = byId.get(S.id);
  const cut = id.indexOf("_"), date = `${id.slice(0, 4)}-${id.slice(4, 6)}-${id.slice(6, cut)}`, stock = id.slice(cut + 1);
  const when = date > now.day ? ' <span class="tag">later date</span>' : "";
  const head = `<p><span><b>${esc(meta_ ? meta_.stock : stock)}</b> <span class="mono sec">${date}</span></span>${when}</p>`;
  if (!bars) return `<div class="mini">${head}<p class="sec small">Its bars are not in the page.</p></div>`;
  // candles of the 60 sessions to the neighbour's own day, volume below; the scale is the picture's own
  const cutOff = k => bars[k].slice(-60), op = cutOff("open"), h = cutOff("high"), l = cutOff("low"), c = cutOff("close"), v = cutOff("volume");
  const [lo, hi] = extent([...h, ...l]), y = scale(lo, hi, 2, 62), step = 176 / c.length, most = Math.max(...v.filter(num), 1e-9);
  let g = "";
  c.forEach((q, k) => {
    if (![op[k], h[k], l[k], q].every(num)) return;
    const x = 2 + (k + 0.5) * step, color = q >= op[k] ? "#58d39b" : "#ff7b72";
    g += line(x, y(h[k]), x, y(l[k]), color, 'stroke-width="0.7"') + rect(x - step * 0.35, y(Math.max(op[k], q)), step * 0.7, Math.max(0.7, Math.abs(y(op[k]) - y(q))), color);
    if (num(v[k])) g += rect(x - step * 0.35, 82 - v[k] / most * 16, step * 0.7, v[k] / most * 16, "#6a6a6a");
  });
  const picture = svg(180, 84, g, "daily bars of the neighbour, 60 sessions to its day");
  return o ? `<button class="mini" data-go="${esc(id)}">${head}${picture}</button>` : `<div class="mini thumb">${head}${picture}</div>`;
}

function laterBox(r, after) {
  if (!after) return `<div class="card later"><h2>What happened next</h2><p class="sec">The record file for later days is missing.</p></div>`;
  const e = after.exit || {}, kind = {up: "upward", down: "downward", none: "no exit in 21 sessions"}[e.kind];
  const n = after.dates.length, last = [...after.close].reverse().find(num);
  const formation = (r.engine || {}).formation || {};
  return `<div class="card later"><h2>What happened after day t<span>the engine knew none of this</span></h2>
    <p><b>Exit from the band:</b> ${kind ? esc(kind) : "unknown (fewer than 21 sessions follow)"}${e.day ? ` on ${esc(e.day)}` : ""}.
    ${r.range && r.range.in_range ? "" : "(Band of the last 10 closes: the stock was in no range.)"}
    ${after.range_ends ? `<b>The range ended</b> on ${esc(after.range_ends)}.` : ""}
    Close after ${n} sessions: <span class="mono ${last >= 1 ? "up" : "down"}">${num(last) ? signed(last - 1) : "n/a"}</span> from the close of t.</p>
    <div class="two" style="margin-top:8px"><div class="scroll"><table><tr><th>Held, bought at the close of t+1</th><th>return</th><th>against its liquidity third (e1)</th></tr>` +
    Object.entries(after.outcome || {}).map(([h, o]) => `<tr><td>${esc(h)} sessions</td><td class="n">${signed(o.f, 2)}</td><td class="n">${signed(o.e1, 2)}</td></tr>`).join("") +
    `</table></div><div class="scroll"><table><tr><th>Pattern</th><th>forecast at t (10 sessions)</th><th>next signal within 21</th></tr>` +
    grouped(after.completed || {}, ([k, v]) => `<tr><td>${esc(rname(k))}</td><td class="n">${pct((formation[k] || {})["10"])}</td><td class="n">${v ? esc(v) : `<span class="sec">${k === "in_range" && r.range && r.range.in_range ? "already in one" : "none"}</span>`}</td></tr>`, 3) +
    `</table></div></div></div>`;
}

/* ---------------------------------------------------------------- record page */
let current = null, afterData = null;

function chips(r) {
  const layers = {range: "range band", zones: "support / resistance", profile: "volume by price", patterns: "patterns", heat: "importance"};
  let out = `<div class="chips">` + Object.entries(layers).map(([k, v]) => `<button class="chip ${S.show[k] ? "on" : ""}" data-layer="${k}">${v}</button>`).join("") + `</div>`;
  if ((r.patterns || []).length) {
    const at = new Set(r.daily.dates);
    out += `<div class="chips"><span class="sec small">Rules that fired in the last 21 sessions (those without a direction start switched off):</span>` + r.patterns.map(p => {
      const outside = Object.values(p.anchors).some(d => !at.has(d));
      return `<button class="chip ${S.off.has(patternKey(p)) ? "" : "on"}" data-pattern="${esc(patternKey(p))}" title="${esc(Object.entries(p.anchors).map(a => a.join(" ")).join(", "))}">${dot(p.rule)}${esc(rname(p.rule))} · ${esc(p.day)}${outside ? " (an anchor lies before the chart)" : ""}</button>`;
    }).join("") + `</div>`;
  } else out += `<p class="sec small">No rule fired in the last 21 sessions.</p>`;
  return out;
}

function drawCharts() {
  const r = current, width = Math.max(320, $("main-chart").clientWidth || 900);
  $("chips").innerHTML = chips(r);
  $("main-chart").innerHTML = mainChart(r, S.later ? afterData : null, width);
  $("half-chart").innerHTML = halfChart(r, width);
  $("heat-legend").innerHTML = heatLegend();
}

function drawRecord() {
  const r = current;
  if (!r) { $("detail").innerHTML = `<div class="card sec">No record matches.</div>`; return; }
  $("detail").innerHTML = `
  <div class="card">
    <div class="title"><b>${esc(r.stock)}</b><span class="mono">${esc(r.day)}</span>${r.why.map(w => `<span class="tag">${esc(whyText(w))}</span>`).join("")}</div>
    <div id="chips"></div><div id="main-chart"></div>
    <p class="legend">Prices are in percent from the close of day t; volume is in multiples of the 60-session mean. Candles: green closed above the open, red below.</p>
    <div id="heat-legend"></div>
  </div>
  <button class="reveal" id="reveal">${S.later ? "hide what happened next" : "show what happened next"}</button>
  <div id="later-box">${S.later ? laterBox(r, afterData) : ""}</div>
  <div class="card"><h2>Half-hour bars<span>last 10 sessions to t, high, low, close and volume</span></h2><div id="half-chart"></div></div>
  <div class="two">
    <div class="card"><h2>What the engine says<span>at the close of t</span></h2>${engineTable(r)}</div>
    <div class="card"><h2>Each model’s forecast<span>side by side</span></h2>${forecastTable(r)}</div>
  </div>
  <div class="card"><h2>How the probability built up<span>the 20 days before t, and t</span></h2>${buildUp(r)}</div>
  <div class="card"><h2>Similar charts<span>nearest in the engine’s inner numbers</span></h2>
    <p class="legend" style="margin:0 0 8px">Neighbours may come from later dates than t. They are shown for description only and are not a forecast. One that is itself a record opens on a click.</p>
    <div class="small-multiples">${(r.neighbours || []).map(thumbnail).join("") || '<p class="sec">none in this record</p>'}</div></div>`;
  drawCharts();
}

function select(id, later = false) {
  if (!byId.has(id)) return;
  S.id = id; S.later = false; S.off = new Set();
  current = load("r-" + id); afterData = null;
  for (const p of current.patterns || []) if (groupOf(p.rule) === "no direction") S.off.add(patternKey(p));
  if (later) reveal();
  drawList(); drawRecord();
}
/* the only place that reads what happened after day t */
function reveal() { S.later = true; afterData = load("l-" + S.id); }

/* ---------------------------------------------------------------- clusters */
function clusterShape(c) {
  const w = 320, n = c.close.length, x = k => 4 + k * (w - 44) / Math.max(1, n - 1);
  const half = k => (c.range[k] || 0) / 2;
  const [lo, hi] = extent(c.close.flatMap((v, k) => num(v) ? [v - half(k), v + half(k)] : []));
  const y = scale(lo, hi, 6, 100), vmax = Math.max(...c.volume.filter(num), 1);
  let g = line(4, y(0), w - 40, y(0), "#333", 'stroke-dasharray="3 3"') + text(w - 36, y(0) + 4, "t");
  g += text(w - 36, 12, fix(hi, 1)) + text(w - 36, 100, fix(lo, 1));
  c.close.forEach((v, k) => {
    if (num(v)) g += line(x(k), y(v - half(k)), x(k), y(v + half(k)), "#6a6a6a", 'stroke-width="1.5"');
    if (num(c.volume[k])) g += rect(x(k) - 1.5, 140 - c.volume[k] / vmax * 32, 3, c.volume[k] / vmax * 32, "#6a6a6a");
  });
  g += `<polyline fill="none" stroke="#f4f4f4" stroke-width="1.5" points="${c.close.map((v, k) => num(v) ? `${x(k).toFixed(1)},${y(v).toFixed(1)}` : "").join(" ")}"/>`;
  return svg(w, 144, g, "Average window shape of the cluster");
}
function drawClusters() {
  const data = load("clusters"), box = $("view-clusters");
  if (!data) { box.innerHTML = `<div class="card sec">No clusters.json was found when the page was built. Build again with --clusters.</div>`; return; }
  box.innerHTML = `<div class="card"><h2>What the engine tells apart</h2><p class="legend">A description without verdicts. The test windows are grouped by the engine’s inner numbers; the groups were formed on the same windows whose outcomes are shown, and nothing here is tested.
    Shape: average close against the close of t (in median daily ranges), grey bar the average daily range, volume below against the window’s mean, ${data.clusters.length ? data.clusters[0].close.length : 60} sessions. Outcomes: mean return against a random stock of the same liquidity third (e1), with an interval from a month-block bootstrap (mean ± 1.96 standard errors).</p></div>
    <div class="clusters">${data.clusters.map(c => `<div class="card"><h2>Cluster ${c.cluster + 1}<span>${pct(c.share)} of ${c.n !== undefined ? "windows (" + c.n.toLocaleString("en-US") + ")" : "windows"} · ${pct(c.in_range, 0)} in a range</span></h2>
      ${clusterShape(c)}
      <table><tr><th>After</th><th>e1, mean</th><th>interval</th><th>weeks</th></tr>${[5, 10, 21].map(h => { const o = c["e1_" + h] || {}; return `<tr><td>${h} sessions</td><td class="n">${signed(o.mean, 2)}</td><td class="n">${signed(o.low, 2)} to ${signed(o.high, 2)}</td><td class="n">${num(o.weeks) ? o.weeks : "n/a"}</td></tr>`; }).join("")}</table>
      <p class="small" style="margin-top:8px">Range exits (stocks in a range): up ${pct((c.exits || {}).up, 0)}, down ${pct((c.exits || {}).down, 0)}, none ${pct((c.exits || {}).none, 0)}</p>
      <p class="small sec">Rule signal in the last 5 sessions: ${Object.entries(c.patterns || {}).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${esc(rname(k))} ${pct(v)}`).join(", ")}</p></div>`).join("")}</div>`;
}

/* ---------------------------------------------------------------- events */
let drawn = false;
function tab(name) {
  for (const t of ["charts", "clusters"]) { $("view-" + t).hidden = t !== name; $("tab-" + t).classList.toggle("on", t === name); }
  if (name === "clusters" && !drawn) { drawClusters(); drawn = true; }
  if (name === "charts" && current) drawCharts();
}
$("tab-charts").onclick = () => tab("charts");
$("tab-clusters").onclick = () => tab("clusters");
for (const id of ["f-why", "f-pattern", "f-from", "f-to", "f-sort"]) $(id).onchange = refresh;
$("f-stock").oninput = refresh;
$("f-model").onchange = e => { S.model = e.target.value; refresh(); if (current) drawRecord(); };
$("list").onclick = e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.id === "more") { S.limit += 200; drawList(); return; }
  const top = $("list").scrollTop;
  select(b.dataset.id);
  $("list").scrollTop = top;
};
$("detail").onclick = e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.id === "reveal") {
    if (S.later) { S.later = false; afterData = null; } else reveal();
    b.textContent = S.later ? "hide what happened next" : "show what happened next";
    $("later-box").innerHTML = S.later ? laterBox(current, afterData) : "";
    drawCharts();
  } else if (b.dataset.layer) { S.show[b.dataset.layer] = !S.show[b.dataset.layer]; drawCharts(); }
  else if (b.dataset.pattern) { const k = b.dataset.pattern; if (!S.off.delete(k)) S.off.add(k); drawCharts(); }
  else if (b.dataset.go) { select(b.dataset.go); window.scrollTo(0, 0); }
};
document.addEventListener("keydown", e => {
  if (!["j", "k"].includes(e.key) || /INPUT|SELECT/.test(e.target.tagName)) return;
  const k = S.filtered.findIndex(r => r.id === S.id) + (e.key === "j" ? 1 : -1);
  if (S.filtered[k]) select(S.filtered[k].id);
});
let timer;
window.addEventListener("resize", () => { clearTimeout(timer); timer = setTimeout(() => current && !$("view-charts").hidden && drawCharts(), 150); });

/* address: #<id>, #<id>/later, #apart (second tab; no element has these names) */
filter();
const [want, what] = decodeURIComponent(location.hash.slice(1)).split("/");
if (byId.has(want)) select(want, what === "later");
else if (S.filtered.length) select(S.filtered[0].id);
else { drawList(); drawRecord(); }
if (want === "apart") tab("clusters");
})();
