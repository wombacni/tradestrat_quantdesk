// The frame around the boards: the bar, the brand menu with search and theme, and the panel a tile grows into.
// Nothing here touches the DOM at load time; app.js calls initShell() once, the router drives the panel.
import { $, $$, esc, calm } from "./util.js";
import { icon } from "./icons.js";
import { loadMarket, loadLab, loadPaper, loadRadar, allMarkets, dataMoment, dataSourcesText } from "./market-data.js";
import { loadFindings } from "./findings-data.js";

const EASE = "cubic-bezier(.22,.8,.24,1)";
const PAGE_BG = { dark: "#121212", light: "#efefed" };
const phone = () => matchMedia("(max-width: 759px)").matches;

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
async function initWhen() {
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
const frame = (r, radius, color) => ({ left: `${r.left}px`, top: `${r.top}px`, width: `${r.width}px`, height: `${r.height}px`, borderRadius: radius, backgroundColor: color });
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

/** Runs `fn` once when the animation ends, or by the clock: a page in the background never reports the end. */
function after(animation, ms, id, fn) {
  let timer = 0, ran = false;
  const once = () => {
    if (ran || id !== run) return;
    ran = true;
    clearTimeout(timer);
    fn();
  };
  animation.onfinish = once;
  timer = setTimeout(once, ms + 120);
}

const settle = () => {
  stopAll(); // one that has not run must not hold the content invisible
  shell.classList.add("open");
  shell.removeAttribute("style");
  pane.removeAttribute("style");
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
  const to = box(target), radius = getComputedStyle(target).borderTopLeftRadius;
  const from = o ? box(o) : middle(), bg = o ? surface(o) : "", r0 = o ? getComputedStyle(o).borderTopLeftRadius : "20px";
  putGhost(o, from);
  // the content has its final size from the start: only the frame around it moves
  pane.style.width = `${to.width}px`;
  pane.style.height = `${to.height}px`;
  Object.assign(shell.style, frame(to, radius, ""));
  root.classList.add("lock", "focus");
  app.inert = true;
  hide(o);
  $("#close").focus({ preventScroll: true });
  if (instant || calm()) return settle();
  const end = getComputedStyle(root).getPropertyValue("--surface").trim();
  after(shell.animate([frame(from, r0, bg || end), frame(to, radius, end)], { duration: 440, easing: EASE }), 440, id, settle);
  pane.animate([{ opacity: 0 }, { opacity: 0, offset: 0.22 }, { opacity: 1 }], { duration: 380, easing: "ease-out" });
  ghost.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 190, easing: "ease-out", fill: "forwards" });
}

/** `y`: the page position to return to (null when another board is shown now). */
export function hidePanel(origin, { instant = false, y = null } = {}) {
  const id = ++run;
  const from = box(shell), style = getComputedStyle(shell);
  const r1 = shell.style.transform ? "28px" : style.borderTopLeftRadius, now = style.backgroundColor;
  stopAll();
  unhide();
  if (y != null) scrollTo(0, y);
  const o = onScreen(origin) ? origin : null;
  const to = o ? box(o) : middle(), bg = o ? surface(o) : now;
  putGhost(o, to);
  hide(o);
  shell.classList.remove("open");
  shell.style.transform = "";
  pane.style.width = `${from.width}px`;
  pane.style.height = `${from.height}px`;
  Object.assign(shell.style, frame(to, "20px", ""));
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
    pbody.innerHTML = ghost.innerHTML = "";
    unhide();
    root.classList.remove("lock");
    if (y != null) scrollTo(0, y);
    const back = origin?.isConnected ? (origin.matches("a, button") ? origin : origin.querySelector(".tt")) : $("#brand");
    if (!document.activeElement || document.activeElement === document.body) (back || $("#brand")).focus({ preventScroll: true });
  };
  if (document.activeElement && shell.contains(document.activeElement)) document.activeElement.blur();
  if (instant || calm()) return done();
  after(shell.animate([frame(from, r1, now), { ...frame(to, "20px", bg), opacity: o ? 1 : 0 }], { duration: 380, easing: EASE, fill: "forwards" }), 380, id, done);
  pane.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 150, easing: "ease-out", fill: "forwards" });
  ghost.animate([{ opacity: 0 }, { opacity: 0, offset: 0.3 }, { opacity: 1 }], { duration: 330, easing: "ease-out", fill: "forwards" });
}

/** A fresh element for a view, with the skeleton that shows while it is empty. */
export function panelContent({ dir = 0, canBack = false, title = "" } = {}) {
  const held = pbody.contains(document.activeElement) || document.activeElement === $("#back");
  setHead({ title });
  $("#back").hidden = !canBack;
  pbody.innerHTML = `<div class="view${dir ? " swap" : ""}" style="--dir:${dir || 1}"></div><div class="view-skel" role="status" aria-label="Loading"><i></i><i></i><i></i></div>`;
  pbody.scrollTop = 0;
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

/** Cancels the touch moves that would reach the page behind: `html.lock` alone does not hold it on iOS. */
function holdTouch(el) {
  let x = 0, y = 0;
  el.addEventListener("touchstart", (e) => { x = e.touches[0].clientX; y = e.touches[0].clientY; }, { passive: true });
  el.addEventListener("touchmove", (e) => {
    if (e.touches.length > 1 || e.target.closest?.('input[type="range"]')) return;
    const dx = e.touches[0].clientX - x, dy = e.touches[0].clientY - y;
    x += dx;
    y += dy;
    const down = Math.abs(dy) >= Math.abs(dx);
    for (let n = e.target; n && n !== el.parentElement; n = n.parentElement) {
      if (down ? n.scrollHeight <= n.clientHeight + 1 : n.scrollWidth <= n.clientWidth + 1) continue;
      const s = getComputedStyle(n);
      if (!/auto|scroll/.test(down ? s.overflowY : s.overflowX)) continue;
      if (!down || (dy > 0 ? n.scrollTop > 0 : n.scrollTop + n.clientHeight < n.scrollHeight - 1)) return;
    }
    if (e.cancelable) e.preventDefault();
  }, { passive: false });
}

function initPanel() {
  const head = $("#phead"), scrim = $("#scrim");
  $("#close").addEventListener("click", () => actions.onClose());
  scrim.addEventListener("click", () => actions.onClose());
  $("#back").addEventListener("click", () => actions.onBack());
  holdTouch(shell);
  holdTouch(scrim);
  // phone: pull the header down to put the tile back
  let y0 = null, d = 0;
  head.addEventListener("pointerdown", (e) => {
    if (!phone() || e.target.closest("button, a") || !shell.classList.contains("open")) return;
    y0 = e.clientY;
    d = 0;
    head.setPointerCapture(e.pointerId);
  });
  head.addEventListener("pointermove", (e) => {
    if (y0 == null) return;
    d = Math.max(0, e.clientY - y0);
    shell.style.transform = `translateY(${d}px) scale(${1 - Math.min(d, 400) / 3200})`;
    shell.style.borderRadius = `${Math.min(28, d / 3)}px`;
  });
  const end = (e) => {
    if (y0 == null) return;
    y0 = null;
    if (d > 90 && e.type === "pointerup") return actions.onClose();
    if (d && !calm()) shell.animate([{ transform: shell.style.transform }, { transform: "none" }], { duration: 220, easing: EASE });
    shell.style.transform = shell.style.borderRadius = "";
  };
  head.addEventListener("pointerup", end);
  head.addEventListener("pointercancel", end);
}
