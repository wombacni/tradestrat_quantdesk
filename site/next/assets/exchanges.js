// The ten exchanges, their regular sessions and a live open/closed status.
// Copy of site/assets/exchanges.js, used by the Desk globe and the trading hours view.
// Sessions are regular cash hours in local exchange time; public holidays are not modelled.
import { tzParts, zonedToUtc, homeTime, HOME_TZ } from "./util.js";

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

/** Session intervals [open, close] in ms for an exchange's local dates around `ms`. */
export function sessionsNear(x, ms, back = 1, ahead = 8) {
  const p = tzParts(ms, x.tz);
  const out = [];
  for (let k = -back; k <= ahead; k++) {
    const day = new Date(Date.UTC(p.y, p.mo - 1, p.d) + k * DAY);
    const wd = day.getUTCDay();
    if (wd === 0 || wd === 6) continue;
    for (const [o, c] of x.s) {
      const [oh, om] = o.split(":").map(Number), [ch, cm] = c.split(":").map(Number);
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

/** Berlin time of an instant: "17:30" today, "Mon 09:00" on another day. */
function when(t, now) {
  const a = tzParts(t, HOME_TZ), b = tzParts(now, HOME_TZ);
  return a.d === b.d && a.mo === b.mo ? homeTime(t) : `${a.wd} ${homeTime(t)}`;
}

/** Status of every exchange now: [{...exchange, open, text}] with text "closes 17:30" / "opens Mon 09:00". */
export function exchangeStatus(now = nowMs()) {
  return EXCHANGES.map((x) => {
    const ss = sessionsNear(x, now);
    const cur = ss.find(([o, c]) => o <= now && now < c);
    const next = ss.find(([o]) => o > now);
    const at = cur ? cur[1] : next ? next[0] : null;
    return { ...x, open: !!cur, at, text: cur ? `closes ${when(cur[1], now)}` : next ? `opens ${when(next[0], now)}` : "" };
  });
}
