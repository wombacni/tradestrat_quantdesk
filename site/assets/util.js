// Shared helpers: data loading, number formatting, small HTML components.
import { cssVar } from "./charts.js";
import { icon } from "./icons.js";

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

/** Figure with a plain label, optional sub line and optional meter (0..1). */
export function stat(k, v, s = "", { klass = "", meter = null, meterColor = null, badge = "" } = {}) {
  const m = meter == null ? "" : `<div class="meter"><i style="width:${Math.max(2, Math.min(100, meter * 100))}%;${meterColor ? `background:${meterColor}` : ""}"></i></div>`;
  return `<div class="stat"><div class="k">${k}</div><div class="v ${klass}">${v}${badge}</div>${s ? `<div class="s">${s}</div>` : ""}${m}</div>`;
}

/** Card header with an optional (i) toggle that reveals an explanation. */
let infoId = 0;
export function head(title, { meta = "", info = "", right = "" } = {}) {
  const id = `info-${++infoId}`;
  return `<div class="card-head"><div class="title-row"><h2>${title}</h2>${info ? `<button class="info-btn" data-info="${id}" aria-label="Explain">i</button>` : ""}</div>${right || (meta ? `<span class="meta">${meta}</span>` : "")}</div>${info ? `<div class="info" id="${id}">${info}</div>` : ""}`;
}
/** Kept so older callers do not break: every trigger is delegated (see initInfo below). */
export function bindInfo() {}

/** Plain text tabs (the selected one on a raised chip). items: [[key, label]] */
export function seg(id, items, active, small = false, extra = "") {
  return `<div class="tabs ${small ? "sm" : ""} ${extra}" id="${id}" role="tablist">${items.map(([k, l]) => `<button role="tab" data-k="${k}" class="${String(k) === String(active) ? "on" : ""}" aria-selected="${String(k) === String(active)}">${l}</button>`).join("")}</div>`;
}
export function bindSeg(id, onPick) {
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-k]");
    if (!b) return;
    $$("button", el).forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b); });
    onPick(b.dataset.k);
  });
}

/** Neutral line sparkline that fills its container width (colour is only for series identity). */
export function spark(values, color = "var(--mute)", h = 28) {
  const v = values.filter((x) => x != null);
  if (v.length < 2) return "";
  const w = 100;
  const lo = Math.min(...v), hi = Math.max(...v);
  const line = v.map((p, i) => `${((i / (v.length - 1)) * w).toFixed(2)},${(h - 2 - ((p - lo) / (hi - lo || 1)) * (h - 4)).toFixed(2)}`).join(" ");
  return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polyline points="${line}" fill="none" stroke="${color}" stroke-width="1.5" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`;
}

// diverging scale around a neutral midpoint (green +, red -), mixed from the theme tokens
export function heatStyle(v, scale) {
  if (v == null) return "";
  const a = Math.min(1, Math.abs(v) / scale) * 0.55;
  return `background: color-mix(in srgb, var(${v >= 0 ? "--up" : "--down"}) ${(a * 100).toFixed(0)}%, var(--raise))`;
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
    return `<div class="row" style="grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) 58px;min-height:44px;padding:6px 0"><div style="min-width:0"><div class="nm-main">${esc(i.label)}</div>${i.sub ? `<div class="sub mono">${esc(i.sub)}</div>` : ""}</div><span class="bartrack"><i style="left:${left}%;width:${w}%;background:${c}"></i></span><span class="r">${fmt(i.value)}</span></div>`;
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


// ------------------------------------------------------------------ small graphics
/** A result (dot) on its 95% range (line) against a zero mark. Shared axis [min, max]. */
export function dotRange({ point, lo, hi }, min, max, big = false) {
  const pos = (v) => Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100));
  const l = lo ?? point, h = hi ?? point;
  return `<span class="iv ${big ? "big" : ""}" style="--zero:${pos(0).toFixed(2)}%"><u style="left:${pos(l).toFixed(2)}%;width:${(pos(h) - pos(l)).toFixed(2)}%"></u><i style="left:${pos(point).toFixed(2)}%"></i></span>`;
}
/** Position gauge: where a reading sits in its past year (p = 0..1); the grey band is the middle half. */
export function gauge(p) {
  const far = p >= 0.95 || p <= 0.05;
  return `<span class="gg" role="img" aria-label="${Math.round(p * 100)}th percentile of the past year"><u></u><i class="${far ? "far" : ""}" style="left:${(Math.max(0, Math.min(1, p)) * 100).toFixed(1)}%"></i></span>`;
}

/** Page head: optional breadcrumb, the headline sentence, a small meta (date) and the page tabs. */
export const pageHead = ({ h1, meta = "", crumb = "", tabs = "", wide = false }) =>
  `<div class="say">${crumb ? `<div class="crumb">${crumb}</div>` : ""}<h1 class="${wide ? "wide" : ""}">${h1}</h1>${meta ? `<div class="meta-line">${meta}</div>` : ""}${tabs}</div>`;
/** "Fri 11 Dec 2026" from an ISO date. */
export const longDate = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).replace(",", "");

// ------------------------------------------------------------------ things that appear later
const mounts = [];
let watcher = null, mountFrame = 0;
function mountRun(m) {
  document.querySelectorAll(m.selector).forEach((el) => {
    if (m.seen.has(el)) return;
    m.seen.add(el);
    try { m.fn(el); } catch (e) { console.warn("onMount", m.selector, e); }
  });
}
function mountFlush() {
  mountFrame = 0;
  mounts.forEach(mountRun);
  fades.forEach((update, el) => (el.isConnected ? update() : fades.delete(el)));
  if (cur && !cur.sheet && cur.anchor && !cur.anchor.isConnected) closeInfo({ focus: false });
}
function startWatch() {
  if (watcher) return;
  watcher = new MutationObserver((list) => {
    if (!mountFrame && list.some((r) => r.addedNodes.length || r.removedNodes.length)) mountFrame = requestAnimationFrame(mountFlush);
  });
  watcher.observe(document.body, { childList: true, subtree: true });
  mounts.forEach(mountRun);
}
/** Call fn(el) once for every element matching `selector`, now or when it appears later (from initInfo on). */
export function onMount(selector, fn) {
  const m = { selector, fn, seen: new WeakSet() };
  mounts.push(m);
  if (watcher) mountRun(m);
}

// ------------------------------------------------------------------ edge fade of sideways scrollers
const fades = new Map(); // element -> update
/** Marks data-l / data-r on a horizontal scroller where more content lies that way (the CSS fades that edge). */
export function edgeFade(el) {
  if (fades.has(el)) return;
  const update = () => {
    const max = el.scrollWidth - el.clientWidth;
    const pinned = el.querySelector(".tb, .hm, .stick1") || el.matches(".stick1"); // never fade a sticky first column
    const slack = 6; // enlarged hit areas stick out by a few pixels without anything to scroll to
    el.toggleAttribute("data-l", !pinned && max > slack && el.scrollLeft > slack);
    el.toggleAttribute("data-r", max > slack && el.scrollLeft < max - slack);
  };
  fades.set(el, update);
  el.addEventListener("scroll", update, { passive: true });
  if (typeof ResizeObserver !== "undefined") {
    const ro = new ResizeObserver(update);
    ro.observe(el);
    if (el.firstElementChild) ro.observe(el.firstElementChild);
  }
  update();
}

// ------------------------------------------------------------------ prose cut to a few lines
/** Text cut to `lines` lines with a "More" button that only shows when something is really cut. */
export function clamp(html, { lines = 3, tag = "p", cls = "" } = {}) {
  return `<div class="clampw"><${tag} class="clamp${cls ? ` ${cls}` : ""}" style="--lines:${+lines || 3}">${html}</${tag}><button type="button" class="clamp-btn" aria-expanded="false" hidden>More</button></div>`;
}
function fitClamp(el) {
  const b = el.nextElementSibling;
  if (!b?.classList.contains("clamp-btn") || !el.clientHeight) return; // not rendered yet: the observer calls again
  const open = el.classList.contains("open");
  if (open) el.classList.remove("open");
  const cut = el.scrollHeight - el.clientHeight > 1;
  if (open) el.classList.add("open");
  b.hidden = !cut;
}

// ------------------------------------------------------------------ one explanation: sheet on touch, popover with a mouse
/** A small explained piece of text. `text` is plain; "\n" starts a new paragraph. `inner` is trusted html. */
export function tip(text, inner, { title = "", cls = "", label = "" } = {}) {
  const attr = (v) => esc(v).replace(/\n/g, "&#10;");
  return `<button type="button" class="tipb${cls ? ` ${cls}` : ""}" data-tip="${attr(text)}"${title ? ` data-tip-title="${attr(title)}"` : ""}${label ? ` aria-label="${attr(label)}"` : ""} aria-expanded="false">${inner}</button>`;
}

const TRIGGER = "[data-info], [data-fig], [data-tip], [data-tip-html]";
const HOVER_TRIGGER = "[data-tip], [data-tip-html]";
const isSheet = () => matchMedia("(max-width: 760px), (pointer: coarse)").matches;
let pop = null, scrim = null, cur = null; // cur: { anchor, sheet, hover }
let hideTimer = 0, hoverTimer = 0, leaveTimer = 0, placeFrame = 0, wired = false;

/** Swipe a bottom sheet down by its handle to close it (a tap on a .grab / .ipop-grab handle closes too). */
export function bindSheetDrag(sheetEl, close, handleSelector = ".grab") {
  let y0 = null, dy = 0, v = 0, lastY = 0, lastT = 0, onGrip = false;
  sheetEl.addEventListener("pointerdown", (e) => {
    const h = e.target.closest(handleSelector);
    if (!h || !sheetEl.contains(h) || e.button > 0) return;
    if (e.target.closest("button:not(.grab, .ipop-grab), a, input, select")) return;
    if (sheetEl.getBoundingClientRect().bottom < innerHeight - 2) return; // a popover, not a sheet
    onGrip = !!e.target.closest(".grab, .ipop-grab");
    y0 = lastY = e.clientY; lastT = e.timeStamp; dy = 0; v = 0;
    sheetEl.setPointerCapture?.(e.pointerId);
    sheetEl.style.transition = "none";
  });
  sheetEl.addEventListener("pointermove", (e) => {
    if (y0 == null) return;
    const dt = e.timeStamp - lastT;
    if (dt > 0) v = (e.clientY - lastY) / dt;
    lastY = e.clientY; lastT = e.timeStamp;
    dy = Math.max(0, e.clientY - y0);
    sheetEl.style.transform = `translateY(${dy}px)`;
  });
  const end = (e) => {
    if (y0 == null) return;
    y0 = null;
    sheetEl.style.transition = "";
    const tapped = e.type === "pointerup" && onGrip && dy < 6;
    const flick = e.type === "pointerup" && v > 0.5 && dy > 14 && e.timeStamp - lastT < 90;
    const far = e.type === "pointerup" && dy > 70;
    if (tapped || flick || far) close();
    sheetEl.style.transform = ""; // springs back, or slides on from here when it was closed
  };
  sheetEl.addEventListener("pointerup", end);
  sheetEl.addEventListener("pointercancel", end);
}

// The page behind a sheet stays where it is: no overflow or position change (both jump on iOS), only the
// touch moves that would reach it are cancelled.
function holdPage(el) {
  let x = 0, y = 0;
  el.addEventListener("touchstart", (e) => { x = e.touches[0].clientX; y = e.touches[0].clientY; }, { passive: true });
  el.addEventListener("touchmove", (e) => {
    if (!cur?.sheet || e.touches.length > 1) return;
    const dx = e.touches[0].clientX - x, dy = e.touches[0].clientY - y;
    x += dx; y += dy;
    const body = e.target.closest?.(".ipop-b");
    if (body && Math.abs(dx) > Math.abs(dy)) {
      for (let n = e.target; n && n !== pop; n = n.parentElement) if (n.scrollWidth > n.clientWidth + 1) return;
    }
    const scrolls = body && body.scrollHeight > body.clientHeight + 1 && (dy > 0 ? body.scrollTop > 0 : body.scrollTop + body.clientHeight < body.scrollHeight - 1);
    if (!scrolls && e.cancelable) e.preventDefault();
  }, { passive: false });
  el.addEventListener("wheel", (e) => { if (cur?.sheet && !e.target.closest?.(".ipop-b")) e.preventDefault(); }, { passive: false });
}

function build() {
  if (pop) return;
  scrim = document.createElement("div");
  scrim.className = "ipop-scrim";
  scrim.hidden = true;
  pop = document.createElement("div");
  pop.id = "info-pop";
  pop.className = "ipop";
  pop.tabIndex = -1;
  pop.hidden = true;
  pop.setAttribute("role", "dialog");
  pop.setAttribute("aria-labelledby", "ipop-t");
  pop.innerHTML = `<div class="ipop-grab" aria-hidden="true"></div><div class="ipop-h"><h3 id="ipop-t"></h3><button type="button" class="ipop-x" aria-label="Close">${icon("close", 18)}</button></div><div class="ipop-b"></div>`;
  document.body.append(scrim, pop);
  pop.querySelector(".ipop-x").addEventListener("click", () => closeInfo());
  scrim.addEventListener("click", () => closeInfo()); // not on pointerdown: the tap would fall through to the page
  bindSheetDrag(pop, () => closeInfo(), ".ipop-grab, .ipop-h");
  holdPage(pop);
  holdPage(scrim);
  pop.addEventListener("pointerenter", () => clearTimeout(leaveTimer));
  pop.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse" && !cur?.anchor?.contains(e.relatedTarget)) leaveSoon(); });
}

function mark(anchor, on) {
  if (!anchor?.matches(`${TRIGGER}, [aria-expanded]`)) return;
  anchor.classList.toggle("on", on);
  anchor.setAttribute("aria-expanded", String(on));
}

/** Is the anchor still on screen, also inside its own scrollers? */
function visible(a) {
  const r = a.getBoundingClientRect();
  if (!r.width && !r.height) return false;
  let top = 0, left = 0, bottom = innerHeight, right = innerWidth;
  for (let n = a.parentElement; n && n !== document.body; n = n.parentElement) {
    const o = getComputedStyle(n);
    if (o.overflowX === "visible" && o.overflowY === "visible") continue;
    const b = n.getBoundingClientRect();
    top = Math.max(top, b.top); left = Math.max(left, b.left); bottom = Math.min(bottom, b.bottom); right = Math.min(right, b.right);
  }
  return r.bottom > top && r.top < bottom && r.right > left && r.left < right;
}

function place() {
  if (!cur || cur.sheet) return;
  const vw = document.documentElement.clientWidth, vh = innerHeight, m = 12, gap = 8;
  const a = cur.anchor?.isConnected ? cur.anchor.getBoundingClientRect() : null;
  const head = pop.querySelector(".ipop-h"), body = pop.querySelector(".ipop-b");
  const want = head.offsetHeight + body.scrollHeight + 2, w = pop.offsetWidth;
  const below = a ? vh - a.bottom - gap - m : 0, above = a ? a.top - gap - m : 0;
  const under = !a || want <= below || (want > above && below >= above);
  const h = Math.min(want, vh - 2 * m, a ? Math.max(160, under ? below : above) : vh - 2 * m);
  const top = a ? (under ? a.bottom + gap : a.top - gap - h) : (vh - h) / 2;
  const left = a ? a.left + a.width / 2 - w / 2 : (vw - w) / 2;
  pop.style.maxHeight = `${h}px`;
  pop.style.top = `${Math.max(m, Math.min(top, vh - m - h))}px`;
  pop.style.left = `${Math.max(m, Math.min(left, vw - m - w))}px`;
}
function follow(e) {
  if (!cur || cur.sheet || placeFrame || (e?.target && pop.contains(e.target))) return;
  placeFrame = requestAnimationFrame(() => {
    placeFrame = 0;
    if (!cur || cur.sheet) return;
    if (cur.anchor && !visible(cur.anchor)) closeInfo({ focus: false });
    else place();
  });
}

/** Show an explanation. `title` is plain text, `html` comes from our own templates. */
export function openInfo({ title = "Explanation", html = "", anchor = null, hover = false } = {}) {
  initInfo();
  build();
  clearTimeout(hideTimer); clearTimeout(leaveTimer); clearTimeout(hoverTimer);
  if (anchor && pop.contains(anchor)) anchor = cur?.anchor ?? null; // a trigger inside the explanation swaps the text
  const sheet = isSheet();
  if (cur && cur.anchor !== anchor) mark(cur.anchor, false);
  cur = { anchor, sheet, hover };
  pop.querySelector("#ipop-t").textContent = title;
  const body = pop.querySelector(".ipop-b");
  body.innerHTML = html;
  pop.classList.toggle("sheet", sheet);
  if (sheet) { pop.setAttribute("aria-modal", "true"); pop.style.top = pop.style.left = pop.style.maxHeight = ""; }
  else pop.removeAttribute("aria-modal");
  pop.hidden = false;
  scrim.hidden = !sheet;
  body.scrollTop = 0;
  place();
  void pop.offsetWidth; // start state first, so that it slides or fades in (no-op when already open)
  pop.classList.add("open");
  scrim.classList.toggle("open", sheet);
  mark(anchor, true);
  if (!hover) pop.focus({ preventScroll: true });
}

export function closeInfo({ focus = true } = {}) {
  clearTimeout(hoverTimer); clearTimeout(leaveTimer);
  if (!cur) return;
  const { anchor } = cur;
  cur = null;
  mark(anchor, false);
  pop.style.transition = pop.style.transform = "";
  if (focus && anchor?.isConnected) anchor.focus({ preventScroll: true });
  else if (pop.contains(document.activeElement)) document.activeElement.blur();
  pop.classList.remove("open");
  scrim.classList.remove("open");
  hideTimer = setTimeout(() => { pop.hidden = true; scrim.hidden = true; }, 240);
}

function leaveSoon() {
  clearTimeout(leaveTimer);
  if (cur?.hover) leaveTimer = setTimeout(() => closeInfo({ focus: false }), 300);
}

/** The heading that belongs to a trigger: the closest one before it inside its own card. */
function headingOf(t) {
  for (let n = t.parentElement; n && n !== document.body; n = n.parentElement) {
    const all = [...n.querySelectorAll("h1, h2, h3, h4")];
    const h = all.filter((x) => x.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_FOLLOWING).pop() || all[0];
    if (h) {
      const c = h.cloneNode(true);
      c.querySelectorAll("button.info-btn").forEach((x) => x.remove());
      return c.textContent.trim();
    }
    if (n.matches(".card, .pane, section")) return n.querySelector('[role="tab"][aria-selected="true"]')?.textContent.trim() || "";
  }
  return "";
}

/** Title and content of a trigger, or null when there is nothing to show. */
function contentOf(t) {
  const d = t.dataset;
  let html = "", title = "";
  if (d.fig != null) {
    const tile = t.closest(".kf");
    html = tile?.querySelector(".info")?.innerHTML || "";
    title = tile?.querySelector(".kk > span")?.textContent.trim() || "";
  } else if (d.info != null || d.tipHtml != null) {
    html = document.getElementById(d.info ?? d.tipHtml)?.innerHTML || "";
    title = d.infoTitle || d.tipTitle || headingOf(t);
  } else if (d.tip) {
    html = d.tip.split("\n").filter((x) => x.trim()).map((x) => `<p>${esc(x)}</p>`).join("");
    title = d.tipTitle || headingOf(t);
  }
  return html ? { title: title || "Explanation", html } : null;
}

function openFrom(t, hover = false) {
  const c = contentOf(t);
  if (c) openInfo({ ...c, anchor: t, hover });
}

/** "Show all N" / "Show fewer" (the buttons of more() in lab-kit.js). */
function toggleMore(btn) {
  const open = btn.getAttribute("aria-expanded") !== "true";
  const sel = `[data-grp="${btn.dataset.more}"]`;
  let scope = btn.parentElement;
  while (scope && !scope.querySelector(sel)) scope = scope.parentElement;
  let items = scope ? [...scope.querySelectorAll(sel)] : [];
  if (!items.length) { // older tables mark their rows "hid" only: take those of the list just above the button
    items = [...(btn.closest(".more-wrap")?.previousElementSibling?.querySelectorAll(".hid, .hid-p") || [])];
    items.forEach((n) => (n.dataset.grp = btn.dataset.more));
  }
  const top = btn.getBoundingClientRect().top;
  items.forEach((n) => {
    if (open) {
      const cut = n.classList.contains("hid") ? "hid" : n.classList.contains("hid-p") ? "hid-p" : "";
      if (cut) n.dataset.cut = cut;
      n.classList.remove("hid", "hid-p");
    } else if (n.dataset.cut) n.classList.add(n.dataset.cut);
  });
  btn.setAttribute("aria-expanded", String(open));
  btn.textContent = open ? btn.dataset.less || "Show fewer" : btn.dataset.label || `Show all ${btn.dataset.total || ""}`.trim();
  // the list shrank above the button: move the page with it, so the button stays under the finger
  if (!open) scrollBy({ top: btn.getBoundingClientRect().top - top, behavior: "instant" });
}

function onClick(e) {
  const el = e.target.closest?.(`${TRIGGER}, .clamp-btn, button[data-more]`);
  if (!el) return;
  e.preventDefault(); // also inside a link or a clickable row
  e.stopPropagation();
  haptic();
  if (el.matches(".clamp-btn")) {
    const open = el.previousElementSibling.classList.toggle("open");
    el.setAttribute("aria-expanded", String(open));
    el.textContent = open ? "Less" : "More";
  } else if (el.matches("button[data-more]")) toggleMore(el);
  else if (cur?.anchor === el) {
    if (cur.hover) { cur.hover = false; clearTimeout(leaveTimer); pop.focus({ preventScroll: true }); } // pin it
    else closeInfo();
  } else openFrom(el);
}

function onKey(e) {
  if (!cur) return;
  if (e.key === "Escape") { // capture phase: the page's own Esc must not run as well
    e.preventDefault();
    e.stopPropagation();
    closeInfo({ focus: !cur.hover });
    return;
  }
  const inside = pop.contains(document.activeElement);
  if (inside && e.key.startsWith("Arrow")) e.stopPropagation(); // the overview's arrow keys rest
  if (e.key !== "Tab" || (!cur.sheet && !inside)) return;
  const f = [...pop.querySelectorAll('a[href], button, input, select, textarea, summary, [tabindex]:not([tabindex="-1"])')].filter((x) => x.getClientRects().length);
  const first = f[0] || pop, last = f[f.length - 1] || pop, at = document.activeElement;
  const out = !inside || (e.shiftKey ? at === first || at === pop : at === last);
  if (!out) return;
  if (cur.sheet) { e.preventDefault(); (e.shiftKey ? last : first).focus(); }
  else { if (e.shiftKey) e.preventDefault(); closeInfo(); } // a popover is not modal: on to the next control
}

/** Bind the delegated listeners once (app.js init). Nothing has to be bound per view. */
export function initInfo() {
  if (wired) return;
  wired = true;
  document.addEventListener("click", onClick, true);
  window.addEventListener("keydown", onKey, true);
  document.addEventListener("pointerdown", (e) => {
    clearTimeout(hoverTimer);
    if (cur && !cur.sheet && !pop.contains(e.target) && !cur.anchor?.contains(e.target)) closeInfo({ focus: false });
  }, true);
  document.addEventListener("pointerover", (e) => {
    if (e.pointerType !== "mouse") return;
    const t = e.target.closest?.(HOVER_TRIGGER);
    if (!t || t.contains(e.relatedTarget)) return;
    if (cur?.anchor === t) { clearTimeout(leaveTimer); return; }
    if ((cur && !cur.hover) || isSheet()) return; // a pinned one stays
    clearTimeout(hoverTimer);
    hoverTimer = setTimeout(() => { if (t.isConnected) openFrom(t, true); }, 250);
  });
  document.addEventListener("pointerout", (e) => {
    if (e.pointerType !== "mouse") return;
    const t = e.target.closest?.(HOVER_TRIGGER);
    if (!t || t.contains(e.relatedTarget)) return;
    clearTimeout(hoverTimer);
    if (cur?.anchor === t && !pop.contains(e.relatedTarget)) leaveSoon();
  });
  document.addEventListener("touchstart", () => {}, { passive: true }); // iOS applies :active only with a touch listener
  window.addEventListener("scroll", follow, { capture: true, passive: true });
  window.addEventListener("resize", () => { if (cur && cur.sheet !== isSheet()) closeInfo({ focus: false }); else follow(); });
  window.addEventListener("hashchange", () => closeInfo({ focus: false }));

  const ro = typeof ResizeObserver === "undefined" ? null : new ResizeObserver((list) => list.forEach(({ target }) => (target.isConnected ? fitClamp(target) : ro.unobserve(target))));
  onMount(".clamp", (el) => (ro ? ro.observe(el) : fitClamp(el)));
  onMount(".fade-x, .scroll-x, .tabs, .hmw, .cmw", edgeFade);
  document.fonts?.ready.then(() => document.querySelectorAll(".clamp").forEach(fitClamp));
  startWatch();
}
