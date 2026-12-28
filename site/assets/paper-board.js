// The Paper board. layout() decides which tiles exist and where they stand (order of the list: order on the
// phone); the rest draws them. All figures and words come from paper-data.js. Paper money only.
import { registerBoard } from "./router.js";
import { tile } from "./tiles.js";
import { viz, mountViz } from "./viz.js";
import { bookLines } from "./charts.js";
import { esc, isNum, fPct, fSgnPct, dLong, dShort, infoBtn } from "./lab-kit.js";
import {
  loadPaper, PAPER_TAG, bookLabel, shortBook, bookHref, isPending, hasRows, startWord, statusPill, stateOf, closesOf,
  headline, returnsOf, tone, rankList, bookSeries, allSeries, gapOf, investedOf, allFills, accountOf, aboutHtml,
  usd, shares, heldOf, openShares, whenShownAgain,
} from "./paper-data.js";
import { bookMini, gapRows, workColumns, fillDots } from "./charts-paper.js";
import { missingText } from "./paper-data.js";
import { addCompareTile } from "./compare.js";
import { namedHtml } from "./tickers.js";
import { liveOf, liveTime } from "./paper-live.js";

// ------------------------------------------------------------------ layout
/** `n` tiles in rows of at most `per`, each row sharing the 12 columns out: [{ c, row, w }]. */
function share(n, per) {
  const rows = Math.ceil(n / per), out = [];
  for (let r = 0; r < rows; r++) {
    const k = Math.floor(n / rows) + (r < n % rows ? 1 : 0);
    let c = 1;
    for (let i = 0; i < k; i++) {
      const w = Math.floor(12 / k) + (i < 12 % k ? 1 : 0);
      out.push({ c, row: r, w });
      c += w;
    }
  }
  return out;
}

/**
 * Which tiles the board has: { state, tiles: [{ key, b?, at: [column, half row], w, h, phone: [columns of 2, half rows] }] }.
 * Every laptop row sums to 12 columns and every phone row to 2.
 */
export function layout(d) {
  const state = stateOf(d), tiles = [];
  if (state === "missing") return { state, tiles };
  const books = d.books, n = books.length;
  const add = (key, c, r, w, h, phone, b) => tiles.push({ key, at: [c, r], w, h, phone, ...(b ? { b } : {}) });
  const bookTiles = (per, row, h, ph) => share(n, per).forEach((p, i) =>
    add(`book-${books[i].id}`, p.c, row + p.row * h, p.w, h, [n % 2 && i === n - 1 ? 2 : 1, ph], books[i]));

  if (state === "waiting") {
    const parts = books.every((b) => isNum(b.sleeve) && b.sleeve > 0);
    if (parts) add("account", 1, 1, 12, 2, [2, 2]);
    bookTiles(3, parts ? 3 : 1, 2, 2);
    return { state, tiles };
  }

  const acc = accountOf(d);
  const gap = books.some((b) => gapOf(b)), pos = !!heldOf(d) || acc.unallocated.length > 0;
  const money = acc.equity != null, fills = allFills(d).length > 0;
  const lines = 12 - (gap ? 3 : 0) - (pos ? 3 : 0);
  const bottom = 5 + Math.ceil(n / 6) * 2;
  const half = money && fills ? 1 : 2; // on the phone
  add("lines", 1, 1, lines, 4, [2, 4]);
  if (money) add("account", 1, bottom, 3, 2, [half, 2]);
  if (fills) add("fills", 10, bottom, 3, 2, [half, 2]);
  bookTiles(6, 5, 2, 2);
  if (gap) add("gap", 1 + lines, 1, 3, 4, [2, 4]);
  add("work", money ? 4 : 1, bottom, 12 - (money ? 3 : 0) - (fills ? 3 : 0), 2, [2, 2]);
  if (pos) add("positions", 10, 1, 3, 4, [2, 4]);
  return { state, tiles };
}

// ------------------------------------------------------------------ pieces
const WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];
const word = (n) => WORDS[n] || String(n);
const KIND = { ndx_momentum: "Momentum", rotation: "Rotation", etf_reversal: "Reversal", portfolio: "Mix of three" };
const named = (b) => ({ label: bookLabel(b), name: shortBook(b.name) });

/** A tile at the place layout() gave it. */
function put(t, opts) {
  const cls = [opts.cls, t.filled ? "signal" : ""].filter(Boolean).join(" ");
  return tile({ ...opts, cls, key: t.key, at: t.at, phone: t.phone }).replace(/--w:\d+;--h:\d+/, `--w:${t.w};--h:${t.h}`);
}

function costOf(b) {
  const c = b.model?.cost_bps;
  const v = (typeof c === "object" && c ? Object.values(c) : [c]).filter(isNum);
  if (!v.length) return "";
  const lo = Math.min(...v), hi = Math.max(...v);
  return `${lo === hi ? lo : `${lo}–${hi}`} bp cost`;
}

// ------------------------------------------------------------------ before the first close
function sleeveTile(t, d) {
  const books = d.books, total = books.reduce((s, b) => s + b.sleeve, 0);
  const equal = books.every((b) => Math.abs(b.sleeve - books[0].sleeve) < 1e-6);
  const said = `One account, ${word(books.length).toLowerCase()}${equal ? " equal" : ""} ${books.length === 1 ? "part" : "parts"}`;
  const ok = d.approval && isNum(d.approval.approved_books) && isNum(d.approval.books) ? `${d.approval.approved_books} of ${d.approval.books} approved` : "";
  const label = `${said}, paper money: ${books.map((b) => `${bookLabel(b)} ${fPct(b.sleeve / Math.max(1, total), 1)}`).join(", ")}${ok ? `. ${ok}` : ""}`;
  const cols = books.map((b) => `${b.sleeve}fr`).join(" ");
  return put(t, {
    title: "Account", size: "wide", cls: "high",
    right: ok ? `<span class="mono${d.approval.approved_books < d.approval.books ? " note" : ""}">${ok}</span>` : "",
    body: `<div class="pb-split" role="img" aria-label="${esc(label)}"><p>${said}</p>
      <div class="pb-bar">${books.map((b) => `<i style="flex:${b.sleeve}"></i>`).join("")}</div>
      <ul style="--cols:${cols}">${books.map((b) => `<li>${esc(bookLabel(b))}</li>`).join("")}</ul></div>`,
  });
}

function waitingTile(t, d) {
  const b = t.b, short = shortBook(b.name), kind = KIND[b.type] || "";
  // a title of at most three words ("S&P 500" is one name)
  const long = short.replace("S&P 500", "S&P500").split(" ").length > 3 ? bookLabel(b) : short;
  const all = d.books.every((x) => isNum(x.sleeve));
  const part = isNum(b.sleeve) ? `${fPct(b.sleeve, 1)} of account` : "";
  const cost = costOf(b);
  const bench = b.benchmark ? `vs ${esc(b.benchmark)}` : "";
  const label = [`${short}, paper money`, b.benchmark ? `against ${b.benchmark}` : "", kind, part, cost, b.approval ? `version ${b.version ?? 1}, ${isPending(b) ? "awaiting approval" : "active"}` : ""].filter(Boolean).join(", ");
  return put(t, {
    title: "__", size: "medium", href: bookHref(b), label, right: bench,
    body: `<div class="pb-wait">
      ${kind ? `<p class="pb-kind">${kind}</p>` : ""}
      ${all ? `<div class="pb-seg" aria-hidden="true">${d.books.map((x) => `<i${x === b ? ' class="on"' : ""} style="flex:${x.sleeve}"></i>`).join("")}</div>` : ""}
      ${part || cost ? `<p class="pb-meta">${part ? `<span>${part}</span>` : ""}${cost ? `<span>${cost}</span>` : ""}</p>` : ""}
      ${b.approval ? `<p class="pb-pill">${statusPill(b)}</p>` : ""}</div>`,
  }).replace(">__</a>", `><span class="w-long">${esc(long)}</span><span class="w-short">${esc(bookLabel(b))}</span></a>`);
}

// ------------------------------------------------------------------ running
function linesTile(t, d) {
  const days = closesOf(d), title = `${word(d.books.length)} rule ${d.books.length === 1 ? "set" : "sets"}`;
  const said = d.books.map((b) => {
    const r = returnsOf(b);
    return r.model == null ? `${bookLabel(b)} no close yet` : `${bookLabel(b)} ${fSgnPct(r.model, 2)}${r.ahead ? ", ahead of its benchmark" : ""}`;
  }).join("; ");
  let body;
  if (days < 2) body = rankList(d.books);
  else {
    const { dates, books } = allSeries(d);
    // a line needs two closes; every other book is named below with its figure
    const long = books.filter(({ values }) => values.filter(isNum).length >= 2);
    const list = long.map(({ b, values }) => ({ dates, values, label: bookLabel(b), ahead: returnsOf(b).ahead }));
    const drawn = new Set(long.map(({ b }) => b));
    const rest = d.books.filter((b) => !drawn.has(b)).map((b) => {
      const v = returnsOf(b).model;
      return `<span>${esc(bookLabel(b))} ${v == null ? "no close yet" : `<b class="mono ${tone(v)}">${fSgnPct(v, 2)}</b>`}</span>`;
    });
    body = `${viz((w, h) => bookLines(w, h, list))}${rest.length ? `<p class="pb-small pb-rest">${rest.join("")}</p>` : ""}<p class="pb-small">Bold: ahead of its benchmark</p>`;
  }
  body += '<p class="pb-small">Model: what each set earns if every order fills. Not the account.</p>';
  return put(t, {
    title, size: "large", href: "#/paper/performance", right: `<span class="mono">model · day ${days}</span>`,
    label: `${title}, paper money, day ${days}. Model return since start: ${said}`,
    body,
  });
}

/** The account now, when this build could read it; else the record of the last close. */
function accountNowTile(t, l) {
  const at = liveTime(l), stocks = l.positions.reduce((s, p) => s + (p.value || 0), 0), word = l.open ? "today" : "last session";
  return put(t, {
    title: "Account", size: "half", cls: "high", href: "#/paper/positions",
    right: `<span class="mono">${at}</span>`,
    label: `Paper account, read ${at}: ${usd(l.equity)}, ${word} ${fSgnPct(l.today, 2)}. Stocks ${usd(stocks)}, cash ${usd(l.cash)}`,
    body: `<div class="pb-money"><p class="pb-equity mono">${usd(l.equity)}</p><p class="mono ${tone(l.today)}">${fSgnPct(l.today, 2)} <small class="pb-of">${word}</small></p><p class="pb-small">Stocks ${usd(stocks)}<br>Cash ${usd(l.cash)}</p></div>`,
  });
}

function accountTile(t, d) {
  if (liveOf(d)) return accountNowTile(t, liveOf(d));
  const a = accountOf(d), h = heldOf(d);
  const day = h?.asof || a.asof;
  const split = h ? `Stocks ${usd(h.invested)} · cash ${usd(h.cash)}` : "";
  return put(t, {
    title: "Account", size: "half", cls: "high", href: "#/paper/positions",
    right: day ? `<span class="mono">${dShort(day)} close</span>` : "",
    label: `Paper account at the close of ${dLong(day)}: ${usd(a.equity)}${a.ret == null ? "" : `, ${fSgnPct(a.ret, 2)} since the start`}${h ? `. ${split}` : ""}`,
    body: `<div class="pb-money"><p class="pb-equity mono">${usd(a.equity)}</p>${a.ret == null ? "" : `<p class="mono ${tone(a.ret)}">${fSgnPct(a.ret, 2)}</p>`}${h ? `<p class="pb-small">Stocks ${usd(h.invested)}<br>Cash ${usd(h.cash)}</p>` : ""}</div>`,
  });
}

function fillsTile(t, d) {
  const all = allFills(d), values = all.map((f) => f.slippage_bp).filter(isNum);
  const missing = all.length - values.length;
  return put(t, {
    title: "Fills", size: "half", href: "#/paper/fills", right: `<span class="mono">${all.length}</span>`,
    label: `Fills: ${all.length} ${all.length === 1 ? "booking" : "bookings"}, slippage against the official close${values.length ? ` from ${Math.min(...values).toFixed(1)} to ${Math.max(...values).toFixed(1)} basis points` : ""}${missing ? `; ${missing} without a figure, not drawn` : ""}`,
    body: viz((w, h) => fillDots(w, h, values)) + (missing ? `<p class="pb-small">${missing} without figure</p>` : ""),
  });
}

function bookTile(t, d) {
  const b = t.b, r = returnsOf(b), closed = hasRows(b) && r.model != null;
  const wait = isPending(b);
  const label = [
    `${bookLabel(b)}, paper money`,
    closed ? `model ${fSgnPct(r.model, 2)} since the start` : "no close yet",
    closed && r.benchmark != null ? `${b.benchmark} ${fSgnPct(r.benchmark, 2)}` : b.benchmark ? `against ${b.benchmark}` : "",
    wait ? "awaiting approval" : "",
  ].filter(Boolean).join(", ");
  const series = closed && b.model.nav.length >= 2 ? bookSeries(b) : null;
  const fig = closed ? `<p class="px mono ${tone(r.model)}">${fSgnPct(r.model, 2)}<small class="pb-of">model</small></p>` : "";
  const waiting = openShares(d, b.id);
  // one close: no line yet, the two figures instead
  const one = `<div class="pb-one">${fig}${b.benchmark ? `<p class="pb-bench mono">${esc(b.benchmark)} ${fSgnPct(r.benchmark, 2)}</p>` : ""}</div>`;
  return put(t, {
    title: bookLabel(b), size: "small", cls: "idx pb-book", href: bookHref(b), label,
    right: b.benchmark ? `vs ${esc(b.benchmark)}` : "",
    body: (series ? `${viz((w, h) => bookMini(w, h, series))}${fig}`
      : closed ? one : `<p class="pb-none">no close yet</p>`) + (waiting ? `<p class="pb-small note">${shares(waiting)} unfilled</p>` : "") +
      (wait ? '<p class="pb-small note">awaiting approval</p>' : ""),
  });
}

function gapTile(t, d) {
  const rows = d.books.map((b) => {
    const g = gapOf(b);
    return { ...named(b), model: g?.model ?? null, alpaca: g?.alpaca ?? null, shortfall: g?.shortfall ?? null };
  });
  const said = rows.map((r) => (r.shortfall == null ? `${r.label} no fills` : `${r.label} model ${fSgnPct(r.model, 2)}, account ${fSgnPct(r.alpaca, 2)}, shortfall ${fSgnPct(r.shortfall, 2)}`)).join("; ");
  return put(t, {
    title: "Model against account", size: "medium", href: "#/paper/shortfall",
    label: `Model against account, account minus model: ${said}`,
    body: `${viz((w, h) => gapRows(w, h, rows))}<p class="pb-key"><span><i></i>model</span><span><i class="o"></i>account</span></p>`,
  });
}

function workTile(t, d) {
  const items = d.books.map((b) => ({ ...named(b), ...investedOf(b) }));
  const model = items.every((x) => x.alpaca == null);
  const said = items.map((x) => {
    const v = x.alpaca ?? x.model;
    return `${x.label} ${v == null ? "no close yet" : `${fPct(v, 0)} ${x.alpaca != null ? "account" : "model"}`}`;
  }).join(", ");
  return put(t, {
    title: "Money at work", size: "wide", href: "#/paper/shortfall", right: model ? "model" : "account",
    label: `Money at work, share of each book that is invested: ${said}`,
    body: viz((w, h) => workColumns(w, h, items)),
  });
}

const HELD_ROWS = 6;
/** What the account holds (broker record), never the targets: those stand in the view, marked as model. */
function positionsTile(t, d) {
  const a = accountOf(d), h = heldOf(d), rows = h?.rows || [];
  const un = a.unallocated.length, waiting = d.account?.open?.shares || 0;
  const said = rows.map((p) => `${p.symbol} ${shares(p.qty)}, ${usd(p.value)}`).join("; ");
  const list = rows.slice(0, HELD_ROWS).map((p) => `<li>${namedHtml(p.symbol)}<span class="mono">${p.qty.toLocaleString("en-US")} sh</span><span class="mono">${usd(p.value)}</span></li>`).join("");
  return put(t, {
    title: "In the account", size: "medium", cls: "deep", href: "#/paper/positions",
    right: `<span class="mono">${rows.length}</span> ${rows.length === 1 ? "stock" : "stocks"}`,
    label: `Held in the paper account at the close of ${dLong(h?.asof || a.asof)}: ${said || "no stock"}${waiting ? `. ${shares(waiting)} ordered and not filled` : ""}${un ? `. ${un} unallocated` : ""}`,
    body: `<div class="pb-held">${rows.length ? `<ul>${list}</ul>` : "<p>No stock held.</p>"}${rows.length > HELD_ROWS ? `<p class="pb-small">and ${rows.length - HELD_ROWS} more</p>` : ""}` +
      `${waiting ? `<p class="pb-small note">${shares(waiting)} ordered, not filled</p>` : ""}${un ? `<p class="pb-small down">${un} unallocated</p>` : ""}</div>`,
  });
}

const RUNNING = { lines: linesTile, account: accountTile, fills: fillsTile, gap: gapTile, work: workTile, positions: positionsTile };
function tileHtml(state, t, d) {
  if (t.b) return state === "waiting" ? waitingTile(t, d) : bookTile(t, d);
  return state === "waiting" ? sleeveTile(t, d) : RUNNING[t.key](t, d);
}

// ------------------------------------------------------------------ the board
function leadHtml(d, state) {
  const h1 = `<h1>${esc(headline(d))}</h1>`;
  if (state === "missing") return `<div class="lead wide pb-lead">${PAPER_TAG}${h1}</div>`;
  const facts = [d.start ? startWord(d.start) : "", state === "running" && d.asof ? (liveOf(d) ? `books: close of ${dLong(d.asof)}; account: ${liveTime(liveOf(d))}` : `figures of the close of ${dLong(d.asof)}, not live`) : "", heldOf(d) ? "" : missingText(d)].filter(Boolean);
  return `<div class="lead wide pb-lead">${PAPER_TAG}${h1}
    <p class="pb-facts">${facts.map((f) => `<span>${esc(f)}</span>`).join("")}${infoBtn("pb-about", "Paper book")}</p>
    <div class="info" id="pb-about">${aboutHtml(d)}</div></div>`;
}

/** The whole board as html; `d` is data/paper.json or null. */
export function boardHtml(d) {
  const { state, tiles } = layout(d);
  if (state === "missing") return `${leadHtml(d, state)}<p class="pb-missing">No paper book in this build.</p>`;
  // the one filled tile: the account; where a build has no account figures, the board's first tile
  const filled = tiles.some((t) => t.key === "account") ? "account" : tiles[0]?.key;
  return `${leadHtml(d, state)}<div class="grid pb-${state}">${tiles.map((t) => tileHtml(state, { ...t, filled: t.key === filled }, d)).join("")}</div>`;
}

export function initPaperBoard() {
  registerBoard("paper", {
    path: "#/paper",
    title: "Paper",
    async render(root) {
      const d = await loadPaper().catch(() => null);
      root.innerHTML = boardHtml(d);
      await addCompareTile(root);
      // a load that failed is not for good: try once more when the board is opened again
      if (!d) whenShownAgain(root, async () => { await this.render(root); mountViz(root); });
    },
  });
}
