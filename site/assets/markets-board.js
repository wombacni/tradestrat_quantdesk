// The Markets board. Tiles stand in the order of the phone; `at` places them on the laptop's 12 columns.
// market.json draws first, the history of the Nasdaq and the stock radar follow.
import { registerBoard } from "./router.js";
import { tile, strip, failed } from "./tiles.js";
import { viz, mountViz, redrawViz } from "./viz.js";
import { esc, cls, tip, longDate, tzParts, zonedToUtc, HOME_TZ } from "./util.js";
import { loadMarket, loadHistory, loadRadar, findMarket, srcLines, srcFlags, usNote } from "./market-data.js";
import { leadCandidates, priceTime } from "./lead.js";
import { exchangeStatus, sessionsNear, holidayLines, calendarReady, nowMs } from "./exchanges.js";
import { sparkTile, normalMeter, rangesTile, rotationTile } from "./charts.js";
import { movesTile, sectorsTile, stocksTile, volTile, hoursTile, gauge, px } from "./charts-markets.js";
import { readings, kindWord, QUIET } from "./readings-view.js";

const waiting = '<div class="d-fill"><i class="d-skel" aria-hidden="true"></i></div>';
const nothing = (text) => `<p class="d-none">${text}</p>`;
/** A tile's drawing, or the quiet state that keeps its place. */
const drawn = (ok, fn, none) => (ok ? viz(fn) : nothing(none));
const times = (x) => (x == null ? "" : `${x.toFixed(1)} times a normal day`);
const flag = (item) => (srcFlags(item?.src).length
  ? tip(srcLines(item.src).join("\n"), '<i class="dqm">!</i>', { title: item.name, label: `${item.name}: note on this price`, cls: "d-flag" })
  : "");

// ------------------------------------------------------------------ headline
const WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"];
const word = (n) => WORDS[n] || String(n);
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

/** How many markets moved twice a normal day or more, in one sentence. Plain text. */
export function marketsLine(m, now = Date.now()) {
  const all = leadCandidates(m, now);
  if (!all.length) return "Markets overview";
  const big = all.filter((c) => c.x >= 2); // the same set as the badge of "Top moves"
  const today = (big.length ? big : all).every((c) => c.t.on === "today");
  const when = today ? "today" : "in the last session";
  if (!big.length) return `No market moved more than twice a normal day ${when}.`;
  const name = (c) => c.known[0].replace(/^The /, "the ").replace(/^(Gold|Silver)$/, (s) => s.toLowerCase());
  const n = big.length;
  const head = `${cap(word(n))} of ${word(all.length)} markets ${today ? `${n === 1 ? "is" : "are"} moving` : "moved"} unusually ${when}`;
  if (n === 1) return `${head}: ${name(big[0])}.`;
  if (n === 2) return `${head}: ${name(big[0])} and ${name(big[1])}.`;
  return `${head}, led by ${name(big[0])} (${big[0].x.toFixed(1)}×).`;
}

const leadHtml = (m) => `<div class="lead wide">${usNote(m)}<h1><a href="#/markets/list">${esc(marketsLine(m))}</a></h1></div>`;

// ------------------------------------------------------------------ against a normal day
function movesBox(m) {
  const rows = leadCandidates(m).map((c) => ({ name: m.short_names?.[c.id] || c.a.name, x: c.x, move: c.move }));
  return tile({
    key: "moves", title: "Against a normal day", size: "medium", phone: [2, 5], at: [1, 1], href: "#/markets/list",
    cls: m.notes?.length ? "" : "signal", // the board's filled tile on a day without signals (signalsBox)
    label: `Against a normal day, market list. ${rows.slice(0, 3).map((r) => `${r.name} ${times(r.x)}`).join(", ")}`,
    body: drawn(rows.length, (w, h) => movesTile(w, h, rows), "No moves in this build"),
  });
}

// ------------------------------------------------------------------ six markets
const STRIP = [["CL=F", "WTI crude"], ["BZ=F", "Brent crude"], ["GC=F", "Gold"], ["EURUSD=X", "EUR/USD"], ["^GDAXI", "DAX"], ["^N225", "Nikkei 225"]];

function stripTiles(m) {
  const list = STRIP.map(([key, title]) => ({ key, title, item: findMarket(m, key) })).filter((d) => d.item && d.item.d1 != null);
  if (!list.length) return strip(tile({ key: "strip", title: "Markets", size: "wide", at: [1, 5], body: nothing("No prices") }).replace("--w:6;", "--w:12;"));
  // twelve columns shared out, so that a missing market leaves no hole in the laptop's row
  let col = 1;
  return strip(list.map(({ key, title, item }, i) => {
    const span = Math.floor(12 / list.length) + (i < 12 % list.length ? 1 : 0), at = [col, 5];
    col += span;
    const x = item.x, t = item.t, value = px(item.a.last);
    const spark = item.spark.length > 1 ? viz((w, h) => sparkTile(w, h, item)) : '<div class="viz"></div>';
    const meter = x == null ? "" : viz((w, h) => normalMeter(w, h, x), "nd");
    return tile({
      key, title, size: "small", at, cls: "idx", href: item.href,
      label: [item.name, value, item.d1Text, times(x), t?.label].filter(Boolean).join(", "),
      right: `<span class="chg mono ${cls(item.d1)}">${item.d1Text}</span>`,
      body: `${spark}<div class="px mono"><span>${value}</span>${flag(item)}</div>` +
        `<div class="d-foot">${meter}${t?.label ? `<small class="${t.live ? "live" : ""}">${esc(t.label)}</small>` : ""}</div>`,
    }).replace("--w:2;", `--w:${span};`);
  }).join(""));
}

// ------------------------------------------------------------------ sectors
function sectorsBox(m) {
  const list = (m.assets || []).filter((a) => a.group === "Sectors" && a.ret_1d != null)
    .sort((a, b) => b.ret_1d - a.ret_1d)
    .map((a) => ({ ticker: a.ticker, name: m.short_names?.[a.ticker] || a.name, v: a.ret_1d, a }));
  const t = list.length ? priceTime(list[0].a) : null;
  const title = t?.on === "today" ? "Sectors today" : "Sectors";
  const up = list.filter((s) => s.v > 0).length;
  const index = (findMarket(m, "^GSPC") || findMarket(m, m.benchmark))?.d1 ?? null;
  const count = list.length ? `${up} of ${list.length} up` : "";
  return tile({
    key: "sectors", title, size: "wide", phone: [2, 3], at: [1, 7], href: "#/markets/sectors",
    label: list.length ? `${title}: ${count}, ${t.label}. Strongest ${list[0].name} ${sgnOne(list[0].v)}, weakest ${list.at(-1).name} ${sgnOne(list.at(-1).v)}` : title,
    right: list.length ? `<span class="mk-when${t.live ? " live" : ""}">${esc(t.label)}</span>${count}` : "",
    body: drawn(list.length, (w, h) => sectorsTile(w, h, list, index), "No sector prices"),
  });
}
const sgnOne = (v) => `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v * 100).toFixed(1)}%`;

// ------------------------------------------------------------------ rotation, range
function rotationBox(m) {
  const short = (t) => m.short_names?.[t] || t;
  return tile({
    key: "rotation", title: "Rotation", size: "medium", phone: [1, 3], at: [10, 1], href: "#/markets/rotation",
    body: drawn(m.rotation?.length, (w, h) => rotationTile(w, h, m.rotation, short), "No rotation data"),
  });
}

function rangeBox(m) {
  const item = findMarket(m, "^NDX");
  return tile({
    key: "range", title: "Nasdaq 100", size: "large", phone: [2, 4], at: [4, 1], href: item?.href || "",
    label: "Nasdaq 100, expected range for the next month", right: "expected range, 1 month", body: item ? waiting : nothing("No price history"),
  });
}

async function fillRange(el, item) {
  const hist = await loadHistory("^NDX");
  const box = el.querySelector(".d-fill");
  const dates = hist?.series?.dates;
  if (!dates?.length || !hist.cone) { box.innerHTML = nothing("No price history"); return; }
  box.innerHTML = `${viz((w, h) => rangesTile(w, h, hist, item.a.last, w > 430 ? 126 : 84))}<p class="d-small">daily closes to ${esc(longDate(dates.at(-1)))}</p>`;
  mountViz(box);
}

// ------------------------------------------------------------------ unusual stocks
const stocksBox = () => tile({ key: "stocks", title: "Unusual stocks", size: "medium", phone: [1, 3], at: [7, 7], cls: "high", href: "#/markets/sectors/outliers", body: waiting });

/** The multiple the reason states ("volume 2.4× normal", "… 2.4× usual"), else the day against the S&P 500. */
function stockRow(idx, t) {
  const i = idx.stocks.t.indexOf(t);
  if (i < 0) return null;
  const why = idx.notes?.[t]?.why || "", hit = why.match(/(\d+(?:\.\d+)?)×\s*(usual|normal)/);
  const row = { ticker: t, name: idx.stocks.n[i] };
  if (hit) {
    const x = Number(hit[1]), volume = hit[2] === "normal";
    const kind = volume ? "volume" : "move";
    return { ...row, x, kind, fig: `${hit[1]}×`, hot: !volume && x >= 2 };
  }
  const own = idx.stocks.r[i]?.[0], base = idx.market?.ret?.[0];
  const v = own == null || base == null ? null : (own - base) * 100;
  return { ...row, x: null, kind: "1 day vs S&P", fig: v == null ? "–" : `${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)} pts`, hot: false };
}

/** `tagged`: the page head already says "Synthetic data". */
async function fillStocks(el, tagged) {
  const idx = await loadRadar();
  const box = el.querySelector(".d-fill");
  if (!idx) { box.innerHTML = nothing("Not in this build"); return; }
  const rows = (idx.lists?.unusual || []).map((t) => stockRow(idx, t)).filter(Boolean).slice(0, 5);
  const day = idx.asof ? longDate(idx.asof).replace(/^\S+ /, "").replace(/ \d{4}$/, "") : "";
  const date = day ? `${idx.stale ? "data of" : "close"} ${day}` : "";
  el.querySelector("header").insertAdjacentHTML("beforeend", `<span class="tv mk-date">${esc(date)}</span>`);
  const synth = idx.synthetic && !tagged ? ' <span class="synth">Synthetic data</span>' : "";
  box.innerHTML = `${rows.length ? viz((w, h) => stocksTile(w, h, rows)) : nothing("Nothing stands out on this day.")}<p class="d-small mk-foot">${esc(date)}${synth}</p>`;
  el.querySelector("a.tt").setAttribute("aria-label", `Unusual stocks, ${date}: ${rows.map((r) => `${r.name} ${r.kind} ${r.fig}`).join(", ") || "nothing stands out"}`);
  mountViz(box);
}

// ------------------------------------------------------------------ volatility
const VOL = [["^GSPC", "S&P 500"], ["^NDX", "Nasdaq 100"], ["IWM", "Russell"], ["^GDAXI", "DAX"], ["GC=F", "Gold"], ["CL=F", "WTI crude"], ["EURUSD=X", "EUR/USD"], ["^VIX", "VIX"]];

function volBox(m) {
  const rows = VOL.map(([key, name]) => ({ name, a: findMarket(m, key)?.a }))
    .filter((r) => r.a?.rv != null && r.a.rv_mean != null && r.a.sigma_day != null)
    .map((r) => ({ ...r, day: `±${(r.a.sigma_day * 100).toFixed(2)}%` }));
  return tile({
    key: "vol", title: "Volatility", size: "medium", phone: [2, 4], at: [10, 7], href: "#/markets/volatility",
    label: "Volatility, all assets", right: "1-year range",
    body: drawn(rows.length, (w, h) => volTile(w, h, rows), "No volatility figures"),
  });
}

// ------------------------------------------------------------------ signals, backdrop
function signalsBox(m) {
  const notes = m.notes || [];
  return tile({
    key: "signals", title: "Signals", size: "wide", phone: [2, 2], at: [1, 11], href: "#/markets/signals",
    cls: notes.length ? "signal" : "",
    label: notes.length ? `Signals: ${notes.length}. ${notes.map((n) => n.title).join("; ")}` : `Signals. ${QUIET}`,
    body: notes.length
      ? `<div class="mk-sig"><b class="mk-big mono">${notes.length}</b><ul>${notes.slice(0, 3).map((n) => `<li><span>${esc(n.title)}</span><small>${esc(kindWord(n.kind))}</small></li>`).join("")}</ul></div>`
      : nothing("Quiet"),
  });
}

function backdropBox(m) {
  const rows = readings(m);
  return tile({
    key: "backdrop", title: "Backdrop", size: "wide", phone: [2, 3], at: [7, 11], href: "#/markets/backdrop",
    label: `Backdrop: ${rows.map((x) => `${x.label} ${x.value}${x.p == null ? "" : `, ${Math.round(x.p * 100)}th percentile of the past year`}`).join("; ")}`,
    body: rows.length
      ? `<div class="mk-back">${rows.map((x) => `<div><small>${esc(x.short)}</small><b class="mono">${esc(x.value)}</b>${x.p == null ? "<span></span>" : gauge(x.p)}</div>`).join("")}</div>`
      : nothing("No readings"),
  });
}

// ------------------------------------------------------------------ trading hours
/** Every exchange's sessions on the Berlin day of `now`, as parts of that day. */
function lanes(now) {
  const p = tzParts(now, HOME_TZ);
  const start = zonedToUtc(p.y, p.mo, p.d, 0, 0, HOME_TZ), end = zonedToUtc(p.y, p.mo, p.d, 24, 0, HOME_TZ);
  const at = (t) => (t - start) / (end - start);
  const list = exchangeStatus(now).map((x) => ({
    id: x.id, open: x.open,
    spans: sessionsNear(x, now, 2, 2).filter(([o, c]) => c > start && o < end)
      .map(([o, c]) => [at(Math.max(o, start)), at(Math.min(c, end)), o <= now && now < c]),
  }));
  return { list, now: at(now) };
}

const openCount = () => exchangeStatus().filter((e) => e.open).length;
const openText = (n) => (n > 0 ? `${n} open` : "all closed");

function hoursBox() {
  const n = openCount();
  return tile({
    key: "hours", title: "Trading hours", size: "wide", phone: [2, 3], at: [1, 9], cls: "deep", href: "#/markets/hours",
    label: `Trading hours, ${openText(n)}`,
    right: `<span class="mk-open mono${n > 0 ? " up" : ""}">${openText(n)}</span>`,
    body: `<p class="ex-hol">${esc(holidayLines(exchangeStatus(nowMs()))[0] || "")}</p>` + viz((w, h) => { const d = lanes(nowMs()); return hoursTile(w, h, d.list, d.now); }),
  });
}

function refreshHours(el) {
  const n = openCount(), out = el.querySelector(".mk-open");
  out.textContent = openText(n);
  out.classList.toggle("up", n > 0);
  el.querySelector("a.tt").setAttribute("aria-label", `Trading hours, ${openText(n)}`);
  el.querySelector(".ex-hol").textContent = holidayLines(exchangeStatus(nowMs()))[0] || "";
  redrawViz(el);
}

// ------------------------------------------------------------------ the board
export function initMarketsBoard() {
  registerBoard("markets", {
    path: "#/markets",
    title: "Markets",
    async render(root) {
      const m = await loadMarket().catch(() => null);
      root.innerHTML = m
        ? `${leadHtml(m)}<div class="grid">${[
          movesBox(m), stripTiles(m), sectorsBox(m), rotationBox(m), stocksBox(), rangeBox(m), volBox(m), signalsBox(m), backdropBox(m), hoursBox(),
        ].join("")}</div>`
        : `<div class="grid">${failed("No market data in this build yet.")}${hoursBox()}</div>`;
      const part = (key) => root.querySelector(`[data-key="${key}"]`);
      const quiet = (el) => (e) => { console.warn("markets", e); const box = el.querySelector(".d-fill"); if (box) box.innerHTML = nothing("Could not load this."); };

      // not awaited: each file arrives on its own and only fills its own tile
      const range = m && findMarket(m, "^NDX") && part("range"), stocks = part("stocks"), hours = part("hours");
      if (range) fillRange(range, findMarket(m, "^NDX")).catch(quiet(range));
      if (stocks) fillStocks(stocks, m?.synthetic).catch(quiet(stocks));
      calendarReady.then(() => { if (hours?.isConnected) refreshHours(hours); });
      const timer = setInterval(() => { if (hours.isConnected) refreshHours(hours); else clearInterval(timer); }, 30000);
    },
  });
}
