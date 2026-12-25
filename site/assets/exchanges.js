// The ten exchanges, their regular sessions and a live open/closed status.
// Used by the Desk globe and the trading hours view.
// Sessions are regular cash hours in local exchange time. Holidays and early closes come from
// data/holidays.json (config/exchange_holidays.yaml); without it the weekly hours are shown, with a note.
import { tzParts, zonedToUtc, homeTime, getJSON, HOME_TZ } from "./util.js";

export const EXCHANGES = [
  { id: "NYSE", city: "New York", lat: 40.7, lon: -74.0, tz: "America/New_York", s: [["09:30", "16:00"]] },
  { id: "Xetra", city: "Frankfurt", lat: 50.1, lon: 8.7, tz: "Europe/Berlin", s: [["09:00", "17:30"]] },
  { id: "LSE", city: "London", lat: 51.5, lon: -0.1, tz: "Europe/London", s: [["08:00", "16:30"]] },
  { id: "Euronext", city: "Paris", lat: 48.9, lon: 2.35, tz: "Europe/Paris", s: [["09:00", "17:30"]] },
  { id: "SIX", city: "Zurich", lat: 47.4, lon: 8.5, tz: "Europe/Zurich", s: [["09:00", "17:30"]] },
  { id: "JPX", city: "Tokyo", lat: 35.7, lon: 139.7, tz: "Asia/Tokyo", s: [["09:00", "11:30"], ["12:30", "15:30"]] },
  { id: "HKEX", city: "Hong Kong", lat: 22.3, lon: 114.2, tz: "Asia/Hong_Kong", s: [["09:30", "12:00"], ["13:00", "16:00"]] },
  { id: "SSE", city: "Shanghai", lat: 31.2, lon: 121.5, tz: "Asia/Shanghai", s: [["09:30", "11:30"], ["13:00", "15:00"]] },
  { id: "NSE", city: "Mumbai", lat: 19.1, lon: 72.9, tz: "Asia/Kolkata", s: [["09:15", "15:30"]] },
  { id: "ASX", city: "Sydney", lat: -33.9, lon: 151.2, tz: "Australia/Sydney", s: [["10:00", "16:00"]] },
];
const DAY = 86400000;

/** "2026-12-25": the Berlin date of an instant. */
const homeDate = (ms) => { const p = tzParts(ms, HOME_TZ); return iso(Date.UTC(p.y, p.mo - 1, p.d)); };
const iso = (t) => new Date(t).toISOString().slice(0, 10);
let calendar; // undefined while loading, null when there is none

/** Use this calendar (data/holidays.json); null for none. */
export const setCalendar = (c) => { calendar = c; };
/** Settles when the calendar has been read or found missing; then draw again. */
export const calendarReady = typeof fetch === "function" && typeof location === "object"
  ? getJSON("data/holidays.json").then(setCalendar, () => setCalendar(null))
  : Promise.resolve();

const calendarOf = (id) => calendar?.exchanges?.[id];

/** Session intervals [open, close] in ms for an exchange's local dates around `ms`. */
export function sessionsNear(x, ms, back = 1, ahead = 16) {
  const p = tzParts(ms, x.tz), cal = calendarOf(x.id);
  const out = [];
  for (let k = -back; k <= ahead; k++) {
    const day = new Date(Date.UTC(p.y, p.mo - 1, p.d) + k * DAY);
    const wd = day.getUTCDay(), date = iso(day);
    if (wd === 0 || wd === 6 || cal?.holidays[date]) continue;
    const early = cal?.early[date];
    for (const [o, c] of x.s) {
      if (early && o >= early) continue;
      const [oh, om] = o.split(":").map(Number), [ch, cm] = (early && early < c ? early : c).split(":").map(Number);
      const y = day.getUTCFullYear(), mo = day.getUTCMonth() + 1, d = day.getUTCDate();
      out.push([zonedToUtc(y, mo, d, oh, om, x.tz), zonedToUtc(y, mo, d, ch, cm, x.tz)]);
    }
  }
  return out;
}

/** Now in ms. `?now=2026-12-11T14:30:00Z` previews the exchange list and globe at another moment. */
export const nowMs = () => {
  const q = new URLSearchParams(location.search).get("now");
  const t = q ? Date.parse(q) : NaN;
  return Number.isFinite(t) ? t : Date.now();
};

/** Berlin time of an instant: "17:30" today, "Mon 09:00" within six days, "4 Jan 09:00" beyond. */
function when(t, now) {
  const a = tzParts(t, HOME_TZ), b = tzParts(now, HOME_TZ);
  if (a.d === b.d && a.mo === b.mo) return homeTime(t);
  return `${t - now < 6 * DAY ? a.wd : shortDate(homeDate(t))} ${homeTime(t)}`;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "4 Jan" of "2027-01-04". */
export const shortDate = (date) => `${+date.slice(8)} ${MONTHS[+date.slice(5, 7) - 1]}`;

/** What the calendar says for `x` on the Berlin day of `now`; every session of a local date lies
 *  within that Berlin date for these ten exchanges. */
function dayInfo(x, now, at) {
  const today = homeDate(now), cal = calendarOf(x.id);
  const unpublished = calendar !== undefined && (!cal || +homeDate(at ?? now).slice(0, 4) > cal.published_through
    || +today.slice(0, 4) > cal.published_through);
  if (!cal) return { holiday: null, early: null, next: null, unpublished };
  const date = Object.keys(cal.holidays).filter((d) => d > today).sort()[0];
  return { holiday: cal.holidays[today] || null, early: cal.early[today] || null, unpublished, next: date ? { date, name: cal.holidays[date] } : null };
}

/** Status of every exchange now: [{...exchange, open, at, text, note, holiday, early, next, unpublished}]
 *  with text "closes 17:30" / "opens Mon 09:00" and note "Closed: Christmas Day" and the like. */
export function exchangeStatus(now = nowMs()) {
  return EXCHANGES.map((x) => {
    const ss = sessionsNear(x, now);
    const cur = ss.find(([o, c]) => o <= now && now < c);
    const next = ss.find(([o]) => o > now);
    const at = cur ? cur[1] : next ? next[0] : null;
    const info = dayInfo(x, now, at);
    const past = info.early && !cur && !ss.some(([o]) => o > now && homeDate(o) === homeDate(now));
    const note = [
      info.holiday && `Closed: ${info.holiday}`,
      info.early && `${past ? "closed" : "closes"} early at ${info.early} local`,
      info.unpublished && "holidays not yet published",
    ].filter(Boolean).join(" · ");
    return { ...x, ...info, open: !!cur, at, note, text: cur ? `closes ${when(cur[1], now)}` : next ? `opens ${when(next[0], now)}` : "" };
  });
}

/** "Holiday today: Xetra, LSE" and "Early close today: NYSE (13:00)", as far as they apply. */
export function holidayLines(all) {
  const off = all.filter((e) => e.holiday).map((e) => e.id);
  const early = all.filter((e) => e.early).map((e) => `${e.id} (${e.early})`);
  return [off.length && `Holiday today: ${off.join(", ")}`, early.length && `Early close today: ${early.join(", ")}`].filter(Boolean);
}
