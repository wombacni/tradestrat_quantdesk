// The frame around the boards: the bar, the brand menu with search and theme, and the panel a tile grows into.
// Nothing here touches the DOM at load time; app.js calls initShell() once, the router drives the panel.
import { $, $$, esc, calm } from "./util.js";
import { icon } from "./icons.js";
import { fly, pullDown, shuts, spring } from "./gesture.js";
import { loadMarket, loadLab, loadPaper, loadRadar, allMarkets, dataMoment, dataSourcesText } from "./market-data.js";
import { loadFindings } from "./findings-data.js";

const phone = () => matchMedia("(max-width: 759px)").matches;
const PAGE_BG = { dark: "#121212", light: "#efefed" };

let app, shell, pane, ghost, target, pbody, root;
let actions = { onClose() {}, onBack() {} };
let run = 0; // every open or close has a number; a finished animation of an older one does nothing
let boardTitle = "QuantDesk";

export function initShell() {
  app = $("#app"); shell = $("#shell"); pane = $("#pane"); ghost = $("#ghost"); target = $("#target"); pbody = $("#pbody");
  root = document.documentElement;
  initTheme();
  initMenu();
  initKeys();
  initPanel();
  initWhen();
}
export function bindPanel(a) { actions = a; }

// ------------------------------------------------------------------ bar
export function setNav(id) {
  const links = $$("#nav a");
  const at = links.findIndex((a) => a.dataset.board === id);
  $("#nav").style.setProperty("--at", Math.max(0, at));
  links.forEach((a, i) => (i === at ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
  boardTitle = id === "desk" ? "QuantDesk" : `${links[at]?.textContent || ""} · QuantDesk`;
  if (!isOpen()) document.title = boardTitle;
}

/** The time of the newest data; "Synthetic data" stays in sight under it. */
export async function initWhen() {
  const el = $("#when");
  let m;
  try { m = await loadMarket(); } catch { el.textContent = "No data"; return; }
  const t = dataMoment(m);
  el.innerHTML = `<time datetime="${esc(t.iso)}"><span class="w-long">Updated ${esc(t.text)}</span><span class="w-short" aria-hidden="true">${esc(t.short)}</span></time>${m.synthetic ? '<span class="synth">Synthetic data</span>' : ""}`;
}

let noticeTimer = 0;
/** A quiet message that goes away by itself. */
export function notice(message) {
  const el = $("#notice");
  el.textContent = message;
  el.classList.add("on");
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => el.classList.remove("on"), 5000);
}

// ------------------------------------------------------------------ theme
function applyTheme(t) {
  root.dataset.theme = t;
  $('meta[name="theme-color"]')?.setAttribute("content", PAGE_BG[t]);
  $$("#menu [data-set-theme]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.setTheme === t)));
  document.dispatchEvent(new CustomEvent("qd:theme", { detail: t })); // canvases read their colours again
}
const savedTheme = () => { try { return localStorage.getItem("qd-theme"); } catch { return null; } };
function initTheme() {
  matchMedia("(prefers-color-scheme: light)").addEventListener("change", (e) => {
    if (!savedTheme() && !new URLSearchParams(location.search).get("theme")) applyTheme(e.matches ? "light" : "dark");
  });
}

// ------------------------------------------------------------------ menu and search
const norm = (s) => String(s).toLowerCase().replace(/[\s.\-'’]/g, "");
const NICKNAMES = { google: "alphabet", facebook: "meta" };
let found = null; // search data, loaded when the menu opens
let results = [], active = 0;

const menuOpen = () => !$("#menu").hidden;

function menuHtml() {
  const theme = root.dataset.theme;
  return `<label class="find">${icon("search", 18)}<input id="find" type="search" enterkeyhint="search" autocomplete="off" autocorrect="off" autocapitalize="off" spellcheck="false" placeholder="Find" aria-label="Find a market, stock, strategy or test" role="combobox" aria-controls="found" aria-expanded="false" aria-autocomplete="list"></label>
    <div id="found" role="listbox" aria-label="Results"></div>
    <div class="m-theme"><span>Theme</span><div class="seg" role="group" aria-label="Theme">${["dark", "light"].map((t) => `<button type="button" data-set-theme="${t}" aria-pressed="${t === theme}"><span>${t === "dark" ? "Dark" : "Light"}</span></button>`).join("")}</div></div>
    <div class="m-data"><h3>Data sources</h3><p id="m-dq">–</p></div>
    <div class="m-links"><a href="#/research/log/changes">Site changes</a></div>`;
}

export function openMenu({ focus = false } = {}) {
  const menu = $("#menu"), brand = $("#brand");
  if (isOpen()) return;
  if (!menuOpen()) {
    menu.innerHTML = menuHtml();
    menu.hidden = false;
    $("#menuveil").hidden = false;
    brand.setAttribute("aria-expanded", "true");
    app.inert = true;
    placeMenu();
    loadSearch();
  }
  // on touch the keyboard comes only when the field is wanted
  (focus || matchMedia("(pointer: fine)").matches ? $("#find") : menu).focus({ preventScroll: true });
}

export function closeMenu({ focus = true } = {}) {
  if (!app || !menuOpen()) return;
  $("#menu").hidden = true;
  $("#menuveil").hidden = true;
  $("#menu").innerHTML = "";
  $("#brand").setAttribute("aria-expanded", "false");
  app.inert = isOpen();
  results = [];
  if (focus) $("#brand").focus({ preventScroll: true });
}

function placeMenu() {
  const menu = $("#menu");
  if (menu.hidden) return;
  const vv = window.visualViewport;
  const r = $("#brand").getBoundingClientRect();
  if (phone()) menu.style.left = menu.style.top = "";
  else {
    menu.style.left = `${Math.max(16, r.left)}px`;
    menu.style.top = `${r.bottom + 8}px`;
  }
  // never behind the keyboard
  menu.style.maxHeight = `${Math.max(200, (vv?.height || innerHeight) - menu.getBoundingClientRect().top - 12)}px`;
}

async function loadSearch() {
  const [m, lab, paper, radar, tests] = await Promise.all([loadMarket().catch(() => null), loadLab(), loadPaper(), loadRadar(), loadFindings()]);
  found = { m, lab, paper, radar, tests };
  if (!menuOpen()) return;
  $("#m-dq").textContent = (m && dataSourcesText(m)) || "–";
  search();
}

/** Position of a ticker in the stock index; a merged share class (GOOG) leads to the one kept. */
function byTicker(idx, q) {
  const s = norm(q);
  const i = idx.stocks.t.findIndex((t) => norm(t) === s);
  if (i >= 0) return i;
  const kept = Object.entries(idx.alias || {}).find(([k]) => norm(k) === s)?.[1];
  return kept ? idx.stocks.t.indexOf(kept) : -1;
}

/** What a market is and its code, so that "Gold" the future and "Gold" the fund can be told apart. */
function marketKind(i) {
  if (i.kind === "yield") return "yield";
  const t = i.ticker;
  const word = t.endsWith("=F") ? "futures" : t.endsWith("=X") ? "FX" : i.group === "Volatility" ? "volatility"
    : t.startsWith("^") || t === "DX-Y.NYB" ? "index" : i.group === "Sectors" ? "sector" : "fund";
  return `${word} · ${t.replace("^", "")}`;
}

/** At most eight hits: markets, sectors, strategies, books, stocks, tests. */
function matches(q) {
  const s = norm(q);
  if (!s || !found) return [];
  const { m, lab, paper, radar, tests } = found;
  const has = (...xs) => xs.some((x) => x && norm(x).includes(s));
  // names that begin with the words come before names that only contain them
  const rank = (list, name) => list.sort((a, b) => Number(norm(name(b)).startsWith(s)) - Number(norm(name(a)).startsWith(s)));
  const out = [];
  if (m) {
    rank(allMarkets(m).filter((i) => has(i.name, i.ticker || i.key, m.short_names?.[i.key])), (i) => i.name)
      .forEach((i) => out.push({ name: i.name, kind: marketKind(i), market: true, href: i.href }));
  }
  if (radar) {
    // the sector pages (stocks) beside the sector funds found above, and the page over all stocks
    const pages = [...radar.sectors, ...(radar.market ? [radar.market] : [])];
    rank(pages.filter((x) => has(x.name, x.short, x.id !== "market" && x.id)), (x) => x.name)
      .forEach((x) => out.push({ name: x.name, kind: x.id === "market" ? "All stocks" : "Sector and stocks", href: `#/markets/sector/${encodeURIComponent(x.id)}` }));
  }
  rank((lab?.strategies || []).filter((x) => !x.variant_of && has(x.name, x.id)), (x) => x.name)
    .forEach((x) => out.push({ name: x.name, kind: "Strategy", href: `#/research/s/${encodeURIComponent(x.id)}` }));
  if (s === "paper" && paper?.books?.length) out.push({ name: "Paper book", kind: "Board", href: "#/paper" });
  rank((paper?.books || []).filter((x) => has(x.name, x.id)), (x) => x.name)
    .forEach((x) => out.push({ name: x.name, kind: "Book", href: `#/paper/${encodeURIComponent(x.id)}` }));
  if (radar) {
    const { t, n } = radar.stocks;
    const stock = (i) => ({ name: n[i], kind: `Stock · ${t[i]}`, href: `#/markets/stock/${encodeURIComponent(t[i])}`, i });
    const want = NICKNAMES[s] || s, exact = byTicker(radar, q);
    const hits = [];
    for (let i = 0; i < t.length && hits.length < 24; i++) {
      const name = norm(n[i]);
      if (i !== exact && (norm(t[i]).startsWith(s) || name.startsWith(want) || (want.length >= 3 && name.includes(want)))) hits.push(stock(i));
    }
    out.push(...hits);
    if (exact >= 0) {
      // an exact ticker wins, unless it is the first word of a market's name ("dow")
      const word = q.trim().toLowerCase();
      const names = m ? [...m.assets.map((a) => a.name), ...(m.world || []).flatMap((c) => c.items.map((x) => x.name)), ...Object.values(m.short_names || {})] : [];
      const isMarketWord = names.some((x) => x && x.toLowerCase().split(/[\s(-]/)[0] === word);
      const rest = out.findIndex((x) => !x.market);
      if (isMarketWord) out.splice(rest < 0 ? out.length : rest, 0, stock(exact));
      else out.unshift(stock(exact));
    }
  }
  // last, because their names hold many words; a test with a strategy page is found above
  const pages = new Set((lab?.strategies || []).map((x) => x.id));
  rank((tests?.tests || []).filter((r) => !pages.has(r.id) && has(r.title, r.id)), (r) => r.title)
    .forEach((r) => out.push({ name: r.title, kind: r.date ? "Test" : "Idea", href: `#/research/t/${encodeURIComponent(r.id)}` }));
  return out.slice(0, 8);
}

function search() {
  const input = $("#find"), box = $("#found");
  if (!input) return;
  const q = input.value.trim();
  results = matches(q);
  active = 0;
  box.innerHTML = results.map((r, k) => `<a class="res" id="res-${k}" role="option" aria-selected="${k === 0}" href="${esc(r.href)}"><span class="nm">${esc(r.name)}</span><span class="kd">${esc(r.kind)}</span></a>`).join("") || (q && found ? '<p class="res-none">Nothing found.</p>' : "");
  input.setAttribute("aria-expanded", String(!!results.length));
  if (results.length) input.setAttribute("aria-activedescendant", "res-0");
  else input.removeAttribute("aria-activedescendant");
}

function choose(k) {
  const links = $$("#found .res");
  if (!links.length) return;
  active = (k + links.length) % links.length;
  links.forEach((a, i) => a.setAttribute("aria-selected", String(i === active)));
  links[active].scrollIntoView({ block: "nearest" });
  $("#find").setAttribute("aria-activedescendant", `res-${active}`);
}

function initMenu() {
  const menu = $("#menu");
  $("#brand").addEventListener("click", () => (menuOpen() ? closeMenu() : openMenu()));
  $("#menuveil").addEventListener("click", () => closeMenu());
  menu.addEventListener("input", (e) => { if (e.target.id === "find") search(); });
  menu.addEventListener("keydown", (e) => {
    if (e.target.id !== "find") return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); choose(active + (e.key === "ArrowDown" ? 1 : -1)); }
    else if (e.key === "Enter") { e.preventDefault(); $$("#found .res")[active]?.click(); }
  });
  menu.addEventListener("click", (e) => {
    const t = e.target.closest("[data-set-theme]");
    if (t) {
      try { localStorage.setItem("qd-theme", t.dataset.setTheme); } catch { /* private mode */ }
      applyTheme(t.dataset.setTheme);
      return;
    }
    // this runs before the router sees the click, so the page is free again when the view opens
    if (e.target.closest("a[href]")) closeMenu({ focus: false });
  });
  addEventListener("resize", placeMenu);
  window.visualViewport?.addEventListener("resize", placeMenu);
  addEventListener("pageshow", (e) => { if (e.persisted) closeMenu({ focus: false }); }); // back from another page
}

function initKeys() {
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { // an open explanation has taken the key already (util.js, capture)
      if (menuOpen()) { e.preventDefault(); closeMenu(); }
      else if (isOpen()) { e.preventDefault(); actions.onClose(); }
      return;
    }
    if (e.metaKey || e.ctrlKey || e.altKey || isOpen() || menuOpen()) return;
    if (e.target.closest?.("input, textarea, select, [contenteditable]")) return;
    if (e.key === "/") { e.preventDefault(); openMenu({ focus: true }); return; }
    const link = $$("#nav a")[Number(e.key) - 1];
    if (link && !link.hasAttribute("aria-current")) link.click();
  });
}

// ------------------------------------------------------------------ the panel
const isOpen = () => root.classList.contains("focus");
const box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, top: r.top, width: r.width, height: r.height }; };
const surface = (e) => {
  for (; e; e = e.parentElement) {
    const c = getComputedStyle(e).backgroundColor;
    if (c !== "rgba(0, 0, 0, 0)" && c !== "transparent") return c;
  }
  return "";
};
/** Can the panel grow from (shrink to) this element: is it on screen? */
function onScreen(o) {
  if (!o?.isConnected || !o.getClientRects().length) return false;
  const r = o.getBoundingClientRect();
  return r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth;
}
function middle() {
  const t = box(target);
  return { left: t.left + t.width * 0.08, top: t.top + t.height * 0.08, width: t.width * 0.84, height: t.height * 0.84 };
}
const stopAll = () => [shell, pane, ghost].forEach((e) => e.getAnimations().forEach((a) => a.cancel()));
function unhide() {
  $$("[data-hid]").forEach((e) => { e.style.visibility = ""; e.removeAttribute("data-hid"); });
}
function hide(o) { if (o) { o.style.visibility = "hidden"; o.dataset.hid = "1"; } }

/**
 * The panel on its way between two boxes. It lies at `home` all the time and is only scaled and moved, its content
 * and the copy of the tile scaled back so that nothing is stretched: transforms alone, which the browser carries on
 * while the page draws the view. Corners and colour follow beside it. `v`: the finger's speed downwards.
 */
function morph(from, to, home, { r0, r1, c0, c1, v = 0, ms = 0.4 }, done) {
  const S = { x: spring(from.left, to.left, 0, ms), y: spring(from.top, to.top, v, ms), w: spring(from.width, to.width, 0, ms), h: spring(from.height, to.height, 0, ms) };
  const long = Math.max(S.x.ms, S.y.ms, S.w.ms, S.h.ms), tile = from.width < to.width ? from.width : to.width;
  const box = (t) => ({ l: S.x.at(t).x, t: S.y.at(t).x, sx: Math.max(0.01, S.w.at(t).x / home.width), sy: Math.max(0.01, S.h.at(t).x / home.height), k: t / long });
  const last = { l: to.left, t: to.top, sx: to.width / home.width, sy: to.height / home.height, k: 1 };
  const time = { at: (t) => ({ x: t, v: 1 }), ms: long, to: long }; // the parts below take the time as their place
  const of = (f) => (t) => f(t >= long ? last : box(t));
  const flight = fly([
    { el: shell, pose: of((q) => ({ transform: `translate(${q.l - home.left}px, ${q.t - home.top}px) scale(${q.sx}, ${q.sy})` })) },
    { el: pane, pose: of((q) => ({ transform: `scale(1, ${q.sx / q.sy})` })) },
    { el: ghost, pose: of((q) => { const g = (q.sx * home.width) / tile; return { transform: `scale(${g / q.sx}, ${g / q.sy})` }; }) },
  ], time, done);
  fly([{ el: shell, pose: of((q) => { const c = r0 + (r1 - r0) * q.k; return { borderRadius: `${c / q.sx}px / ${c / q.sy}px` }; }) }], time);
  shell.animate([{ backgroundColor: c0 }, { backgroundColor: c1 }], { duration: long * 0.6, easing: "ease-out", fill: "both" });
  return { ...flight, ms: long };
}
/** Lay the panel at its final place, ready to be scaled. */
function layAt(home) {
  Object.assign(shell.style, { left: `${home.left}px`, top: `${home.top}px`, width: `${home.width}px`, height: `${home.height}px`, transformOrigin: "0 0", willChange: "transform" });
  pane.style.width = `${home.width}px`;
  pane.style.height = `${home.height}px`;
  pane.style.transformOrigin = ghost.style.transformOrigin = "0 0";
}

/** A still copy of the tile, which fades while the panel grows. */
function putGhost(o, r) {
  ghost.innerHTML = "";
  ghost.className = "";
  if (!o) return;
  if (o.matches(".rowlink")) ghost.className = o.parentElement.className;
  const c = o.cloneNode(true);
  c.style.visibility = "";
  c.removeAttribute("data-hid");
  [c, ...c.querySelectorAll("*")].forEach((e) => {
    e.removeAttribute("data-viz");
    e.removeAttribute("id");
    if (e.matches("a, button")) e.tabIndex = -1;
  });
  const to = c.querySelectorAll("canvas");
  o.querySelectorAll("canvas").forEach((cv, i) => {
    if (!cv.width || !to[i]) return;
    to[i].width = cv.width;
    to[i].height = cv.height;
    to[i].getContext("2d")?.drawImage(cv, 0, 0);
  });
  Object.assign(ghost.style, { width: `${r.width}px`, height: `${r.height}px`, color: getComputedStyle(o).color, font: getComputedStyle(o).font });
  ghost.append(c);
}

const settle = () => {
  stopAll(); // one that has not run must not hold the content invisible
  shell.classList.add("open");
  shell.removeAttribute("style");
  pane.removeAttribute("style");
  ghost.removeAttribute("style");
  ghost.innerHTML = "";
};

export function showPanel(origin, { instant = false } = {}) {
  const id = ++run;
  unhide();
  stopAll();
  const o = onScreen(origin) ? origin : null;
  shell.hidden = false;
  shell.inert = false;
  shell.className = "";
  shell.removeAttribute("style");
  const to = box(target), radius = parseFloat(getComputedStyle(target).borderTopLeftRadius) || 0;
  const from = o ? box(o) : middle(), bg = o ? surface(o) : "", r0 = o ? parseFloat(getComputedStyle(o).borderTopLeftRadius) || 0 : 20;
  putGhost(o, from);
  layAt(to); // the content has its final size from the start: only the frame around it moves
  root.classList.add("lock", "focus");
  app.inert = true;
  hide(o);
  $("#close").focus({ preventScroll: true });
  if (instant || calm()) return settle();
  const end = getComputedStyle(root).getPropertyValue("--surface").trim();
  morph(from, to, to, { r0, r1: radius, c0: bg || end, c1: end }, () => { if (id === run) settle(); });
  pane.animate([{ opacity: 0 }, { opacity: 0, offset: 0.22 }, { opacity: 1 }], { duration: 340, easing: "ease-out", fill: "backwards" });
  ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 170, easing: "ease-out", fill: "forwards" });
}

/** `y`: the page position to return to (null when another board is shown now). */
export function hidePanel(origin, { instant = false, y = null } = {}) {
  const id = ++run;
  const from = box(shell), style = getComputedStyle(shell), home = box(target), v = pull?.v || 0;
  const r1 = pull ? 28 : parseFloat(style.borderTopLeftRadius) || 0, now = style.backgroundColor;
  endPull();
  stopAll();
  unhide();
  if (y != null) scrollTo(0, y);
  const o = onScreen(origin) ? origin : null;
  const to = o ? box(o) : middle(), bg = o ? surface(o) : now;
  putGhost(o, to);
  hide(o);
  shell.classList.remove("open");
  layAt(home);
  root.classList.remove("focus");
  document.title = boardTitle;
  // the page answers again at once, also to a second tap while the panel is still shrinking
  app.inert = false;
  shell.inert = true;
  const done = () => {
    if (id !== run) return;
    stopAll();
    shell.hidden = true;
    shell.inert = false;
    shell.removeAttribute("style");
    pane.removeAttribute("style");
    ghost.removeAttribute("style");
    pbody.innerHTML = ghost.innerHTML = "";
    unhide();
    root.classList.remove("lock");
    if (y != null) scrollTo(0, y);
    const back = origin?.isConnected ? (origin.matches("a, button") ? origin : origin.querySelector(".tt")) : $("#brand");
    if (!document.activeElement || document.activeElement === document.body) (back || $("#brand")).focus({ preventScroll: true });
  };
  if (document.activeElement && shell.contains(document.activeElement)) document.activeElement.blur();
  if (instant || calm()) return done();
  morph(from, to, home, { r0: r1, r1: 20, c0: now, c1: bg, v, ms: 0.36 }, done);
  pane.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 150, easing: "ease-out", fill: "forwards" });
  ghost.animate([{ opacity: 0 }, { opacity: 0, offset: 0.3 }, { opacity: 1 }], { duration: 300, easing: "ease-out", fill: "forwards" });
  if (!o) shell.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, easing: "ease-out", fill: "forwards" });
}

/** A fresh element for a view, with the skeleton that shows while it is empty. */
export function panelContent({ dir = 0, canBack = false, title = "" } = {}) {
  const held = pbody.contains(document.activeElement) || document.activeElement === $("#back");
  setHead({ title });
  $("#back").hidden = !canBack;
  pbody.innerHTML = `<div class="view${dir ? " swap" : ""}" style="--dir:${dir || 1}"></div><div class="view-skel" role="status" aria-label="Loading"><i></i><i></i><i></i></div>`;
  pbody.scrollTop = 0;
  if (pull?.gone) pullBack(); // a pull closed the view above this one: the panel comes back up with this one
  if (held) $("#close").focus({ preventScroll: true });
  return pbody.firstElementChild;
}
export function panelScroll(y) {
  if (y != null) pbody.scrollTop = y;
  return pbody.scrollTop;
}
/** `title` is plain text, `tags` are html. */
export function setHead({ title = "", tags = [] } = {}) {
  $("#ptitle").textContent = title;
  $("#ptags").innerHTML = tags.join("");
  if (title) document.title = `${title} · QuantDesk`;
}

// ------------------------------------------------------------------ pulled down to close
let pull = null; // { d, v, tall, flight, gone }: the panel under a finger, or on its way back or out
const under = (d, tall) => 1 - Math.min(1, d / tall); // 1 at its place, 0 at the bottom of the screen
/** The panel d px down: a little smaller and rounder, and the board beneath brighter. */
function lower(d) {
  if (!pull) return;
  pull.d = d;
  const k = under(d, pull.tall);
  shell.style.transform = `translate3d(0, ${d}px, 0) scale(${0.92 + 0.08 * k})`;
  if (d < 60 || !pull.round) { pull.round = d >= 60; shell.style.borderRadius = `${pull.r + (28 - pull.r) * Math.min(1, d / 60)}px`; }
  $("#scrim").style.opacity = String(k);
}
/** The panel is closing now: the frame takes over from where the pull left it, the board goes on getting brighter. */
function endPull() {
  if (!pull) return;
  const scrim = $("#scrim"), opacity = getComputedStyle(scrim).opacity;
  clearTimeout(pull.timer);
  pull.flight?.stop();
  pull = null;
  shell.removeAttribute("style");
  scrim.style.transition = scrim.style.opacity = "";
  if (!calm()) scrim.animate([{ opacity }, { opacity: 0 }], { duration: 340, easing: "ease-out" });
}
/** Let it run from where it is to `to` px down. */
function glide(to, v, done) {
  const { tall } = pull;
  pull.flight?.stop();
  const pose = (d) => ({ transform: `translate3d(0, ${d}px, 0) scale(${0.92 + 0.08 * under(d, tall)})` });
  pull.flight = fly([{ el: shell, pose }, { el: $("#scrim"), pose: (d) => ({ opacity: String(under(d, tall)) }) }], spring(pull.d, to, v), done);
}
function pullBack(v = 0) {
  clearTimeout(pull.timer);
  pull.gone = false;
  if (pull.flight) pull.d = pull.flight.now().x;
  const rest = () => { pull = null; shell.getAnimations().forEach((a) => a.id === "round" && a.cancel()); shell.style.transform = shell.style.borderRadius = shell.style.transformOrigin = shell.style.willChange = ""; const c = $("#scrim").style; c.opacity = c.transition = ""; };
  if (calm()) { pull.flight?.stop(); return rest(); }
  shell.animate([{ borderRadius: getComputedStyle(shell).borderRadius }, { borderRadius: `${pull.r}px` }], { duration: 300, easing: "ease-in", fill: "forwards" }).id = "round";
  glide(0, v, rest);
}

function initPanel() {
  const scrim = $("#scrim");
  $("#close").addEventListener("click", () => actions.onClose());
  scrim.addEventListener("click", () => actions.onClose());
  $("#back").addEventListener("click", () => actions.onBack());
  pullDown(scrim, {});
  // from anywhere on the panel: down puts the tile back, or leaves the upper of two views
  pullDown(shell, {
    on: () => shell.classList.contains("open") && !shell.inert && !pull?.gone,
    hold() {
      if (!pull?.flight) return null;
      const d = pull.flight.now().x;
      pull.flight.stop();
      pull.flight = null;
      shell.getAnimations().forEach((a) => a.cancel());
      pull.round = false;
      lower(d);
      return d;
    },
    start(x, y) {
      if (!pull) {
        const b = box(shell);
        pull = { d: 0, v: 0, tall: innerHeight - b.top, r: parseFloat(getComputedStyle(shell).borderTopLeftRadius) || 0, round: false, flight: null, gone: false };
        shell.style.transformOrigin = `${x - b.left}px ${y - b.top}px`; // it shrinks around the finger
        shell.style.willChange = "transform";
      }
      scrim.style.transition = "none";
    },
    move: lower,
    release(d, v) {
      if (!pull) return;
      if (!shuts(d, v, pull.tall)) return pullBack(v);
      pull.v = Math.max(0, v);
      pull.gone = true;
      // the way back goes through the history and answers a moment later: until then it moves on
      if (!calm()) glide(Math.min(pull.tall, d + pull.v * 120), pull.v);
      pull.timer = setTimeout(() => { if (pull?.gone) pullBack(); }, 900);
      const mine = pull;
      let left = false;
      const leave = () => {
        if (left || pull !== mine) return;
        left = true;
        if ($("#back").hidden) actions.onClose();
        else actions.onBack();
      };
      if (calm()) return leave();
      requestAnimationFrame(() => setTimeout(leave)); // once it is on its way: closing is work for the page
      setTimeout(leave, 100);
    },
  });
}
