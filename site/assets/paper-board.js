// The Paper board: first both accounts side by side, then our own account (desk-account-board.js), the extra depots
// (desk-extra.js), then Alpaca.
// layout() decides which Alpaca tiles exist and where they stand (order of the list: order on the phone); the
// rest draws them. All figures and words come from paper-data.js and desk-account-data.js. Paper money only.
import { registerBoard } from "./router.js";
import { tile } from "./tiles.js";
import { viz, mountViz } from "./viz.js";
import { bookLines } from "./charts.js";
import { esc, isNum, fPct, fSgnPct, dLong, dShort, infoBtn } from "./lab-kit.js";
import {
  loadPaper, PAPER_TAG, bookLabel, shortBook, bookHref, isPending, hasRows, startWord, statusPill, stateOf, closesOf,
  headline, returnsOf, tone, rankList, bookSeries, allSeries, gapOf, investedOf, allFills, accountOf, aboutHtml,
  usd, shares, heldOf, openShares, whenShownAgain, missingText,
} from "./paper-data.js";
import { bookMini, gapRows, workColumns, fillDots } from "./charts-paper.js";
import { addCompareTile } from "./compare.js";
import { namedHtml } from "./tickers.js";
import { liveOf, liveTime } from "./paper-live.js";
import { loadPaperLive, loadDeskAccount, loadDeskExtra } from "./market-data.js";
import { leadOf, loadKinds } from "./desk-account-data.js";
import { overviewTile, deskOverview, deskSection } from "./desk-account-board.js";
import { extraSection } from "./desk-extra.js";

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
  const fills = allFills(d).length > 0; // the account itself stands in the overview above
  const lines = 12 - (gap ? 3 : 0) - (pos ? 3 : 0);
  const bottom = 5 + Math.ceil(n / 6) * 2;
  add("lines", 1, 1, lines, 4, [2, 4]);
  bookTiles(6, 5, 2, 2);
  if (gap) add("gap", 1 + lines, 1, 3, 4, [2, 4]);
  add("work", 1, bottom, 12 - (fills ? 3 : 0), 2, [2, 2]);
  if (fills) add("fills", 10, bottom, 3, 2, [2, 2]);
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

const RUNNING = { lines: linesTile, fills: fillsTile, gap: gapTile, work: workTile, positions: positionsTile };
function tileHtml(state, t, d) {
  if (t.b) return state === "waiting" ? waitingTile(t, d) : bookTile(t, d);
  return state === "waiting" ? sleeveTile(t, d) : RUNNING[t.key](t, d);
}

// ------------------------------------------------------------------ the overview: one tile per account
/** What the Alpaca account shows above: { equity, today, ret, ... }, or null when this build knows no value. */
export function alpacaOverview(d, live) {
  const l = liveOf({ live }), a = accountOf(d), h = heldOf(d);
  if (!l && a.equity == null) return null;
  const equity = l ? l.equity : a.equity, day = h?.asof || a.asof;
  return {
    equity, today: l ? l.today : null, todayWord: !l || l.open ? "Today" : "Last session",
    ret: l && a.initial ? equity / a.initial - 1 : l ? null : a.ret, start: d?.start || null,
    when: l ? liveTime(l) : `${dShort(day)} close`,
    split: l ? [["Stocks", l.positions.reduce((s, p) => s + (p.value || 0), 0)], ["Cash", l.cash]] : h ? [["Stocks", h.invested], ["Cash", h.cash]] : [],
    values: l ? l.course.map((c) => c[1]) : [], base: l ? l.before : null, span: "today",
  };
}

const NO_FILE = { desk: "Our own account is not in this build", alpaca: "The Alpaca account has no value in this build" };

function leadHtml({ d, desk, ours, alpaca }) {
  const h1 = leadOf(ours, alpaca) || (d ? headline(d) : "No paper account in this build.");
  const facts = [ours?.start ? startWord(ours.start) : d?.start ? startWord(d.start) : "", ours ? `new figures about every ${desk.every_minutes ?? 30} minutes` : "", ours ? "" : NO_FILE.desk, alpaca || !(ours || d) ? "" : NO_FILE.alpaca].filter(Boolean);
  return `<div class="lead wide pb-lead">${PAPER_TAG}<h1>${esc(h1)}</h1>${ours || alpaca || d ? `<p class="pb-facts">${facts.map((f) => `<span>${esc(f)}</span>`).join("")}</p>` : ""}</div>`;
}

/** The Alpaca part of the board: heading with the state of its books, then the tiles. */
function alpacaSection(d, live, filled) {
  const { state, tiles } = layout(d);
  if (state === "missing") return `<section class="pb-sec"><header class="pb-h"><h2>Alpaca</h2></header><p class="pb-missing">${liveOf({ live }) ? "The books and their orders are not in this build, only the value of the account." : "The Alpaca books are not in this build."}</p></section>`;
  const facts = [headline(d), state === "running" && d.asof ? `Books: close of ${dLong(d.asof)}.` : "", heldOf(d) ? "" : missingText(d)].filter(Boolean);
  // the one filled tile of the board stands in the overview; without one, the first tile here
  return `<section class="pb-sec" aria-labelledby="pb-alpaca"><header class="pb-h"><h2 id="pb-alpaca">Alpaca</h2>${infoBtn("pb-about", "Paper book")}<p>${esc(facts.join(" "))}</p></header><div class="info" id="pb-about">${aboutHtml(d)}</div>
    <div class="grid pb-${state}">${tiles.map((t, i) => tileHtml(state, { ...t, filled: !filled && !i }, d)).join("")}</div></section>`;
}

/** The whole board as html. d: data/paper.json, live: data/paper_live.json, desk: data/desk_account.json, extra:
 *  data/desk_extra.json by depot id; each may be null. The extra depots belong to our account's build but to none of its sums. */
export function boardHtml({ d = null, live = null, desk = null, extra = null } = {}) {
  const ours = desk && deskOverview(desk), alpaca = alpacaOverview(d, live);
  const two = [ours, alpaca].filter(Boolean).length, w = two === 2 ? 6 : 12;
  const over = two ? `<div class="grid pb-over">${ours ? overviewTile({ ...ours, key: "ours", title: "Our account", href: "#/paper/desk", w, c: 1, filled: true }) : ""}${alpaca ? overviewTile({ ...alpaca, key: "alpaca", title: "Alpaca", href: "#/paper/positions", w, c: two === 2 ? 7 : 1, filled: !ours }) : ""}</div>` : "";
  return `${leadHtml({ d, desk, ours, alpaca })}${over}${desk ? deskSection(desk) : ""}${desk || extra ? extraSection(extra) : ""}${d || alpaca ? alpacaSection(d, live, two > 0) : ""}<section class="pb-sec pb-tests"></section>`;
}

export function initPaperBoard() {
  registerBoard("paper", {
    path: "#/paper",
    title: "Paper",
    async render(root) {
      const load = async () => { const [d, live, desk, extra] = await Promise.all([loadPaper().catch(() => null), loadPaperLive(), loadDeskAccount(), loadDeskExtra(), loadKinds()]); return { d, live, desk, extra }; };
      const parts = (x) => [x.d, x.live, x.desk].filter(Boolean).length;
      const draw = async (x) => {
        root.innerHTML = boardHtml(x);
        await addCompareTile(root.querySelector(".pb-tests")); // backtests: under both accounts, part of neither
        if (parts(x) === 3) return;
        // a load that failed is not for good: try once more when the board is opened again
        whenShownAgain(root, async () => {
          const again = await load();
          if (parts(again) > parts(x)) { await draw(again); mountViz(root); }
        });
      };
      await draw(await load());
    },
  });
}
