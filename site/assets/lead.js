// The market headline and the date label of every price. Pure functions of market.json, tested in tests/test_site_lead.py.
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

// Markets the headline may name, how much each matters to a general reader, and how it is written.
// One entry per market: the funds that track an index, gold or oil are left out.
const LEAD = {
  "^GSPC": ["The S&P 500", 1.5, "level"], "^NDX": ["The Nasdaq 100", 1.2, "level"], IWM: ["The Russell 2000 fund", 0.8],
  "^STOXX50E": ["The Euro Stoxx 50", 1.0, "level"], "^GDAXI": ["The DAX", 1.1, "level"], "^FTSE": ["The FTSE 100", 0.9, "level"], "^N225": ["The Nikkei 225", 0.9, "level"],
  "GC=F": ["Gold", 1.1, "usd"], "SI=F": ["Silver", 0.8, "usd"], "BZ=F": ["Brent crude", 1.1, "usd"],
  "EURUSD=X": ["The euro", 1.0, "fx", " against the dollar"], "JPY=X": ["The dollar", 0.9, "", " against the yen"], "GBPUSD=X": ["The pound", 0.9, "fx", " against the dollar"], "DX-Y.NYB": ["The dollar index", 0.9],
  "^VIX": ["The VIX", 0.9, "vix"], US10Y: ["The US 10-year yield", 1.1, "yield"], DE10Y: ["The German 10-year yield", 0.9, "yield"],
};
const SECTOR_WEIGHT = 0.8;
const SECTOR = { XLK: "technology", XLC: "communication services", XLY: "consumer discretionary", XLF: "financial", XLI: "industrial", XLB: "materials", XLE: "energy", XLV: "health care", XLP: "consumer staples", XLU: "utility", XLRE: "real estate" };
const DOUBTFUL = ["suspected_distribution", "stale", "disputed", "unconfirmed", "roll_suspected"];
const LATE = 0.7; // a move from an earlier day counts less than one from today

const fmt = (v, d) => v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
const level = (kind, v) => ({ level: () => fmt(v, 0), usd: () => `$${fmt(v, v >= 1000 ? 0 : 2)}`, fx: () => `$${fmt(v, 4)}`, vix: () => fmt(v, 1), yield: () => `${fmt(v, 2)}%` }[kind]?.() || "");

/** Every move the headline could name, the most relevant first. */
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
    const t = priceTime(a, now);
    out.push({ id, a, known, move, t, plural: a.group === "Sectors", score: Math.abs(a.sigma_move) * known[1] * (!t.day || t.on === "today" ? 1 : LATE) });
  }
  return out.sort((x, y) => y.score - x.score);
}

/** One move as a sentence: "Gold is up 1.2% today at $3,650." or "The S&P 500 closed 0.7% higher on Monday at 7,349." */
export function moveSentence({ a, known: [name, , kind = "", tail = ""], move, t, plural }) {
  const yld = a.kind === "yield", up = move > 0;
  const size = yld ? Math.abs(move).toFixed(Math.abs(move) >= 10 ? 0 : 1).replace(/\.0$/, "") : (Math.abs(move) * 100).toFixed(1);
  const amount = yld ? `${size} basis point${size === "1" ? "" : "s"}` : `${size}%`;
  const at = level(kind, a.last), x = Math.abs(a.sigma_move ?? 0);
  const far = x >= 3 ? `, more than ${Math.floor(x)} times its usual daily move` : x >= 2 ? ", more than twice its usual daily move" : "";
  const place = `${at ? ` at ${at}` : ""}${plural ? far.replace("its", "their") : far}`;
  const when = t.on ? ` ${t.on}` : "";
  if (Number(size) === 0) return `${name} ${t.live ? (plural ? "are" : "is") : "closed"} unchanged${tail}${when}${place}.`;
  if (t.live) return `${name} ${plural ? "are" : "is"} ${up ? "up" : "down"} ${amount}${tail}${when}${place}.`;
  return `${name} closed ${amount} ${up ? "higher" : "lower"}${tail}${when}${place}.`;
}

/** The headline: the single most relevant move. */
export function leadLine(m, now = Date.now()) {
  const [first] = leadCandidates(m, now);
  return first ? moveSentence(first) : "Markets overview";
}
