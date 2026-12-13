// Shared helpers: data loading, number formatting, small HTML components.
import { cssVar } from "./charts.js";

export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const cache = {};
export const getJSON = async (p) => (cache[p] ??= fetch(p, { cache: "no-cache" }).then((r) => {
  if (!r.ok) throw new Error(`${p}: ${r.status}`);
  return r.json();
}));

export const pct = (v, d = 1) => (v == null ? "–" : `${(v * 100).toFixed(d)}%`);
export const sgnPct = (v, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v * 100).toFixed(d)}%`);
export const num = (v, d = 2) => (v == null ? "–" : v.toFixed(d));
export const sgn = (v, d = 1) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(d)}`);
export const fix1 = (v) => (Math.abs(v) < 0.05 ? "0.0" : v.toFixed(1));
export const cls = (v) => (v == null || Math.abs(v) < 1e-9 ? "" : v > 0 ? "up" : "down");
export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const price = (v) => (v == null ? "–" : v >= 1000 ? v.toFixed(0) : v >= 10 ? v.toFixed(2) : v.toFixed(3));
export const ordinal = (p) => (p == null ? "–" : `${Math.round(p * 100)}th pct`);

/** Stat tile: label, value, sub line; optional meter (0..1) and badge html. */
export function stat(k, v, s = "", { klass = "", meter = null, meterColor = null, badge = "" } = {}) {
  const m = meter == null ? "" : `<div class="meter"><i style="width:${Math.max(2, Math.min(100, meter * 100))}%;background:${meterColor || cssVar("--accent")}"></i></div>`;
  return `<div class="stat"><div class="k">${k}</div><div class="v ${klass}">${v}${badge}</div>${s ? `<div class="s">${s}</div>` : ""}${m}</div>`;
}

/** Card header with an optional (i) toggle that reveals an explanation. */
let infoId = 0;
export function head(title, { meta = "", info = "", right = "" } = {}) {
  const id = `info-${++infoId}`;
  return `<div class="card-head"><div class="title-row"><h2>${title}</h2>${info ? `<button class="info-btn" data-info="${id}" aria-label="Explain">i</button>` : ""}</div>${right || (meta ? `<span class="meta">${meta}</span>` : "")}</div>${info ? `<div class="info" id="${id}">${info}</div>` : ""}`;
}
export function bindInfo(root = document) {
  $$("[data-info]", root).forEach((b) => (b.onclick = () => {
    b.classList.toggle("on");
    document.getElementById(b.dataset.info)?.classList.toggle("show");
  }));
}

/** Segmented control. items: [[key, label]] */
export function seg(id, items, active, small = false) {
  return `<div class="seg ${small ? "sm" : ""}" id="${id}">${items.map(([k, l]) => `<button data-k="${k}" class="${String(k) === String(active) ? "on" : ""}">${l}</button>`).join("")}</div>`;
}
export function bindSeg(id, onPick) {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    $$("button", el).forEach((x) => x.classList.toggle("on", x === b));
    onPick(b.dataset.k);
  });
}

/** Area sparkline that fills its container width. */
export function spark(values, color, h = 28) {
  const v = values.filter((x) => x != null);
  if (v.length < 2) return "";
  const w = 100;
  const lo = Math.min(...v), hi = Math.max(...v);
  const pts = v.map((p, i) => [(i / (v.length - 1)) * w, h - 2 - ((p - lo) / (hi - lo || 1)) * (h - 4)]);
  const line = pts.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
  const id = `g${Math.random().toString(36).slice(2, 8)}`;
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
    <defs><linearGradient id="${id}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="${color}" stop-opacity=".28"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>
    <polygon points="0,${h} ${line} ${w},${h}" fill="url(#${id})"/>
    <polyline points="${line}" fill="none" stroke="${color}" stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}

// diverging scale around a neutral midpoint (green +, red -)
export function heatStyle(v, scale) {
  if (v == null) return "";
  const a = Math.min(1, Math.abs(v) / scale) * 0.6;
  const rgb = v >= 0 ? cssVar("--div-pos") : cssVar("--div-neg");
  return `background: color-mix(in srgb, rgb(${rgb}) ${(a * 100).toFixed(0)}%, ${cssVar("--div-mid")})`;
}

export function zbar(z, max = 3) {
  if (z == null) return "";
  const w = (Math.min(Math.abs(z), max) / max) * 50;
  return `<span class="zbar"><i style="left:${z >= 0 ? 50 : 50 - w}%;width:${w}%;background:${z >= 0 ? cssVar("--up") : cssVar("--down")}"></i></span>`;
}

export function barList(items, color, fmt) {
  const max = Math.max(...items.map((i) => Math.abs(i.value)), 1e-9);
  const hasNeg = items.some((i) => i.value < 0);
  return `<div class="rows">${items.map((i) => {
    const w = (Math.abs(i.value) / max) * (hasNeg ? 50 : 100);
    const left = hasNeg ? (i.value >= 0 ? 50 : 50 - w) : 0;
    const c = hasNeg && i.value < 0 ? cssVar("--down") : color;
    return `<div class="row" style="grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) 58px;min-height:36px;padding:6px 4px"><div style="min-width:0"><div class="nm-main">${esc(i.label)}</div>${i.sub ? `<div class="sub mono">${esc(i.sub)}</div>` : ""}</div><span class="bartrack"><i style="left:${left}%;width:${w}%;background:${c}"></i></span><span class="r">${fmt(i.value)}</span></div>`;
  }).join("")}</div>`;
}

/** Wrapping filter chips (same binding as seg). */
export function chips(id, items, active) {
  return `<div class="chips" id="${id}">${items.map(([k, l]) => `<button data-k="${k}" class="${String(k) === String(active) ? "on" : ""}">${l}</button>`).join("")}</div>`;
}

/** Plain-word level from a 1-year percentile. */
export function level(p) {
  if (p == null) return ["normal", "–"];
  if (p < 0.2) return ["low", "Low"];
  if (p < 0.8) return ["normal", "Normal"];
  if (p < 0.95) return ["high", "High"];
  return ["extreme", "Extreme"];
}

/** Light haptic tick where the platform supports it (Android); a no-op elsewhere. */
export const haptic = () => { try { navigator.vibrate?.(8); } catch { /* unsupported */ } };

// ------------------------------------------------------------------ time zones
// Everything the user reads is in Berlin time (CET/CEST); data arrives in exchange time.
export const HOME_TZ = "Europe/Berlin";
const fmtCache = {};
const partsFmt = (tz) => (fmtCache[tz] ??= new Intl.DateTimeFormat("en-US", {
  timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit",
  hour: "2-digit", minute: "2-digit", second: "2-digit", weekday: "short",
}));
/** Wall-clock parts of an instant in a time zone. */
export function tzParts(ms, tz) {
  const p = Object.fromEntries(partsFmt(tz).formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
  return { y: +p.year, mo: +p.month, d: +p.day, h: +p.hour, mi: +p.minute, s: +p.second, wd: p.weekday };
}
const offset = (ms, tz) => { const p = tzParts(ms, tz); return Date.UTC(p.y, p.mo - 1, p.d, p.h, p.mi, p.s) - Math.floor(ms / 1000) * 1000; };
/** Instant (ms) of a wall-clock time in a time zone. */
export function zonedToUtc(y, mo, d, h, mi, tz) {
  const guess = Date.UTC(y, mo - 1, d, h, mi);
  return guess - offset(guess - offset(guess, tz), tz);
}
const two = (n) => String(n).padStart(2, "0");
/** "HH:MM" of an instant in Berlin. */
export const homeTime = (ms) => { const p = tzParts(ms, HOME_TZ); return `${two(p.h)}:${two(p.mi)}`; };
/** "CET" or "CEST" for an instant (default now). */
export const homeZone = (ms = Date.now()) =>
  new Intl.DateTimeFormat("en-GB", { timeZone: HOME_TZ, timeZoneName: "short" }).formatToParts(new Date(ms))
    .find((x) => x.type === "timeZoneName")?.value.replace("GMT+1", "CET").replace("GMT+2", "CEST") || "CET";
/** Convert an exchange wall time ("2026-12-11", "15:55") to Berlin "HH:MM". */
export function toHome(date, hhmm, tz = "America/New_York") {
  const [y, mo, d] = date.split("-").map(Number);
  const [h, mi] = hhmm.split(":").map(Number);
  return homeTime(zonedToUtc(y, mo, d, h, mi, tz));
}
/** ISO UTC timestamp -> "HH:MM" Berlin. */
export const isoHome = (iso) => (iso ? homeTime(Date.parse(iso)) : "");
