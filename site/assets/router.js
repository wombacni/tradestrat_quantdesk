// Addresses, boards and full views. history.state = { b: board, s: [hashes of the opened views], d, at },
// so a market opened from the Desk returns to the Desk, also after a reload.
// d: how many of the site's own entries lie below this one (0 on the entry the visitor arrived by).
// at[i]: the d of the entry that shows only the first i views, or null.
// Going back uses history.go only from d down to such an entry, so it never passes the arrival entry; where
// there is none, the current entry is rewritten. So d may be too low, never too high.
import { closeInfo, calm } from "./util.js";
import { mountViz } from "./viz.js";
import { failed } from "./tiles.js";
import { bindPanel, showPanel, hidePanel, panelContent, panelScroll, setHead, setNav, closeMenu, notice } from "./shell.js";

const BOARDS = ["desk", "markets", "research", "paper"];
const boards = new Map(); // id -> { def, wrap, root, done }
const views = [];
const enc = encodeURIComponent;

let S = { b: "", s: [], d: 0, at: [] };
let len = 0; // history.length when last seen: tells a new entry from a step through old ones
let lossy = false; // some entry of ours may have no state (kept in the states as u)
let target = null; // what history.go should arrive at
let origin = null, originHash = ""; // the tile the panel grew out of
let current = null; // the open view: { hash, ctrl, handle }
let busy = false, busyTimer = 0, arriveTimer = 0;
const scrolls = {}; // board -> page position
const depthScroll = []; // position of each view below the top one

export function registerBoard(id, def) { boards.set(id, { def, wrap: null, root: null, done: false }); }
export function registerView(def) { views.push(def); }

// what the swipe between boards (swipe.js) needs: the boards' elements and positions, and two moments
let boardShown = () => {}, boardSlide = null;
export function onBoardShow(fn) { boardShown = fn; } // before another board is shown
export function setBoardSlide(fn) { boardSlide = fn; } // fn(from, to, scroll left behind), after a navigation tap
export const currentBoard = () => S.b;
export const boardScroll = (id) => scrolls[id] || 0;
export const wrapOf = (id) => boards.get(id)?.wrap;
/** Show a board's element without switching to it, drawing it the first time. */
export function peekBoard(id) {
  const b = makeBoard(id);
  b.wrap.hidden = false;
  if (!b.done) renderBoard(id);
  return b.wrap;
}
/** Draw a board that is not shown, laid out at full width but invisible, so that it is ready when wanted. */
export async function warmBoard(id) {
  if (!boards.has(id) || id === S.b) return;
  const b = makeBoard(id);
  if (!b.done) {
    if (b.wrap.hidden) { b.wrap.classList.add("b-warm"); b.wrap.hidden = false; }
    await renderBoard(id);
    // put away again, unless a swipe or a tap has taken it meanwhile
    if (b.wrap.classList.contains("b-warm") && !b.wrap.classList.contains("b-side") && id !== S.b) b.wrap.hidden = true;
    b.wrap.classList.remove("b-warm");
  }
  b.wrap.dataset.drawn = "1";
}

// ------------------------------------------------------------------ addresses
const decode = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
const partsOf = (hash) => hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decode);
const boardPath = (id) => boards.get(id)?.def.path || (id === "desk" ? "#/" : `#/${id}`);
const urlOf = (st) => (st.s.length ? st.s[st.s.length - 1] : boardPath(st.b));

function findView(hash) {
  const parts = partsOf(hash);
  for (const v of views) {
    const params = v.match(parts);
    if (params) return { view: v, params, parts };
  }
  return null;
}

/** What an address means: a view, the new form of an old address, a board, or nothing. */
function parse(hash) {
  const parts = partsOf(hash), [a, b, c] = parts;
  if (!a) return { board: "desk" };
  if (a === "m") {
    const rest = parts.slice(2).map(enc);
    const to = b === "vol" ? enc(c || "volatility") : b === "sectors" || b === "rotation" ? b
      : (b === "sector" || b === "stock") && c ? [b, ...rest].join("/") : "";
    return to ? { redirect: `#/markets/${to}` } : { board: "markets" };
  }
  // addresses of the earlier site's research pages
  if (a === "strategies") return { redirect: "#/research" };
  if (a === "s") return { redirect: b ? `#/research/s/${parts.slice(1).map(enc).join("/")}` : "#/research" };
  if (a === "history") return { redirect: "#/research/log" };
  if (BOARDS.includes(a) && parts.length === 1) return { board: a };
  // a book has one page: anything behind its id leads there (our own account and the extra depot have tabs)
  if (a === "paper" && !["compare", "desk", "extra"].includes(b) && parts.length > 2) return { redirect: `#/paper/${enc(b)}` };
  if (findView(hash)) return { view: hash, board: BOARDS.includes(a) ? a : "desk" };
  return null;
}

// ------------------------------------------------------------------ history
// for each of the n lower stacks, the entry that can be gone back to: only one below d
const below = (at, n, d) => Array.from({ length: n }, (_, i) => (Number.isInteger(at?.[i]) && at[i] >= 0 && at[i] < d ? at[i] : null));
const same = (x, y) => x.b === y.b && x.s.length === y.s.length && x.s.every((h, i) => h === y.s[i]);

/** A history state as used here, or null if it is none of ours. Without a depth (older version) it counts as 0. */
function read(st) {
  if (!(st && boards.has(st.b) && Array.isArray(st.s))) return null;
  if (st.u) lossy = true;
  const d = Number.isInteger(st.d) && st.d > 0 ? st.d : 0;
  return { b: st.b, s: st.s, d, at: below(st.at, st.s.length, d) };
}

function write(st, replace) {
  st.at = below(st.at, st.s.length, st.d);
  try { history[replace ? "replaceState" : "pushState"](lossy ? { ...st, u: 1 } : st, "", urlOf(st)); } catch (e) { console.warn("history", e); }
  len = history.length;
}

// ------------------------------------------------------------------ navigating
/**
 * Follow an address. `made`: the browser already made the entry (typed address, location.hash):
 * { d: its depth, under: the depth of the entry that shows what is on screen }.
 */
function navigate(hash, originEl = null, { made = null, instant = false } = {}) {
  let r = parse(hash);
  if (r?.redirect) {
    navigate(r.redirect, originEl, { made, instant });
    return;
  }
  let replace = !!made;
  if (!r) {
    notice("Nothing at this address.");
    r = { board: S.b || "desk" };
    replace = true;
  }
  const { d, under } = made || (replace ? { d: S.d } : { d: S.d + 1, under: S.d });
  let st;
  if (r.view) {
    if (S.s[S.s.length - 1] === hash) { if (made) { S = { ...S, d }; write(S, true); } return; }
    if (!S.s.length) { origin = originEl; originHash = hash; }
    st = { b: S.b, s: [...S.s, hash], d, at: [...S.at, under] };
  } else {
    if (!replace && r.board === S.b && !S.s.length) {
      scrollTo({ top: 0, behavior: calm() ? "auto" : "smooth" });
      return;
    }
    st = { b: r.board, s: [], d, at: [] };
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
  const to = { b: S.b, s: S.s.slice(0, n - k), d: S.d, at: S.at.slice(0, n - k) };
  const direct = () => { busy = false; write(to, true); apply(to); };
  const j = S.at[n - k], here = read(history.state);
  // nothing of ours to go back to, or the entry is not the one on screen
  if (j == null || !here || here.d !== S.d || !same(here, S)) return direct();
  // a full history (50 entries in Chrome) may have dropped entries in between: look, where the browser can
  const list = globalThis.navigation?.entries?.();
  if (list?.length && list[navigation.currentEntry.index + j - S.d]?.url !== new URL(urlOf(to), location.href).href) return direct();
  busy = true;
  target = { ...to, d: j };
  len = history.length;
  history.go(j - S.d);
  // nothing happened: there is no such entry after all
  busyTimer = setTimeout(() => { if (busy) { to.d = 0; direct(); } }, 600);
}
/** Close the panel. */
export function closeView() { leave(S.s.length); }
/** One view back. */
export function backView() { leave(1); }

// ------------------------------------------------------------------ boards
function makeBoard(id) {
  const b = boards.get(id);
  if (!b.wrap) {
    b.wrap = document.createElement("div");
    b.wrap.innerHTML = `<section class="board" id="board-${id}" aria-label="${b.def.title}"></section><div class="board-skel" role="status" aria-label="Loading"><i></i><i></i><i></i></div>`;
    b.root = b.wrap.firstElementChild;
    b.wrap.hidden = true;
    document.getElementById("boards").append(b.wrap);
  }
  return b;
}

function showBoard(id, animate) {
  if (!boards.has(id)) return;
  boardShown();
  const b = makeBoard(id);
  // a board beside this one stays laid out: moving in or out with a swipe, or parked for the next (swipe.js)
  boards.forEach((x, k) => { if (x.wrap) x.wrap.hidden = k !== id && !x.wrap.matches(".b-side, .b-park"); });
  b.wrap.classList.remove("b-warm", "b-park", "b-rest");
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

async function renderBoard(id, { keep = false } = {}) {
  const b = boards.get(id);
  b.done = true;
  if (!keep) b.root.innerHTML = ""; // drawn again with new figures, the old ones stay until the new are there
  try {
    await b.def.render(b.root);
    mountViz(b.root);
    stagger(b.root);
  } catch (e) {
    console.error(e);
    b.root.innerHTML = failed("Could not load this board.");
  }
}

/** New data are there (fresh.js): the board on screen is drawn again where it stands, the others when they are
    next shown. An open view of the paper accounts too, at its place; any other view keeps its figures until it
    is opened again, so that nothing the reader set there is lost. */
export async function refresh() {
  const y = scrollY;
  boards.forEach((b, id) => {
    if (!b.root || id === S.b) return;
    b.done = false;
    delete b.wrap.dataset.drawn;
  });
  const b = boards.get(S.b);
  if (b?.root) {
    b.root.style.minHeight = `${b.root.offsetHeight}px`;
    await renderBoard(S.b, { keep: true });
    b.root.style.minHeight = "";
    if (scrollY !== y) scrollTo(0, y);
  }
  const top = S.s[S.s.length - 1];
  if (top && current?.hash === top && /^#\/paper\/(?!compare|desk\/trade)/.test(top)) renderView(top, { keep: true, title: document.getElementById("ptitle")?.textContent || "" });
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

function renderView(hash, { dir = 0, title = "", growing = false, keep = false } = {}) {
  const stay = keep ? panelScroll() : 0;
  stopView();
  const found = findView(hash);
  const el = panelContent({ dir, canBack: S.s.length > 1, title });
  const missing = (message = "Nothing at this address.") => {
    notice(message);
    const shown = current?.hash ?? hash; // not if another address has taken its place meanwhile
    setTimeout(() => { if (S.s[S.s.length - 1] === shown) closeView(); }, 0);
  };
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
  const back = keep ? stay : dir < 0 ? depthScroll[S.s.length] : 0;
  const fail = (e) => {
    if (ctrl.signal.aborted) return;
    console.error(e);
    el.innerHTML = failed("Could not load this view.");
  };
  // not awaited: the panel opens while the data is still on its way
  (async () => {
    // a panel that is growing sets off first; it runs on its own while the view is drawn
    if (growing) await new Promise((go) => { requestAnimationFrame(() => setTimeout(go)); setTimeout(go, 120); });
    if (ctrl.signal.aborted) return;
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

  const a = prev.s.length, b = S.s.length, top = S.s[b - 1];
  if (!a && !b) return;
  if (!a && b) {
    const from = originHash === top && origin?.isConnected ? origin : findOrigin(top);
    origin = from;
    originHash = top;
    scrolls[S.b] = scrollY;
    showPanel(from, { instant });
    renderView(top, { title: from?.querySelector(".tt, .nm")?.textContent.trim() || "", growing: !instant && !calm() });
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
  if (!href?.startsWith("#") || a.target) return; // other links: ordinary navigation
  e.preventDefault();
  // a tap on the navigation slides to its board instead of fading in
  const slides = boardSlide && a.closest("#nav") && !S.s.length;
  const from = S.b, y = scrollY;
  navigate(href, a.closest("#menu") ? null : a.classList.contains("rowlink") ? a : a.closest(".tile") || a, { instant: !!slides });
  if (slides && S.b !== from) boardSlide(from, S.b, y);
}

function onPop(e) {
  const st = read(history.state); // the entry we are on; e.state may be of one already left
  const added = history.length - len;
  len = history.length;
  // our own history.go has arrived (a late event of a new address does not count)
  const want = busy && !added && (e.state || !st) ? target : null;
  busy = false;
  clearTimeout(busyTimer);
  const instant = !!e.hasUAVisualTransition;
  if (want) {
    if (st && same(st, want)) return apply(st, { instant });
    // another state than expected: correct it here, never go further
    const to = { ...want, d: st ? st.d : want.d };
    write(to, true);
    return apply(to, { instant });
  }
  if (st) {
    // no state in the event but one on the entry: several entries were made before we saw the first
    if (!e.state && !lossy) { lossy = true; write(st, true); }
    return apply(st, { instant });
  }
  // the browser made this entry (typed address, location.hash): one above the one we were on. Unless the
  // length is unchanged and it may as well be an older entry without a state: then count it as the arrival.
  const d = !added && location.hash === urlOf(S) ? S.d : added || (!lossy && S.d) ? S.d + 1 : 0;
  if (added > 1 || (!added && !S.d)) lossy = true;
  navigate(location.hash, null, { made: { d, under: d > S.d ? S.d : null }, instant });
}

export async function startRouter() {
  history.scrollRestoration = "manual"; // each board keeps its own position
  bindPanel({ onClose: closeView, onBack: backView });
  const saved = read(history.state);
  len = history.length;
  if (saved && saved.d > len - 1) { // a restored or duplicated tab with fewer entries than the state remembers
    saved.d = 0;
    write(saved, true);
  }
  let hash = location.hash, r = null;
  if (!saved) {
    r = parse(hash);
    if (r?.redirect) r = parse((hash = r.redirect));
  }
  addEventListener("popstate", onPop);
  document.addEventListener("click", onClick);

  if (!r) {
    if (saved) {
      apply({ ...saved, s: [], at: [] }, { instant: !!saved.s.length });
      if (saved.s.length) apply(saved, { instant: true });
      return;
    }
    notice("Nothing at this address.");
    r = { board: "desk" };
  }
  const base = { b: r.board, s: [], d: 0, at: [] };
  write(base, true);
  apply(base, { instant: !!r.view });
  if (r.view) {
    // a pasted link: the board goes under the view, so Back closes it
    const st = { b: r.board, s: [hash], d: 1, at: [0] };
    write(st, false);
    apply(st, { instant: true });
  }
}
