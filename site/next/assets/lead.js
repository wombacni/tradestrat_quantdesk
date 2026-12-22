// The market headline and the date label of every price. Pure functions of market.json.
// Copy of site/assets/lead.js (tested there in tests/test_site_lead.py): keep the two alike.
import { HOME_TZ, homeTime, tzParts } from "./util.js";

const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const two = (n) => String(n).padStart(2, "0");
const berlinDay = (ms) => { const p = tzParts(ms, HOME_TZ); return `${p.y}-${two(p.mo)}-${two(p.d)}`; };
const noon = (iso) => Date.parse(`${iso}T12:00:00Z`);
const ageDays = (iso, now) => Math.round((noon(berlinDay(now)) - noon(iso)) / 864e5);
const weekday = (iso) => DAYS[new Date(noon(iso)).getUTCDay()];
const shortDate = (iso) => new Date(noon(iso)).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

/** What a price is: { live, day, label, on }. live = its market is trading; label = "13:07" or "Mon close"; on = "today" or "on Monday". */
export function priceTime(item, now = Date.now()) {
  const stamp = item?.src?.asof || "", timed = stamp.length > 10;
  const day = item?.date || (timed ? berlinDay(Date.parse(stamp)) : stamp.slice(0, 10));
  if (!day) return { live: false, day: "", label: "", on: "" };
  const age = ageDays(day, now);
  const on = age <= 0 ? "today" : age < 7 ? `on ${weekday(day)}` : `on ${shortDate(day)}`;
  const name = age <= 0 ? "today" : age < 7 ? weekday(day).slice(0, 3) : shortDate(day);
  if (timed && item.src.final === false && age <= 0) return { live: true, day, label: homeTime(Date.parse(stamp)), on };
  const closed = item?.src?.final !== false;
  return { live: false, day, label: closed ? (age <= 0 ? "today’s close" : `${name} close`) : name, on };
}

// Markets the headline and the table "Top moves" may name (one ranking for both, so they never disagree), how much each matters to a general reader, and how it is written.
// One entry per market: the funds that track an index, gold or oil are left out.
const LEAD = {
  "^GSPC": ["The S&P 500", 1.5, "level"], "^NDX": ["The Nasdaq 100", 1.2, "level"], IWM: ["The Russell 2000 fund", 0.8],
  "^STOXX50E": ["The Euro Stoxx 50", 1.0, "level"], "^GDAXI": ["The DAX", 1.1, "level"], "^FTSE": ["The FTSE 100", 0.7, "level"], "^N225": ["The Nikkei 225", 0.7, "level"],
  "GC=F": ["Gold", 1.1, "usd"], "SI=F": ["Silver", 0.8, "usd"], "BZ=F": ["Brent crude", 1.1, "usd"], "CL=F": ["WTI crude", 0.9, "usd"],
  "EURUSD=X": ["The euro", 1.0, "fx", " against the dollar"], "JPY=X": ["The dollar", 0.9, "", " against the yen"], "GBPUSD=X": ["The pound", 0.9, "fx", " against the dollar"], "DX-Y.NYB": ["The dollar index", 0.9],
  EEM: ["The emerging-markets fund", 0.7], EFA: ["The fund for developed markets outside the US", 0.6], HYG: ["The high-yield bond fund", 0.7],
  "^VIX": ["The VIX", 0.5, "vix"], US10Y: ["The US 10-year yield", 1.1, "yield"], DE10Y: ["The German 10-year yield", 0.9, "yield"],
};
const SECTOR_WEIGHT = 0.8;
const SECTOR = { XLK: "technology", XLC: "communication services", XLY: "consumer discretionary", XLF: "financial", XLI: "industrial", XLB: "materials", XLE: "energy", XLV: "health care", XLP: "consumer staples", XLU: "utility", XLRE: "real estate" };
const DOUBTFUL = ["suspected_distribution", "stale", "disputed", "unconfirmed", "roll_suspected"];
const LATE = 0.7; // a move from an earlier day counts less than one from today

const fmt = (v, d) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const level = (kind, v) => ({ level: () => fmt(v, 0), usd: () => `$${fmt(v, v >= 1000 ? 0 : 2)}`, fx: () => `$${fmt(v, 4)}`, vix: () => fmt(v, 1), yield: () => `${fmt(v, 2)}%` }[kind]?.() || "");

/** The size of a move against an average day of the past year. In a restless month "a normal day" grows and hides large moves; this does not. */
const yearSize = (a, move) => (a.rv_mean > 0 ? Math.abs(move) / (a.rv_mean / Math.sqrt(252)) : Math.abs(a.sigma_move));
const INDEX = new Set(["^GSPC", "^NDX", "IWM", "^STOXX50E", "^GDAXI", "^FTSE", "^N225"]);
const US_INDEX = new Set(["^GSPC", "^NDX", "IWM"]);

/** Every move the headline and the table may name, the largest against a normal day first. */
export function leadCandidates(m, now = Date.now()) {
  const items = new Map();
  for (const a of m.assets || []) items.set(a.ticker, a);
  for (const c of m.world || []) for (const i of c.items) if (i.kind === "yield" && !i.missing) items.set(i.key, i);
  const out = [];
  for (const [id, a] of items) {
    const known = LEAD[id] || (a.group === "Sectors" ? [`US ${SECTOR[id] || a.name.toLowerCase()} stocks`, SECTOR_WEIGHT] : null);
    const move = a.kind === "yield" ? a.chg_1d : a.ret_1d;
    if (!known || a.sigma_move == null || move == null) continue;
    const flags = [a.src?.flag, ...(a.src?.flags || [])];
    if (flags.some((f) => DOUBTFUL.includes(String(f).split(":")[0]))) continue;
    const t = priceTime(a, now), x = Math.abs(a.sigma_move), index = INDEX.has(id);
    const size = index ? Math.max(x, yearSize(a, move)) : x;
    out.push({ id, a, known, move, t, x, size, index, plural: a.group === "Sectors", score: size * known[1] * (!t.day || t.on === "today" ? 1 : LATE) });
  }
  return out.sort((p, q) => q.x - p.x);
}

/**
 * The event of the day, asked in this order:
 *  1. Did a main market move at least twice its normal day (a stock index: or twice an average day of the past year), or a smaller one
 *     (a sector, a single currency, the VIX) three times? The most relevant of these. With about 30 markets something small moves twice
 *     its normal day on most days, so that alone is no headline.
 *  2. Otherwise the stock market leads: the index with the most relevant move ...
 *  3. ... unless it was smaller than an average day while another market moved at least 1.5 normal days: then that one.
 *  4. If neither, and stocks moved less than half an average day: a quiet day, and it is called that.
 */
export function pickLead(m, now = Date.now()) {
  const all = leadCandidates(m, now), best = (list) => [...list].sort((p, q) => q.score - p.score)[0];
  if (!all.length) return null;
  const event = best(all.filter((c) => c.size >= (c.known[1] >= 1 ? 2 : 3)));
  if (event) return { ...event, why: "event" };
  const stocks = best(all.filter((c) => c.index)), other = best(all.filter((c) => !c.index && c.x >= 1.5));
  if (other && (!stocks || stocks.size < 1)) return { ...other, why: "other" };
  if (stocks) return { ...stocks, why: stocks.size < 0.5 ? "quiet" : "stocks" };
  return { ...best(all), why: "other" };
}

/** The sector that moved most in the direction of a US index, when it moved clearly more: ", with technology the weakest sector (−2.9%)". */
function driver(m, c, now) {
  if (!US_INDEX.has(c.id)) return "";
  const up = c.move > 0;
  const s = (m.assets || []).filter((a) => a.group === "Sectors" && a.sigma_move != null && a.ret_1d != null && priceTime(a, now).on === c.t.on && a.ret_1d > 0 === up)
    .sort((a, b) => Math.abs(b.ret_1d) - Math.abs(a.ret_1d))[0];
  if (!s || Math.abs(s.ret_1d) < 1.25 * Math.abs(c.move) || Math.abs(s.ret_1d) < 0.01) return "";
  return `, with ${s.name.toLowerCase()} the ${up ? "strongest" : "weakest"} sector (${up ? "+" : "−"}${Math.abs(s.ret_1d * 100).toFixed(1)}%)`;
}

/** The high (after a rise) or low (after a fall) of the day, once price has moved clearly away from it: at least a quarter of a usual day. */
export function turnedFrom(a, move) {
  const r = a.src?.range, day = a.sigma_day;
  if (!r || !day || a.kind === "yield") return null;
  const edge = move > 0 ? r.high : r.low, back = Math.abs(a.last / edge - 1);
  return back >= day / 4 ? { high: move > 0, value: edge, at: move > 0 ? r.high_at : r.low_at } : null;
}

/** One move as a sentence: "Gold is up 1.2% today at $3,650." or "The S&P 500 closed 0.7% higher on Monday at 7,349." */
export function moveSentence({ a, known: [name, , kind = "", tail = ""], move, t, plural, why = "" }, led = "") {
  const yld = a.kind === "yield", up = move > 0;
  const size = yld ? Math.abs(move).toFixed(Math.abs(move) >= 10 ? 0 : 1).replace(/\.0$/, "") : (Math.abs(move) * 100).toFixed(1);
  const amount = yld ? `${size} basis point${size === "1" ? "" : "s"}` : `${size}%`;
  const at = level(kind, a.last), x = Math.abs(a.sigma_move ?? 0), when = t.on ? ` ${t.on}` : "";
  // one addition is enough: the leading sector, or how unusual it is, or the peak that price has left
  const far = x >= 3 ? `, more than ${Math.floor(x)} times its usual daily move` : x >= 2 ? ", more than twice its usual daily move" : "";
  const turn = at ? turnedFrom(a, move) : null;
  const add = led || (plural ? far.replace("its", "their") : far) || (turn && why !== "quiet" ? `, ${turn.high ? "after a high of" : "after a low of"} ${level(kind, turn.value)}` : "");
  const end = `${tail}${when}${at && !led ? ` at ${at}` : ""}${add}.`;
  const lead = why === "quiet" ? `A quiet day for stocks: ${name.replace(/^The /, "the ")}` : name;
  if (Number(size) === 0) return `${lead} ${t.live ? (plural ? "are" : "is") : "closed"} unchanged${end}`;
  return t.live ? `${lead} ${plural ? "are" : "is"} ${up ? "up" : "down"} ${amount}${end}` : `${lead} closed ${amount} ${up ? "higher" : "lower"}${end}`;
}

/** The headline: the event of the day in one sentence. */
export function leadLine(m, now = Date.now()) {
  const c = pickLead(m, now);
  return c ? moveSentence(c, c.why === "quiet" ? "" : driver(m, c, now)) : "Markets overview";
}
