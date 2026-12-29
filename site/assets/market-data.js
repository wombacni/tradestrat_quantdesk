// The data of the site and everything said about one market. Pure functions, no DOM.
import { withSent } from "./desk-account-sent.js";
import { exchangeStatus } from "./exchanges.js";
import { getJSON, esc, price, sgnPct, longDate, homeTime, homeZone, tzParts, zonedToUtc, HOME_TZ } from "./util.js";
import { leadCandidates, pickLead, priceTime } from "./lead.js";

const DATA = "data/";

// ------------------------------------------------------------------ loading
/** market.json, once. Rejects when it is not there (the caller shows the error). */
export const loadMarket = () => getJSON(`${DATA}market.json`);
const optional = (p) => getJSON(DATA + p).catch(() => null);
/** One asset's history, or null. */
export const loadHistory = (ticker) => optional(`market/${safeFile(ticker)}.json`);
export const loadLab = () => optional("lab.json");
export const loadPaper = () => optional("paper.json");
/** The paper account during the day (quantdesk/paper_live.py), or null. */
export const loadPaperLive = () => optional("paper_live.json");
/** Our own paper account (docs/DESK_ACCOUNT.md), or null when this build has none (or one of another schema). */
export const loadDeskAccount = () => optional("desk_account.json").then((d) => (d && d.schema === 1 && d.books?.length ? withSent(d) : null));
/** The extra depots of desk_extra.json by id, or null without any. A file of the earlier shape (one depot, still in a
 *  cache) is America's. An entry of another schema is left out. */
export function extraDepots(file) {
  const list = file?.schema === 3 ? file.depots : file ? [{ ...file, id: "coin_demand" }] : [];
  const ok = (list || []).filter((d) => d?.id && (d.schema === 2 || d.status === "waiting"));
  return ok.length ? Object.fromEntries(ok.map((d) => [d.id, d])) : null;
}
/** The extra depots beside our account (quantdesk/coin_demand/publish.py), or null when this build has none. */
export const loadDeskExtra = () => optional("desk_extra.json").then(extraDepots);
/** The index of the stock radar, or null when this build has none (or one of another schema). */
export const loadRadar = () => optional("radar/index.json").then((d) => (d && d.schema === 1 && d.sectors?.length ? d : null));

// ------------------------------------------------------------------ formats
const SUB = { Equities: "index", Commodities: "futures", Sectors: "sector", "US ETFs": "fund", "Cross-asset": "fund", Style: "fund", Volatility: "volatility" };
export const safeFile = (t) => t.replace("^", "_");
export const pm = (v, d = 1) => (v == null ? "–" : `±${(v * 100).toFixed(d)}%`);
export const fmtLevel = (v) => (v == null ? "–" : v.toLocaleString("en-US", { minimumFractionDigits: v >= 10000 ? 0 : 2, maximumFractionDigits: v >= 10000 ? 0 : 2 }));
export const sgnBp = (v) => (v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(Math.abs(v) >= 10 ? 0 : 1)} bp`);
export const whole = (v) => (v >= 1000 ? Math.round(v).toLocaleString("en-US") : price(v));

// ------------------------------------------------------------------ where a figure comes from
const SRC_NAME = { twelvedata: "Twelve Data", yahoo: "Yahoo", finnhub: "Finnhub", treasury: "US Treasury", bundesbank: "Bundesbank", fred: "FRED", ecb: "ECB", synthetic: "Synthetic" };
export const srcName = (id) => SRC_NAME[id] || id;
const FLAG_NOTE = { disputed: "sources disagree", stale: "older than expected", unconfirmed: "not confirmed by a second source", suspected_distribution: "probably ex-distribution", fallback: "fallback source in use", roll_suspected: "possible futures roll" };
export const utcWhen = (iso) => {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00Z` : iso);
  if (isNaN(d)) return iso;
  const hm = iso.length === 10 ? "" : `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")} UTC`;
  const today = new Date().toISOString().slice(0, 10) === d.toISOString().slice(0, 10);
  return today && hm ? hm : `${d.toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" })}${hm ? ` ${hm}` : ""}`;
};
export const srcFlags = (s) => {
  if (!s) return [];
  const f = [s.flag, ...(s.flags || [])].map((x) => String(x).split(":")[0]);
  return [...new Set(f.filter((x) => FLAG_NOTE[x]))];
};
export function flagText(s, f) {
  const est = (s.flags || []).find((x) => String(x).startsWith("est_distribution:"));
  return f === "suspected_distribution" && est ? `probably ex-distribution, est. $${est.split(":")[1]}` : FLAG_NOTE[f];
}
/** Where a price comes from, one line each: source, time, cross-check, flags. Plain text. */
export function srcLines(s) {
  if (!s) return [];
  const bits = [`Source: ${srcName(s.id)}${s.final ? " (final)" : ""}`, s.asof ? `As of ${utcWhen(s.asof)}` : ""];
  if (s.vs?.length) bits.push(`Checked against ${s.vs.map(srcName).join(", ")}${s.dev_bp != null ? `, ${s.dev_bp.toFixed(1)} bp apart` : ""}`);
  return bits.concat(srcFlags(s).map((f) => flagText(s, f))).filter(Boolean);
}
/** The small "!" behind a flagged price (html). */
export const srcMark = (s) => (srcFlags(s).length ? ` <i class="dqm" aria-hidden="true">!</i>` : "");
/** The data sources and the data quality counts, as one line of plain text. */
export function dataSourcesText(m) {
  const d = m.data_quality;
  if (!d) return "";
  if (m.synthetic) return "Data: synthetic, for layout checks only";
  const live = d.live || [], parts = [];
  if (live.includes("twelvedata")) parts.push("Twelve Data (US ETFs, FX)");
  else if (d.inactive?.twelvedata) parts.push(`Twelve Data inactive (${d.inactive.twelvedata})`);
  if (live.includes("yahoo")) parts.push(live.includes("twelvedata") ? "Yahoo (indices, futures, VIX)" : "Yahoo live");
  const off = ["treasury", "bundesbank", "fred"].filter((k) => live.includes(k)).map(srcName);
  if (off.length) parts.push(off.join(", "));
  const c = d.flagged || {}, fl = ["disputed", "stale", "unconfirmed", "fallback"].filter((k) => c[k]).map((k) => `${c[k]} ${k}`);
  const when = d.asof_newest ? ` · as of ${utcWhen(d.asof_newest)}` : "";
  const chk = d.checked ? ` · ${d.checked} checked${fl.length ? `, ${fl.join(", ")}` : ""}` : "";
  return `${parts.join(" · ") || "Yahoo"}${when}${chk}`;
}

// ------------------------------------------------------------------ time of the data
const homeDate = (ms) => { const p = tzParts(ms, HOME_TZ); return `${p.y}-${String(p.mo).padStart(2, "0")}-${String(p.d).padStart(2, "0")}`; };
const dayMonth = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
/** Instant of the last intraday bar (session date and New York time, converted together). */
function barInstant(intra) {
  if (!intra?.session || !intra.last_bar) return NaN;
  const [y, mo, d] = intra.session.split("-").map(Number), [h, mi] = intra.last_bar.slice(-5).split(":").map(Number);
  return zonedToUtc(y, mo, d, h, mi, "America/New_York");
}
/** The date and time of the newest value, in Berlin time: { iso, text, short }. */
export function dataMoment(m) {
  const stamp = m.data_quality?.asof_newest;
  let ms = stamp && stamp.length > 10 ? Date.parse(stamp) : NaN;
  if (!Number.isFinite(ms)) {
    // something on the page is newer than the last intraday bar: date the moment it was fetched
    const newer = m.intraday?.session && m.asof > m.intraday.session;
    ms = newer ? Date.parse(m.generated_at) : barInstant(m.intraday);
  }
  if (!Number.isFinite(ms)) return m.asof ? { iso: m.asof, text: longDate(m.asof), short: dayMonth(m.asof) } : { iso: "", text: "–", short: "–" };
  return { iso: new Date(ms).toISOString(), text: `${longDate(homeDate(ms))} · ${homeTime(ms)} ${homeZone(ms)}`, short: `${dayMonth(homeDate(ms))} · ${homeTime(ms)}` };
}

/** One line (html) while US markets are shut: whose prices are from the last close. Empty while they trade. */
export function usNote(m) {
  const list = m.assets || [];
  const a = list.find((x) => x.ticker === "^GSPC") || list.find((x) => x.ticker === "SPY"), t = a && priceTime(a);
  if (!t || t.live || !t.label) return "";
  const now = tzParts(Date.now(), "America/New_York"), at = (h, mi) => homeTime(zonedToUtc(now.y, now.mo, now.d, h, mi, "America/New_York"));
  const day = exchangeStatus().find((e) => e.id === "NYSE"), [eh, em] = (day.early || "16:00").split(":").map(Number);
  const hours = day.holiday ? `US markets are closed today: ${day.holiday}.` : `US stocks trade from ${at(9, 30)} to ${at(eh, em)} Berlin time${day.early ? " today (early close)" : ""}.`;
  const rest = `${hours} Open markets update every 30 minutes.`;
  return `<p class="usnote"><b>US prices: ${t.on === "today" ? "today’s close" : `close ${t.on}`}.</b><button type="button" class="info-btn" data-tip="${esc(rest)}" data-tip-title="US prices" aria-label="When US prices update">i</button></p>`;
}

// ------------------------------------------------------------------ one shape for every market
/** @param a the raw record (asset or yield); `w` its entry in `world`, which carries the better small line */
function toItem(a, w = null) {
  const yld = a.kind === "yield", key = yld ? a.key : a.ticker;
  const chg = yld
    ? { "1d": a.chg_1d, "5d": a.chg_5d, "20d": a.chg_20d, ytd: a.chg_ytd }
    : { "1d": a.ret_1d, "5d": a.ret_5d, "20d": a.ret_20d, ytd: a.ret_ytd };
  const chgText = (per) => (yld ? sgnBp(chg[per]) : sgnPct(chg[per], per === "1d" ? 2 : 1));
  return {
    key, ticker: yld ? null : a.ticker, kind: yld ? "yield" : "price", name: a.name,
    sub: w?.sub || a.sub || SUB[a.group] || "", group: a.group || w?.group || "", a,
    last: yld ? (a.last == null ? "–" : `${a.last.toFixed(2)}%`) : fmtLevel(a.last),
    d1: chg["1d"], d1Text: chgText("1d"), x: a.sigma_move == null ? null : Math.abs(a.sigma_move),
    t: priceTime(a), chg, chgText, spark: a.spark || [], day: a.sigma_day, src: a.src,
    href: `#/markets/${encodeURIComponent(key)}`,
  };
}

const built = new WeakMap();
function index(m) {
  let map = built.get(m);
  if (map) return map;
  map = new Map();
  const world = new Map(), rest = [];
  for (const c of m.world || []) {
    for (const i of c.items) {
      if (i.missing) continue;
      const key = i.kind === "yield" ? i.key : i.ticker;
      world.set(key, i);
      rest.push([key, { ...i, group: c.name }]);
    }
  }
  for (const a of m.assets || []) map.set(a.ticker, toItem(a, world.get(a.ticker)));
  for (const [key, i] of rest) if (!map.has(key)) map.set(key, toItem(i));
  built.set(m, map);
  return map;
}
/** A market by ticker or yield key ("US10Y"), or null. The same object on every call. */
export const findMarket = (m, key) => index(m).get(key) || null;
/** Every market: the assets, then the yields. */
export const allMarkets = (m) => [...index(m).values()];
/** The largest move against a normal day among the markets the headline may name, or null. */
export function biggestMove(m) {
  const top = leadCandidates(m)[0], lead = pickLead(m);
  // when the headline's market moved (to one decimal) as much as the largest, show that one: headline and tile then agree
  const c = top && lead && lead.why === "event" && lead.x.toFixed(1) === top.x.toFixed(1) ? lead : top;
  return c ? findMarket(m, c.id) : null;
}

// ------------------------------------------------------------------ plain sentences (of the market view)
/** High and low of the day, when the data confirms them. */
const range = (r) => {
  const g = r.src?.range, at = (iso) => homeTime(Date.parse(iso));
  return g && r.t?.on === "today" ? ` High of the day ${fmtLevel(g.high)} at ${at(g.high_at)}, low ${fmtLevel(g.low)} at ${at(g.low_at)}.` : "";
};

/** A price or yield item in plain words. Plain text: escape it. */
export function selectedSentence(r) {
  const d1 = r.d1, x = r.x ?? 0;
  if (d1 == null) return "No change available.";
  if (r.kind === "yield") {
    return `The yield ${d1 < 0 ? "fell" : "rose"} ${Math.abs(d1).toFixed(1)} basis points ${r.t.on}, which is ${(Math.abs(d1) / 100).toFixed(3)} of a percentage point.${r.day ? ` It usually moves about ±${r.day.toFixed(1)} basis points a day, so this ${r.t.live ? "is" : "was"} ${x.toFixed(1)} times a normal day${x >= 2 ? ": unusual" : ""}.` : ""}`;
  }
  return `${d1 < 0 ? "Fell" : "Rose"} ${Math.abs(d1 * 100).toFixed(2)}% ${r.t.on}${r.t.live ? " so far" : ""}.${r.day ? ` It usually moves about ±${(r.day * 100).toFixed(2)}% a day, so this ${r.t.live ? "is" : "was"} ${x.toFixed(1)} times a normal day${x >= 2 ? ": unusual" : ""}.` : ""}${range(r)}`;
}

/** A sector against the S&P 500 over "1d", "5d" or "20d". Plain text; empty when the sector is not in the data. */
export function sectorSentence(m, ticker, window = "1d") {
  const s = (m.sectors || []).find((x) => x.ticker === ticker);
  if (!s) return "";
  const v = s[{ "1d": "rel_1d", "5d": "rel_5d", "20d": "rel_20d" }[window]];
  if (v == null) return "No change available.";
  const item = findMarket(m, ticker);
  const span = { "1d": item?.t.on || "in the last session", "5d": "over 5 days", "20d": "over 20 days" }[window];
  const flow = s.shift == null ? "" : ` Its share of traded dollar volume is ${s.shift >= 0 ? "up" : "down"} ${Math.abs(s.shift * 100).toFixed(1)} percentage points against its 20-day average, so trading is moving ${s.shift >= 0 ? "into" : "out of"} it.`;
  return `${v >= 0 ? "Ahead of" : "Behind"} the S&P 500 by ${Math.abs(v * 100).toFixed(2)} percentage points ${span}.${flow} Phase on the rotation map: ${s.quadrant}.`;
}
