// Shared helpers: data loading, number formatting, small HTML components.
import { cssVar } from "./charts.js";

export const $ = (s, r = document) => r.querySelector(s);
const cache = {};
export const getJSON = async (p) => (cache[p] ??= fetch(p, { cache: "no-cache" }).then((r) => {
  if (!r.ok) throw new Error(`${p}: ${r.status}`);
  return r.json();
}));

export const pct = (v, d = 1) => (v == null ? "–" : `${(v * 100).toFixed(d)}%`);
export const sgnPct = (v, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : ""}${(v * 100).toFixed(d)}%`);
export const num = (v, d = 2) => (v == null ? "–" : v.toFixed(d));
export const fix1 = (v) => (Math.abs(v) < 0.05 ? "0.0" : v.toFixed(1));
export const cls = (v) => (v == null || v === 0 ? "" : v > 0 ? "up" : "down");
export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const price = (v) => (v == null ? "–" : v >= 1000 ? v.toFixed(0) : v >= 10 ? v.toFixed(2) : v.toFixed(3));

export function kpi(label, value, extra = "", klass = "") {
  return `<div class="kpi"><div class="label">${label}</div><div class="value ${klass}">${value}</div>${extra ? `<div class="delta">${extra}</div>` : ""}</div>`;
}

// diverging blue (+) / red (-) around a neutral midpoint
export function heatStyle(v, scale) {
  if (v == null) return "";
  const a = Math.min(1, Math.abs(v) / scale) * 0.85;
  const rgb = v >= 0 ? cssVar("--div-pos") : cssVar("--div-neg");
  return `background: color-mix(in srgb, rgb(${rgb}) ${(a * 100).toFixed(0)}%, ${cssVar("--div-mid")})`;
}

export function barList(items, color, fmt) {
  const max = Math.max(...items.map((i) => Math.abs(i.value)), 1e-9);
  const hasNeg = items.some((i) => i.value < 0);
  return `<div class="bars">${items.map((i) => {
    const w = (Math.abs(i.value) / max) * (hasNeg ? 50 : 100);
    const left = hasNeg ? (i.value >= 0 ? 50 : 50 - w) : 0;
    const c = hasNeg && i.value < 0 ? cssVar("--down") : color;
    return `<div class="bar-row"><span class="mono">${esc(i.label)}</span><div class="bar-track"><div class="bar-fill" style="left:${left}%;width:${w}%;background:${c}"></div></div><span class="num" style="text-align:right">${fmt(i.value)}</span></div>`;
  }).join("")}</div>`;
}
