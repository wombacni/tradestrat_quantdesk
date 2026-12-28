// Own trades on their way: what the owner has just sent, and what GitHub has taken but no build has booked yet.
// The page is built anew for every trade, which takes a few minutes; until then the public list of own trades
// (history/desk/own_orders.csv) says what has arrived. Read without a login and at most once a minute; when it
// cannot be read the account shows as built. Loads without a DOM (tests/test_site_desk_account.py).
const LIST = "https://api.github.com/repos/wombacni/tradestrat_quantdesk/contents/history/desk/own_orders.csv?ref=main";
const KEY = "qd-sent"; // trades sent from this browser
const HOLD = 10 * 60e3; // ms: a trade that has not arrived by then was never created on GitHub
const WAIT = 1500; // ms the page waits for the list; later it is there for the next drawing
const AGAIN = 60e3; // ms between two questions: GitHub allows 60 an hour

let rows = null, asked = 0, asking = null, way = 0;

const stored = () => { try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; } };
const keep = (list) => { try { localStorage.setItem(KEY, JSON.stringify(list)); } catch { /* private window */ } };

/** The press on Send: kept in this browser until the trade arrives or the time is up. */
export function rememberSent(trade, now = Date.now()) {
  keep([...stored().filter((t) => now - t.at < HOLD && !same(t, trade)), { ...trade, at: now }]);
  asked = 0; // the next look asks at once
}
const same = (a, b) => a.symbol === b.symbol && a.kind === b.kind && a.side === b.side && String(a.usd) === String(b.usd);

/** The list of own trades as objects; anything that is not that list gives none. */
export function parseOrders(text) {
  const [head, ...lines] = String(text || "").trim().split(/\r?\n/);
  if (head !== "id,time,symbol,kind,side,usd") return [];
  return lines.map((l) => l.split(",")).filter((c) => c.length === 6).map(([id, time, symbol, kind, side, usd]) => ({ id, time, symbol, kind, side, usd }));
}

/** What is still on its way: `list` from GitHub beyond what `book` has dealt with, and `sent` not yet in the list. */
export function onTheWay(book, list, sent, now = Date.now()) {
  if (!book?.orders_done) return []; // an older build does not say what it has booked
  const known = new Set([...book.orders_done, ...(book.waiting || []).map((t) => t.id)].map(String));
  const taken = list.filter((o) => !known.has(o.id)).map((o) => ({ ...o, stage: "taken" }));
  const arrived = (t) => list.some((o) => same({ ...o, symbol: o.symbol.replace("-", ".") }, { ...t, symbol: t.symbol.replace("-", ".") }) && Date.parse(o.time) > t.at - 60e3);
  const mine = sent.filter((t) => now - t.at < HOLD && !arrived(t)).map((t) => ({ ...t, id: "", time: new Date(t.at).toISOString(), stage: "sent" }));
  return [...mine, ...taken].sort((a, b) => (a.time < b.time ? 1 : -1));
}

async function ask() {
  asked = Date.now();
  const r = await fetch(LIST, { headers: { Accept: "application/vnd.github.raw" } });
  if (r.ok) rows = parseOrders(await r.text());
}

/** The account with the trades on their way among the waiting ones of the own book. Never rejects, never waits long. */
export async function withSent(d) {
  const own = d.books.find((b) => b.kind === "own");
  if (!own?.orders_done) return d;
  if (Date.now() - asked > AGAIN) asking = ask().catch(() => {}).finally(() => { asking = null; });
  if (asking) await Promise.race([asking, new Promise((r) => setTimeout(r, WAIT))]);
  const more = onTheWay(own, rows || [], stored());
  way = more.length;
  return more.length ? { ...d, books: d.books.map((b) => (b === own ? { ...b, waiting: [...more, ...(b.waiting || [])] } : b)) } : d;
}
/** Is something on its way? Then an open page asks for new figures more often (fresh.js). */
export const expecting = () => way > 0;
