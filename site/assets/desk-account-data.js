// Our own paper account as figures and words, without DOM: every reading of data/desk_account.json (schema 1,
// docs/DESK_ACCOUNT.md), the number formats that suit a coin of 0.000004 as well as one of 48,000, and the
// GitHub issue that carries an own trade. Simulated money only.
import { isNum, fSgnPct, dShort, dLong } from "./lab-kit.js";
import { getJSON, isoHome, homeZone, tzParts, HOME_TZ } from "./util.js";

const MINUS = "−";
const en = (v, lo, hi) => v.toLocaleString("en-US", { minimumFractionDigits: lo, maximumFractionDigits: hi });

// ------------------------------------------------------------------ formats
/** Decimals that keep four figures of a price below 1. */
const small = (v) => Math.min(12, 3 - Math.floor(Math.log10(v)));
/** A price: 48,605.5, 240.00, 1.0321, 0.00000412. */
export function fPrice(v) {
  if (!isNum(v)) return "–";
  const a = Math.abs(v);
  const s = a >= 10000 ? en(a, 1, 1) : a >= 10 ? en(a, 2, 2) : a >= 1 ? en(a, 2, 4) : a > 0 ? en(a, 2, small(a)) : "0";
  return (v < 0 ? MINUS : "") + s;
}
/** A quantity: 1,204, 3.5328, 0.002. */
export function fQty(v) {
  if (!isNum(v)) return "–";
  const a = Math.abs(v);
  return (v < 0 ? MINUS : "") + (a >= 1000 ? en(a, 0, 0) : a >= 1 ? en(a, 0, 4) : a > 0 ? en(a, 0, small(a)) : "0");
}
const dollars = (a) => `$${a < 99.995 ? en(a, 2, 2) : en(a, 0, 0)}`;
/** Dollars, with cents below 100: $9,845, $97.56, −$976. */
export const fUsd = (v) => (!isNum(v) ? "–" : `${v <= -0.005 ? MINUS : ""}${dollars(Math.abs(v))}`);
/** Signed dollars: +$2.12, −$61.31. */
export const fUsdSg = (v) => (!isNum(v) ? "–" : Math.abs(v) < 0.005 ? "$0.00" : `${v < 0 ? MINUS : "+"}${dollars(Math.abs(v))}`);

/** The day of an instant in Berlin, YYYY-MM-DD. */
export function homeDay(iso) {
  const p = tzParts(Date.parse(iso), HOME_TZ);
  return `${p.y}-${String(p.mo).padStart(2, "0")}-${String(p.d).padStart(2, "0")}`;
}
/** "20:37 CET", with the day when it is not today. */
export function whenText(iso, now = Date.now()) {
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return "–";
  const day = homeDay(iso);
  return `${day === homeDay(new Date(now).toISOString()) ? "" : `${dShort(day)}, `}${isoHome(iso)} ${homeZone(ms)}`;
}

// ------------------------------------------------------------------ the account and its books
export const deskHref = (id = "", tab = "") => `#/paper/desk${id ? `/${encodeURIComponent(id)}` : ""}${tab ? `/${tab}` : ""}`;
export const tradeHref = (side = "", symbol = "", kind = "") =>
  `#/paper/desk/trade${[side, symbol, kind].filter(Boolean).map((x) => `/${encodeURIComponent(x)}`).join("")}`;
export const KIND_WORD = { stocks: "Stocks", coins: "Coins", own: "Your own trades" };
/** What the tab "Rules" says about the first days (owner, 28 Dec 2026: not in the heading, not under the chart). */
export const AFTERWARDS = "The days from 22 to 28 December 2026 were computed afterwards, with rules that were fixed before.";

export const bookOf = (d, id) => (d?.books || []).find((b) => b.id === id) || null;
export const ownBook = (d) => (d?.books || []).find((b) => b.kind === "own") || null;
/** The time of the newest prices in the account. */
export const asofOf = (x) => x.asof || (x.books || []).map((b) => b.asof).filter(Boolean).sort().at(-1) || x.generated;
/** Money long, short (negative) and in cash; for the account the sum of its books. */
export function splitOf(x) {
  const books = x.books || [x], sum = (k) => books.reduce((s, b) => s + (isNum(b[k]) ? b[k] : 0), 0);
  return { long: sum("long"), short: sum("short_"), cash: isNum(x.cash) ? x.cash : sum("cash") };
}
/** All positions, each with its book, the largest first. */
export const positionsOf = (x) => (x.books || [x]).flatMap((b) => (b.positions || []).map((p) => ({ ...p, book: b })))
  .sort((p, q) => Math.abs(q.value || 0) - Math.abs(p.value || 0));
/** All trades, each with its book, newest first. */
export const tradesOf = (x) => (x.books || [x]).flatMap((b) => (b.trades || []).map((t) => ({ ...t, book: b })))
  .sort((p, q) => String(q.time).localeCompare(String(p.time)));
export const waitingOf = (x) => (x.books || [x]).flatMap((b) => (b.waiting || []).map((t) => ({ ...t, book: b })));

/** How many open positions of a book, or of all books of the account, stand above and below their entry: { up, down, flat, n, upUsd, downUsd }, null without any.
 *  Less than a hundredth of a percent either way is neither. */
export function winLoss(x) {
  const out = { up: 0, down: 0, flat: 0, n: 0, upUsd: 0, downUsd: 0 };
  for (const p of positionsOf(x)) {
    if (!isNum(p.pnl)) continue;
    const k = p.pnl >= 5e-5 ? "up" : p.pnl <= -5e-5 ? "down" : "flat";
    out[k]++; out.n++;
    if (k !== "flat") out[`${k}Usd`] += p.pnl_usd || 0;
  }
  return out.n ? out : null;
}
/** Shares of a whole in full percent that add up to 100: the largest remainders are rounded up. */
export function wholePercents(parts) {
  const sum = parts.reduce((a, v) => a + v, 0);
  if (!sum) return parts.map(() => 0);
  const exact = parts.map((v) => (v / sum) * 100), out = exact.map(Math.floor);
  const order = exact.map((v, i) => [v - out[i], i]).sort((a, b) => b[0] - a[0]);
  for (let k = 0, left = 100 - out.reduce((a, v) => a + v, 0); k < left; k++) out[order[k][1]]++;
  return out;
}

/** Return against the benchmark over the same days, or null. */
export const aheadOf = (b) => (isNum(b.ret) && isNum(b.bench_ret) ? b.ret - b.bench_ret : null);

/**
 * Daily values with the figure of now as the last point, so that the line ends at the number beside it:
 * { dates, value: [return since the start], bench: [...] | null }.
 */
export function sinceStart(x) {
  const rows = (x.daily || []).filter((r) => isNum(r[1])), first = isNum(x.initial) ? x.initial : rows[0]?.[1];
  if (!rows.length || !first) return { dates: [], value: [], bench: null };
  const own = new Map(rows.map(([d, v]) => [d, v / first - 1]));
  const k = (x.bench || []).filter((r) => isNum(r[1]));
  const bench = new Map(k.map(([d, v]) => [d, v / k[0][1] - 1]));
  const today = asofOf(x) ? homeDay(asofOf(x)) : rows.at(-1)[0];
  if (today >= rows.at(-1)[0]) {
    if (isNum(x.ret)) own.set(today, x.ret);
    if (k.length && isNum(x.bench_ret)) bench.set(today, x.bench_ret);
  }
  const dates = [...new Set([...own.keys(), ...bench.keys()])].sort();
  const on = (m) => dates.map((d) => m.get(d) ?? null);
  return { dates, value: on(own), bench: k.length ? on(bench) : null };
}
/** Today's values as returns against the last daily close: { times: [ISO], value }. */
export function duringToday(x) {
  const rows = (x.course || []).filter((r) => isNum(r[1])), base = isNum(x.before) ? x.before : rows[0]?.[1];
  return !base ? { times: [], value: [] } : { times: rows.map((r) => r[0]), value: rows.map((r) => r[1] / base - 1) };
}
/** Several lines on one axis: a value keeps until the next one of its own line; nothing before its first or after its last. */
export function onOneAxis(lines) {
  const x = [...new Set(lines.flatMap((l) => l.x))].sort();
  return {
    x,
    values: lines.map((l) => {
      const at = new Map(l.x.map((t, i) => [t, l.v[i]])), end = l.x.at(-1);
      let last = null;
      return x.map((t) => { if (isNum(at.get(t))) last = at.get(t); return t > end ? null : last; });
    }),
  };
}

/** "up 0.79%", "down 0.69%", "unchanged". */
export const upDown = (v, d = 2) => { const s = fSgnPct(v, d); return s === `${(0).toFixed(d)}%` ? "unchanged" : `${v > 0 ? "up" : "down"} ${s.slice(1)}`; };
/**
 * The sentence above the Paper board (plain text), true for whatever is there. `desk` and `alpaca`:
 * { ret (since the start) | null, today | null, start } or null when this build has no such account.
 */
export function leadOf(desk, alpaca) {
  const has = (a) => a && (isNum(a.ret) || isNum(a.today));
  const word = (a) => (isNum(a.ret) ? `${upDown(a.ret)} since the start` : `${upDown(a.today)} today`);
  if (has(desk) && has(alpaca)) {
    if (!isNum(desk.ret) || !isNum(alpaca.ret)) return `Our account is ${word(desk)}, the Alpaca account ${word(alpaca)}.`;
    return desk.start && desk.start === alpaca.start
      ? `Since ${dLong(desk.start).replace(/ \d{4}$/, "")}, our account is ${upDown(desk.ret)} and Alpaca ${upDown(alpaca.ret)}.`
      : `Since their starts, our account is ${upDown(desk.ret)} and Alpaca ${upDown(alpaca.ret)}.`;
  }
  if (has(desk)) return `Our account is ${word(desk)}.`;
  if (has(alpaca)) return `The Alpaca account is ${word(alpaca)}.`;
  return "";
}

// ------------------------------------------------------------------ an own trade
const REPO = "https://github.com/wombacni/tradestrat_quantdesk";
export const SIDES = [["buy", "Buy"], ["sell", "Sell"], ["close", "Close"]];
export const KINDS = [["stock", "Stock"], ["coin", "Coin"]];
export const MOST = 1e6; // dollars: a slip of the finger, not a trade
/** "nvda " -> "NVDA"; "" when it cannot be a symbol. */
export function cleanSymbol(s, kind = "stock") {
  const t = String(s ?? "").trim().toUpperCase();
  return (kind === "coin" ? /^[A-Z0-9]{1,15}$/ : /^[A-Z][A-Z0-9]{0,5}([.-][A-Z]{1,2})?$/).test(t) ? t : "";
}
/** Whole dollars from "1500", "1,500", "1.500" or "$1 500"; null for anything else, also for cents
 *  ("1500,50"): a wrong guess would be a hundred times the trade. */
export function cleanUsd(s) {
  const t = String(s ?? "").trim().replace(/^\$\s*/, "");
  if (!/^\d+$/.test(t) && !/^\d{1,3}([.,  ’']\d{3})+$/.test(t)) return null;
  const v = Number(t.replace(/\D/g, ""));
  return v > 0 ? v : null;
}
/** What is wrong with an entry: { symbol?, usd? }, each a short sentence; empty when it can be sent. */
export function problemsOf({ symbol, kind, side, usd }, held = []) {
  const out = {}, s = cleanSymbol(symbol, kind);
  if (!String(symbol ?? "").trim()) out.symbol = side === "close" ? "Choose a position." : "Enter a symbol.";
  else if (!s) out.symbol = kind === "coin" ? "Letters and digits only, for example BTC." : "This does not look like a US symbol, for example NVDA.";
  else if (side === "close" && !held.some((p) => p.symbol === s)) out.symbol = `There is no open position in ${s}.`;
  if (side !== "close") {
    const v = cleanUsd(usd);
    if (!String(usd ?? "").trim()) out.usd = "Enter an amount.";
    else if (v == null) out.usd = "Whole dollars only, for example 1500.";
    else if (v > MOST) out.usd = "At most $1,000,000 for one trade.";
  }
  return out;
}
/** Title and body as the workflow reads them. */
export function issueOf({ symbol, kind, side, usd }) {
  const s = cleanSymbol(symbol, kind), amount = side === "close" ? "all" : String(cleanUsd(usd));
  return { title: `Desk trade: ${side} ${s} ${amount}`, body: `symbol: ${s}\nkind: ${kind}\nside: ${side}\nusd: ${amount}` };
}
/** How many letters apart two words are, two swapped neighbours counting as one; anything beyond 1 is 2. */
function apart(a, b) {
  if (a === b) return 0;
  if (Math.abs(a.length - b.length) > 1) return 2;
  let i = 0;
  while (i < a.length && a[i] === b[i]) i++;
  const x = a.slice(i), y = b.slice(i);
  return x.slice(1) === y.slice(1) || x.slice(1) === y || x === y.slice(1) || (x[0] === y[1] && x[1] === y[0] && x.slice(2) === y.slice(2)) ? 1 : 2;
}
/** What may have been meant by a symbol nobody here knows: [{ symbol, name }], the company's name counts too
 *  ("NVDIA", "Microsoft"). Empty for a known symbol and for less than four letters. */
export function guesses(symbol, kind = "stock") {
  const q = String(symbol ?? "").trim().toUpperCase();
  if (q.length < 4 || kinds[q]) return [];
  const out = [];
  for (const [s, e] of Object.entries(kinds)) {
    if ((e.kind === "crypto") !== (kind === "coin") || !["stock", "etf", "crypto"].includes(e.kind)) continue;
    const word = String(e.name || "").toUpperCase().split(/[^A-Z0-9]+/)[0];
    const byName = word.length < 4 ? 2 : word.startsWith(q) ? 0 : apart(q, word), far = Math.min(byName, apart(q, s) + 0.5);
    if (far < 2) out.push({ symbol: s, name: e.name || "", far });
  }
  return out.sort((a, b) => a.far - b.far || a.symbol.length - b.symbol.length).slice(0, 3).map(({ symbol: s, name }) => ({ symbol: s, name }));
}
export function issueUrl(trade) {
  const { title, body } = issueOf(trade);
  return `${REPO}/issues/new?title=${encodeURIComponent(title)}&body=${encodeURIComponent(body)}`;
}
/** Money left for new positions: together they may be at most the money of the book (config/desk_account.yaml). */
export const roomOf = (b) => { const s = splitOf(b); return Math.max(0, (b.equity || 0) - s.long - Math.abs(s.short)); };

let kinds = {};
/** The kinds of names.json ("stock", "etf", "crypto", ...), once. Never rejects. */
export const loadKinds = () => getJSON("data/names.json").then((d) => { kinds = d?.names || {}; }).catch(() => {});
export const kindInNames = (symbol) => kinds[symbol]?.kind || "";
/** What a position or trade stands for: its own name, else that of names.json, but never a stock's for a coin
 *  that shares its letters (O, PUMP). "" when nothing fits. */
export function nameFor(x) {
  const e = kinds[x.symbol];
  return x.name || (e?.name && !strange(x) ? e.name : "");
}
/** True when names.json speaks of something else under these letters: then the symbol gets no explanation. */
export function strange(x) {
  const known = kinds[x.symbol]?.kind, coin = x.kind ? x.kind === "coin" : x.book?.kind === "coins" ? true : x.book?.kind === "stocks" ? false : null;
  return !!known && coin != null && (known === "crypto") !== coin;
}
/** "28 Dec, 20:00 CET: ..." or "4 Jan: ..." of the next decision, "" without one. */
export const nextText = (n) => (!n ? "" : `${n.at ? whenDay(n.at) : dShort(n.date)}: ${n.what}`);
const whenDay = (iso) => `${dShort(homeDay(iso))}, ${isoHome(iso)} ${homeZone(Date.parse(iso))}`;
/** Stock or coin: what the position says, else what the names say (`names(symbol)` -> kind), else the coin book. */
export function kindOf(p, d, names = () => "") {
  if (p.kind === "stock" || p.kind === "coin") return p.kind;
  const known = names(p.symbol);
  if (known) return known === "crypto" ? "coin" : "stock";
  return (d?.books || []).some((b) => b.kind === "coins" && (b.positions || []).some((x) => x.symbol === p.symbol)) ? "coin" : "stock";
}
