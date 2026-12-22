// Addresses, boards and full views. history.state = { b: board, s: [hashes of the opened views], o: old address },
// so a market opened from the Desk returns to the Desk, also after a reload.
import { closeInfo, calm } from "./util.js";
import { mountViz } from "./viz.js";
import { failed } from "./tiles.js";
import { bindPanel, showPanel, hidePanel, panelContent, panelScroll, setHead, setNav, closeMenu, notice } from "./shell.js";

const BOARDS = ["desk", "markets", "research", "paper"];
const boards = new Map(); // id -> { def, wrap, root, done }
const views = [];
const enc = encodeURIComponent;

let S = { b: "", s: [] };
let origin = null, originHash = ""; // the tile the panel grew out of
let current = null; // the open view: { hash, ctrl, handle }
let busy = false, busyTimer = 0, arriveTimer = 0;
const scrolls = {}; // board -> page position
const depthScroll = []; // position of each view below the top one

export function registerBoard(id, def) { boards.set(id, { def, wrap: null, root: null, done: false }); }
export function registerView(def) { views.push(def); }

// ------------------------------------------------------------------ addresses
const decode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
const partsOf = (hash) => hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decode);
const boardPath = (id) => boards.get(id)?.def.path || (id === "desk" ? "#/" : `#/${id}`);
const urlOf = (st) => (st.s.length ? st.s[st.s.length - 1] : st.o || boardPath(st.b));

function findView(hash) {
  const parts = partsOf(hash);
  for (const v of views) {
    const params = v.match(parts);
    if (params) return { view: v, params, parts };
  }
  return null;
}

/** What an address means: a view, the new form of an old address, a board (with `old` for a page only the current site has so far), or nothing. */
function parse(hash) {
  const parts = partsOf(hash), [a, b, c] = parts;
  if (!a) return { board: "desk" };
  if (a === "m") {
    const rest = parts.slice(2).map(enc);
    const to = b === "vol" ? enc(c || "volatility") : b === "sectors" || b === "rotation" ? b
      : (b === "sector" || b === "stock") && c ? [b, ...rest].join("/") : "";
    return to ? { redirect: `#/markets/${to}` } : { board: "markets" };
  }
  // addresses of the current site's research pages
  if (a === "strategies") return { redirect: "#/research" };
  if (a === "s") return { redirect: b ? `#/research/s/${parts.slice(1).map(enc).join("/")}` : "#/research" };
  if (a === "history") return { redirect: "#/research/log" };
  if (BOARDS.includes(a) && parts.length === 1) return { board: a };
  if (findView(hash)) return { view: hash, board: BOARDS.includes(a) ? a : "desk" };
  if (a === "paper") return { board: "paper", old: hash };
  return null;
}

// ------------------------------------------------------------------ navigating
function write(st, replace) {
  try { history[replace ? "replaceState" : "pushState"](st, "", urlOf(st)); } catch (e) { console.warn("history", e); }
}

/** Follow an address. `replace`: the browser already made the entry (typed address, location.hash). */
function navigate(hash, originEl = null, { replace = false, instant = false } = {}) {
  let r = parse(hash);
  if (r?.redirect) {
    navigate(r.redirect, originEl, { replace, instant });
    return;
  }
  if (!r) {
    notice("Nothing at this address.");
    r = { board: S.b || "desk" };
    replace = true;
  }
  let st;
  if (r.view) {
    if (S.s[S.s.length - 1] === hash) { if (replace) write(S, true); return; }
    if (!S.s.length) { origin = originEl; originHash = hash; }
    st = { b: S.b, s: [...S.s, hash] };
  } else {
    if (!replace && r.board === S.b && !S.s.length && !S.o && !r.old) {
      scrollTo({ top: 0, behavior: calm() ? "auto" : "smooth" });
      return;
    }
    st = { b: r.board, s: [], ...(r.old ? { o: r.old } : {}) };
  }
  write(st, replace);
  apply(st, { instant });
}

/** What a tap on a tile does; `originEl` is the element that grows. */
export function openView(hash, originEl = null) { navigate(hash, originEl); }

/** Leave `k` levels of views through the history, so Back and Forward stay in step. */
function leave(k) {
  const n = S.s.length;
  if (!n || busy) return;
  const to = { ...S, s: S.s.slice(0, n - k) };
  const direct = () => { busy = false; write(to, true); apply(to); };
  if (history.state?.s?.length !== n) return direct();
  busy = true;
  history.go(-k);
  busyTimer = setTimeout(() => { if (busy) direct(); }, 600);
}
/** Close the panel. */
export function closeView() { leave(S.s.length); }
/** One view back. */
export function backView() { leave(1); }

// ------------------------------------------------------------------ boards
function showBoard(id, animate) {
  const b = boards.get(id);
  if (!b) return;
  if (!b.wrap) {
    b.wrap = document.createElement("div");
    b.wrap.innerHTML = `<section class="board" id="board-${id}" aria-label="${b.def.title}"></section><div class="board-skel" role="status" aria-label="Loading"><i></i><i></i><i></i></div>`;
    b.root = b.wrap.firstElementChild;
    document.getElementById("boards").append(b.wrap);
  }
  boards.forEach((x, k) => { if (x.wrap) x.wrap.hidden = k !== id; });
  setNav(id);
  clearTimeout(arriveTimer);
  boards.forEach((x) => x.root?.classList.remove("arrive"));
  if (animate) {
    void b.root.offsetWidth;
    b.root.classList.add("arrive");
    stagger(b.root);
    arriveTimer = setTimeout(() => b.root.classList.remove("arrive"), 1100);
  }
  if (!b.done) renderBoard(id);
}
const stagger = (root) => root.querySelectorAll(".tile, .lead").forEach((el, i) => el.style.setProperty("--i", Math.min(i, 14)));

async function renderBoard(id) {
  const b = boards.get(id);
  b.done = true;
  b.root.innerHTML = "";
  try {
    await b.def.render(b.root);
    mountViz(b.root);
    stagger(b.root);
    oldLinks();
  } catch (e) {
    console.error(e);
    b.root.innerHTML = failed("Could not load this board.");
  }
}

/** The placeholder link of a board leads to the very page that was asked for. */
function oldLinks() {
  const root = boards.get(S.b)?.root;
  root?.querySelectorAll("[data-old-link]").forEach((a) => {
    const to = `../${S.o}`;
    // not twice: a listed link may already lead there
    a.hidden = !S.o || [...a.parentElement.querySelectorAll("a[href]")].some((x) => x !== a && x.getAttribute("href") === to);
    if (S.o) a.setAttribute("href", to);
  });
}

// ------------------------------------------------------------------ views
/** The element a view grows from, when the one that was tapped is gone. */
function findOrigin(hash) {
  const root = boards.get(S.b)?.root;
  if (!root) return null;
  const links = [...root.querySelectorAll("a[href]")].filter((a) => a.getAttribute("href") === hash);
  const a = links.find((x) => x.classList.contains("tt")) || links[0];
  if (!a) return null;
  return a.classList.contains("rowlink") ? a : a.closest(".tile") || a;
}

function stopView() {
  if (!current) return;
  current.ctrl.abort();
  try { current.handle?.close?.(); } catch (e) { console.warn("view close", e); }
  current = null;
}

function renderView(hash, { dir = 0, title = "" } = {}) {
  stopView();
  const found = findView(hash);
  const el = panelContent({ dir, canBack: S.s.length > 1, title });
  const missing = (message = "Nothing at this address.") => { notice(message); setTimeout(closeView, 0); };
  if (!found) return missing();
  const ctrl = new AbortController();
  const mine = (current = { hash, ctrl, handle: null });
  const here = () => current === mine;
  const ctx = {
    signal: ctrl.signal,
    setHead: (head) => { if (here()) setHead(head); },
    replace: (to) => {
      if (!here()) return;
      mine.hash = to;
      S = { ...S, s: [...S.s.slice(0, -1), to] };
      write(S, true);
    },
    missing: (message) => { if (here()) missing(message); },
  };
  const back = dir < 0 ? depthScroll[S.s.length] : 0;
  const fail = (e) => {
    if (ctrl.signal.aborted) return;
    console.error(e);
    el.innerHTML = failed("Could not load this view.");
  };
  // not awaited: the panel opens while the data is still on its way
  (async () => {
    const opening = found.view.open(el, found.params, ctx);
    mountViz(el);
    const handle = await opening;
    if (ctrl.signal.aborted) return handle?.close?.();
    mine.handle = handle;
    mountViz(el);
    if (back) panelScroll(back);
  })().catch(fail);
}

// ------------------------------------------------------------------ the one place where the screen follows the state
function apply(next, { instant = false } = {}) {
  const prev = S;
  S = next;
  busy = false;
  clearTimeout(busyTimer);
  closeInfo({ focus: false });
  closeMenu({ focus: false });
  const changed = prev.b !== S.b;
  if (changed) {
    if (prev.b) scrolls[prev.b] = scrollY;
    showBoard(S.b, !instant && !S.s.length);
    scrollTo(0, scrolls[S.b] || 0);
  }
  oldLinks();

  const a = prev.s.length, b = S.s.length, top = S.s[b - 1];
  if (!a && !b) return;
  if (!a && b) {
    const from = originHash === top && origin?.isConnected ? origin : findOrigin(top);
    origin = from;
    originHash = top;
    scrolls[S.b] = scrollY;
    showPanel(from, { instant });
    renderView(top, { title: from?.querySelector(".tt, .nm")?.textContent.trim() || "" });
  } else if (a && !b) {
    stopView();
    const to = origin?.isConnected ? origin : findOrigin(prev.s[0]);
    hidePanel(to, { instant, y: changed ? null : scrolls[S.b] });
    origin = null;
    originHash = "";
  } else if (current?.hash !== top || a !== b) {
    if (b > a) depthScroll[a] = panelScroll();
    renderView(top, { dir: b < a ? -1 : 1 });
  }
}

// ------------------------------------------------------------------ start
function onClick(e) {
  if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  if (e.target.closest("[data-retry]")) {
    if (e.target.closest("#pbody")) renderView(S.s[S.s.length - 1]);
    else renderBoard(S.b);
    return;
  }
  const a = e.target.closest("a[href]");
  const href = a?.getAttribute("href");
  if (!href?.startsWith("#") || a.target) return; // "../#/…" is the current site: ordinary navigation
  e.preventDefault();
  navigate(href, a.closest("#menu") ? null : a.classList.contains("rowlink") ? a : a.closest(".tile") || a);
}

function onPop(e) {
  busy = false;
  clearTimeout(busyTimer);
  const st = e.state;
  if (st?.b && Array.isArray(st.s)) apply(st, { instant: !!e.hasUAVisualTransition });
  else navigate(location.hash, null, { replace: true }); // a typed address, or location.hash set by a script
}

export async function startRouter() {
  history.scrollRestoration = "manual"; // each board keeps its own position
  bindPanel({ onClose: closeView, onBack: backView });
  const saved = history.state;
  let hash = location.hash, r = null;
  if (!(saved?.b && boards.has(saved.b) && Array.isArray(saved.s))) {
    r = parse(hash);
    if (r?.redirect) r = parse((hash = r.redirect));
  }
  addEventListener("popstate", onPop);
  document.addEventListener("click", onClick);

  if (!r) {
    if (saved?.b && boards.has(saved.b)) {
      apply({ b: saved.b, s: [], o: saved.o }, { instant: !!saved.s.length });
      if (saved.s.length) apply(saved, { instant: true });
      return;
    }
    notice("Nothing at this address.");
    r = { board: "desk" };
  }
  const base = { b: r.board, s: [], ...(r.old ? { o: r.old } : {}) };
  write(base, true);
  apply(base, { instant: !!r.view });
  if (r.view) {
    // a pasted link: the board goes under the view, so Back closes it
    const st = { b: r.board, s: [hash] };
    write(st, false);
    apply(st, { instant: true });
  }
}
