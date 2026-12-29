// The Desk board: the headline and one instrument per question. Tiles stand in the order of the phone;
// `at` places them on the laptop's 12 columns. market.json draws first, lab, paper and the history follow.
import { registerBoard } from "./router.js";
import { tile, strip, rowLink, failed } from "./tiles.js";
import { viz, mountViz } from "./viz.js";
import { esc, cls, num, sgn, longDate, tip } from "./util.js";
import { fSgnPct } from "./lab-kit.js";
import { loadMarket, loadHistory, loadLab, findMarket, biggestMove, srcLines, srcFlags, usNote } from "./market-data.js";
import { loadPaper, bookLabel, hasRows, isPending, returnsOf, tone, rankList, missingText, whenShownAgain } from "./paper-data.js";
import { leadLine, pickLead } from "./lead.js";
import { exchangeStatus, holidayLines, calendarReady } from "./exchanges.js";
import { mountGlobe } from "./globe.js";
import { sparkTile, normalMeter, bigMove, rangesTile, rotationTile, sharpeRange, bookLines } from "./charts.js";

// ------------------------------------------------------------------ index strip
const INDEX = [
  ["^GSPC", "S&P 500", "S&P 500"],
  ["^NDX", "Nasdaq 100", "Nasdaq 100"],
  ["DIA", "Dow", "Dow, fund DIA", "DIA"],
  ["IWM", "Russell 2000", "Russell 2000, fund IWM", "IWM"],
  ["^VIX", "VIX", "VIX"],
  ["US10Y", "US 10Y", "US 10-year yield"],
];

/** The "!" behind a flagged price, with its reasons on a tap. */
const flag = (item) => (srcFlags(item?.src).length
  ? tip(srcLines(item.src).join("\n"), '<i class="dqm">!</i>', { title: item.name, label: `${item.name}: note on this price`, cls: "d-flag" })
  : "");
const times = (x) => (x == null ? "" : `${x.toFixed(1)} times a normal day`);

/** What one index tile shows, or null when the market is missing. VIX level and points come from `regime`. */
function indexData(m, [key, title, full, fund]) {
  const item = findMarket(m, key);
  if (key === "^VIX") {
    const r = m.regime || {};
    if (r.vix == null) return null;
    return { key, title, full, item, value: num(r.vix, 1), chg: r.vix_change_1d, text: r.vix_change_1d == null ? "–" : `${sgn(r.vix_change_1d, 1)} pt` };
  }
  if (!item || (item.kind === "price" && item.d1 == null)) return null;
  return { key, title, full, fund, item, value: item.last, chg: item.d1, text: item.d1Text };
}

/** The Desk's one filled tile is the biggest move when that is unusual, else the Nasdaq 100 in the index row. */
const unusual = (item) => item?.x >= 2;

function indexTiles(m) {
  const list = INDEX.map((d) => indexData(m, d)).filter(Boolean);
  if (!list.length) return "";
  const filled = unusual(biggestMove(m)) ? null : (list.find((d) => d.key === "^NDX") || list[0]).key;
  // twelve columns shared out, so that a missing market leaves no hole in the laptop's row
  let col = 1;
  return strip(list.map((d, i) => {
    const span = Math.floor(12 / list.length) + (i < 12 % list.length ? 1 : 0), at = [col, 1];
    col += span;
    const it = d.item, x = it?.x ?? null, t = it?.t;
    const spark = it?.spark?.length > 1 ? viz((w, h) => sparkTile(w, h, it)) : '<div class="viz"></div>';
    const meter = x == null ? "" : viz((w, h) => normalMeter(w, h, x), "nd");
    return tile({
      key: d.key, title: d.title, size: "small", at, cls: d.key === filled ? "idx signal" : "idx",
      href: `#/markets/${encodeURIComponent(d.key)}`,
      label: [d.full, d.value, d.text, times(x), t?.label].filter(Boolean).join(", "),
      right: `<span class="chg mono ${cls(d.chg)}">${d.text}</span>`,
      body: `${spark}<div class="px mono"><span>${d.value}</span>${flag(it)}${d.fund ? `<small>${d.fund}</small>` : ""}</div>` +
        `<div class="d-foot">${meter}${t?.label ? `<small class="${t.live ? "live" : ""}">${esc(t.label)}</small>` : ""}</div>`,
    }).replace("--w:2;", `--w:${span};`);
  }).join(""));
}

// ------------------------------------------------------------------ market tiles
const waiting = '<div class="d-fill"><i class="d-skel" aria-hidden="true"></i></div>';
const nothing = (text) => `<p class="d-none">${text}</p>`;

function rangeTile(m) {
  const item = findMarket(m, "^NDX");
  if (!item) return "";
  return tile({
    key: "range", title: "Nasdaq 100", size: "large", phone: [2, 4], at: [1, 3], href: item.href,
    label: "Nasdaq 100, expected range for the next month", right: "expected range, 1 month", body: waiting,
  });
}

async function fillRange(el, item) {
  const hist = await loadHistory("^NDX");
  const box = el.querySelector(".d-fill");
  const dates = hist?.series?.dates;
  if (!dates?.length || !hist.cone) { box.innerHTML = nothing("No price history"); return; }
  // 126 days where the tile is wide (laptop), 84 on the phone
  box.innerHTML = `${viz((w, h) => rangesTile(w, h, hist, item.a.last, w > 430 ? 126 : 84))}<p class="d-small">daily closes to ${esc(longDate(dates.at(-1)))}</p>`;
  mountViz(box);
}

function biggestTile(m) {
  const item = biggestMove(m);
  if (!item || item.x == null) return "";
  // filled only when the move is unusual; on other days the fill is on the Nasdaq 100 tile (indexTiles)
  const signal = unusual(item);
  return tile({
    key: "biggest", title: item.name, size: "half", phone: [2, 2], at: [1, 7], href: item.href, cls: signal ? "signal" : "",
    label: [`Biggest move: ${item.name}`, item.d1Text, times(item.x), item.t?.label].filter(Boolean).join(", "),
    // a long name needs the room of the small words; the link still says them
    right: `${item.name.length <= 16 ? '<span class="d-what">Biggest move</span>' : ""}<span class="mono ${signal ? "" : cls(item.d1)}">${item.d1Text}</span>${flag(item)}`,
    body: viz((w, h) => bigMove(w, h, item.x, item.d1)),
  });
}

function rotationBox(m) {
  if (!m.rotation?.length) return "";
  const short = (t) => m.short_names?.[t] || t;
  return tile({
    key: "rotation", title: "Rotation", size: "medium", phone: [1, 3], at: [7, 3], href: "#/markets/rotation",
    body: viz((w, h) => rotationTile(w, h, m.rotation, short)),
  });
}

const openCount = () => exchangeStatus().filter((e) => e.open).length;
const openText = (n) => (n > 0 ? `${n} open` : "all closed");
function exchangesTile() {
  const n = openCount();
  return tile({
    key: "exchanges", title: "Exchanges", size: "medium", phone: [1, 3], at: [10, 3], cls: "deep", href: "#/markets/hours",
    label: `Exchanges, ${openText(n)}`,
    right: `<span class="d-open mono ${n > 0 ? "up" : ""}">${openText(n)}</span>`,
    body: `<canvas class="globe" aria-hidden="true"></canvas><p class="ex-hol foot">${esc(holidayLines(exchangeStatus())[0] || "")}</p>`,
  });
}
function refreshExchanges(el) {
  const n = openCount(), out = el.querySelector(".d-open");
  out.textContent = openText(n);
  out.classList.toggle("up", n > 0);
  el.querySelector("a.tt").setAttribute("aria-label", `Exchanges, ${openText(n)}`);
  el.querySelector(".ex-hol").textContent = holidayLines(exchangeStatus())[0] || "";
}

// ------------------------------------------------------------------ paper book
// paper-data.js has the same words without the weekday
const startWord = (day) => `${String(day) > new Date().toISOString().slice(0, 10) ? "Starts" : "Started"} ${longDate(day)}`;

function paperTile() {
  return tile({
    key: "paper", title: "Paper book", size: "large", phone: [2, 4], at: [4, 7], href: "#/paper",
    right: '<span class="tag d-chip">Paper money</span><span class="d-day"></span>', body: waiting,
  });
}

const waitingFor = (b) => (isPending(b) ? ", awaiting approval" : "");

/** Before the first close: said once, then one chip per book with its benchmark and what the data knows of it. */
function pendingHtml(d) {
  const chips = d.books.map((b) => {
    const note = waitingFor(b) ? "awaiting approval" : b.start && b.start !== d.start ? startWord(b.start) : "";
    return `<li><span class="d-bk"><b>${esc(bookLabel(b))}</b>${b.benchmark ? `<small>vs ${esc(b.benchmark)}</small>` : ""}</span>${note ? `<small>${esc(note)}</small>` : ""}</li>`;
  }).join("");
  // a few books stand in one column on the laptop, more of them in two
  return `<div class="d-pending${d.books.length > 3 ? " d-two" : ""}"><p class="d-wait"><b>First close pending</b>${d.start ? `<span>${esc(startWord(d.start))}</span>` : ""}</p><ul>${chips}</ul></div>`;
}

/** A book's model return since the start, with its benchmark on the same days. */
function bookLine(b) {
  const bench = new Map((b.benchmark_nav || []).map((x) => [x.date, x.nav / 100 - 1]));
  const nav = b.model.nav;
  const line = { dates: nav.map((x) => x.date), values: nav.map((x) => x.nav / 100 - 1), bench: nav.map((x) => bench.get(x.date) ?? null), label: bookLabel(b) };
  const last = line.bench.filter((v) => v != null).at(-1);
  return { ...line, ahead: last != null && line.values.at(-1) > last };
}

async function fillPaper(el) {
  const d = await loadPaper();
  const box = el.querySelector(".d-fill");
  if (!d) { // the load failed: nothing is cached then, so showing the tile again tries again
    box.innerHTML = nothing("Could not load this.");
    whenShownAgain(el, () => fillPaper(el).catch((e) => console.warn("desk", e)));
    return;
  }
  if (!d.books?.length) { box.innerHTML = nothing("Not in this build"); return; }
  const open = d.books.filter(isPending).length;
  const approval = open ? `${open} awaiting approval` : "";
  const link = el.querySelector("a.tt");
  if (d.books.every((b) => !hasRows(b))) {
    // nothing to draw yet: the books themselves fill the tile. Two to a row on the phone, where the tile
    // is as high as they need (the laptop grid keeps its place)
    el.style.setProperty("--ph", d.books.length > 2 ? "3" : "2");
    box.innerHTML = pendingHtml(d);
    link.setAttribute("aria-label", `Paper book, paper money, first close pending: ${d.books.map((x) => `${bookLabel(x)} against ${x.benchmark}${waitingFor(x)}`).join("; ")}.${approval ? ` ${approval}.` : ""}`);
    return;
  }
  const lines = d.books.filter(hasRows).map(bookLine);
  const days = Math.max(...lines.map((l) => l.dates.length));
  el.querySelector(".d-day").textContent = `day ${days}`;
  // a line needs two closes: before that the books are ranked, later the ones without a line are named below
  const long = lines.filter((l) => l.dates.length >= 2);
  const drawing = (w, h) => bookLines(w, h, long).replace('aria-label="Paper books since the start', 'aria-label="Paper books, model return since start');
  const rest = d.books.filter((b) => !hasRows(b) || b.model.nav.length < 2).map((b) => {
    const v = returnsOf(b).model;
    return `<span>${esc(bookLabel(b))} ${v == null ? "no close yet" : `<b class="mono ${tone(v)}">${fSgnPct(v, 2)}</b>`}</span>`;
  });
  const unfilled = missingText(d);
  const account = `<p class="d-small">Model returns, not the account${unfilled ? `: ${unfilled}` : ""}${approval ? ` · ${approval}` : ""}</p>`;
  box.innerHTML = long.length
    ? `${viz(drawing)}${rest.length ? `<p class="d-small pb-rest">${rest.join("")}</p>` : ""}<p class="d-small">Bold: ahead of its benchmark</p>${account}`
    : `${rankList(d.books)}${account}`;
  const said = d.books.map((b) => {
    const r = returnsOf(b);
    return r.model == null ? `${bookLabel(b)} no close yet` : `${bookLabel(b)} ${fSgnPct(r.model, 2)}${r.ahead ? ", ahead of its benchmark" : ""}`;
  }).join("; ");
  link.setAttribute("aria-label", `Paper book, paper money, day ${days}. Model return since start: ${said}.${unfilled ? ` ${unfilled}.` : ""}`);
  mountViz(box);
}

// ------------------------------------------------------------------ research (lab.json)
// Labels, order and figures as in lab-kit.js
const VLABEL = { pass: "Passed", inconclusive: "Not proven", no_edge: "No edge", lags_benchmark: "Trails benchmark", loses: "Loses" };
const VORDER = ["pass", "inconclusive", "no_edge", "lags_benchmark", "loses"];
const VCOLOR = { pass: "var(--up)", inconclusive: "var(--text)", no_edge: "var(--sec)", lags_benchmark: "var(--faint)", loses: "var(--down)" };
const isNum = (v) => typeof v === "number" && Number.isFinite(v);
const signed = (v, plus) => { if (!isNum(v)) return "–"; const s = Math.abs(v).toFixed(2); return `${v < 0 && +s ? "−" : plus && v > 0 && +s ? "+" : ""}${s}`; };
const isExcess = (s) => s?.sharpe_basis === "excess";

/** The number of checks a record misses (checksOf in lab-kit.js, without the wording). */
function fails(s) {
  const c = [];
  if (isNum(s.point)) c.push(s.point > 0);
  if (isNum(s.against_base?.diff_lo)) c.push(s.against_base.diff_lo > 0);
  if (isNum(s.lo)) c.push(s.lo > 0);
  if (isNum(s.double_cost)) c.push(s.double_cost > 0);
  if (isNum(s.deflated_sharpe)) c.push(s.deflated_sharpe >= 0.95);
  if (isNum(s.alpha_t)) c.push(s.alpha_t >= 2);
  if (isNum(s.holdout?.point)) c.push(s.holdout.point > 0);
  if (s.tradable === false) c.push(false);
  if (s.selection === "frozen_in_sample") c.push(false);
  return c.filter((ok) => !ok).length;
}

function resultsTile() {
  return tile({
    key: "results", title: "Full backtests", size: "half", phone: [2, 2], at: [1, 9], cls: "high", href: "#/research/list/result",
    right: '<span class="d-r mono"></span>', body: waiting,
  });
}
function closestTile() {
  return tile({
    key: "closest", title: "Strongest not passed", size: "medium", phone: [2, 5], at: [10, 7], href: "#/research/list",
    right: '<span class="d-r"></span>', body: waiting,
  });
}

function fillResults(el, records) {
  const count = Object.fromEntries(VORDER.map((v) => [v, records.filter((s) => s.verdict === v).length]));
  const shown = VORDER.filter((v) => v !== "pass" || count.pass > 0);
  el.querySelector(".d-r").textContent = `${count.pass} of ${records.length} passed`;
  let first = true;
  const units = VORDER.map((v) => Array.from({ length: count[v] }, (_, i) => {
    const gap = !i && !first;
    first = false;
    return `<i${gap ? ' class="g"' : ""} data-v="${v}" style="background:${VCOLOR[v]}"></i>`;
  }).join("")).join("");
  el.querySelector(".d-fill").innerHTML = `<div class="stack${shown.length > 4 ? " d-five" : ""}"><div class="units" aria-hidden="true">${units}</div>` +
    `<div class="legend">${shown.map((v) => `<span><i style="background:${VCOLOR[v]}"></i>${VLABEL[v]}<b>${count[v]}</b></span>`).join("")}</div></div>`;
  el.querySelector("a.tt").setAttribute("aria-label", `Strategies with a full backtest: ${count.pass} of ${records.length} passed, ${VORDER.slice(1).map((v) => `${VLABEL[v]} ${count[v]}`).join(", ")}`);
}

/** Open records (not closed by the audit, tradable, not passed), fewest missed checks first; ties keep file order. */
function closest(records) {
  const open = records.filter((s) => s.verdict !== "pass" && s.audit?.verdict !== "retire" && s.tradable !== false);
  const same = open.filter(isExcess); // records measured the same way, where there are any
  return (same.length ? same : open).map((s) => ({ s, n: fails(s) })).sort((a, b) => a.n - b.n).slice(0, 5).map((x) => x.s);
}

const plainName = (s) => String(s.name).split("·").pop().trim().replace(/ members as of each date$/, "");

/** The strategies that are Passed; while there is none, the open ones that miss the fewest checks. */
function pickRecords(records) {
  const good = records.filter((s) => s.verdict === "pass").slice(0, 6);
  return good.length ? good : closest(records);
}

/** A name that fits one line: cut before ":" or "," when long, unless any other record also begins with what is left. */
function recordName(s, records) {
  const full = plainName(s), cut = full.length > 28 ? full.split(/[:,]/)[0] : full;
  return records.some((o) => o !== s && plainName(o).startsWith(cut)) ? full : cut;
}

function fillClosest(el, records) {
  const list = pickRecords(records), passed = records.filter((s) => s.verdict === "pass").length;
  el.querySelector(".d-r").textContent = passed ? "not proven" : "none passed";
  if (passed) el.querySelector("a.tt").textContent = "Passed";
  const box = el.querySelector(".d-fill");
  if (!list.length) { box.innerHTML = nothing("No open record"); return; }
  const ends = list.flatMap((s) => [s.lo, s.hi, s.point]).filter(isNum);
  const scale = [Math.min(0, ...ends), Math.max(0, ...ends)];
  const names = list.map((s) => recordName(s, records));
  box.innerHTML = `<div class="rows top5 d-close">${list.map((s, i) => {
    const ir = s.metric === "information_ratio", fig = signed(s.point, ir);
    const marks = [s.in_sample ? "in sample" : "", !ir && !isExcess(s) ? "total" : ""].filter(Boolean);
    const measure = ir ? "information ratio" : isExcess(s) ? "Sharpe above T-bill" : "Sharpe, total return";
    return rowLink({
      href: `#/research/s/${encodeURIComponent(s.id)}`,
      label: [s.name, `${measure} ${fig}`, isNum(s.lo) && isNum(s.hi) ? `95% range ${signed(s.lo, true)} to ${signed(s.hi, true)}` : "", s.in_sample ? "in sample" : ""].filter(Boolean).join(", "),
      body: `<span class="nm"><span title="${esc(s.name)}">${esc(names[i])}</span>${marks.map((x) => `<small>${x}</small>`).join("")}</span>` +
        `<span class="n mono">${ir ? "<small>IR</small>" : ""}${fig}</span>` +
        `<span class="rb">${viz((w, h) => sharpeRange(w, h, s, scale))}</span>`,
    });
  }).join("")}</div>`;
  mountViz(box);
}

async function fillResearch(results, near) {
  const lab = await loadLab();
  const records = (lab?.strategies || []).filter((s) => !s.variant_of);
  if (!records.length) {
    for (const el of [results, near]) el.querySelector(".d-fill").innerHTML = nothing("Not in this build");
    return;
  }
  fillResults(results, records);
  fillClosest(near, records);
}

// ------------------------------------------------------------------ the board
function leadHtml(m) {
  const pick = pickLead(m), item = pick && findMarket(m, pick.id);
  const line = esc(leadLine(m));
  return `<div class="lead">${usNote(m)}<h1>${item ? `<a href="${esc(item.href)}">${line}</a>` : line}</h1></div>`;
}

export function initDesk() {
  registerBoard("desk", {
    path: "#/",
    title: "Desk",
    async render(root) {
      const m = await loadMarket().catch(() => null);
      const market = (fn) => (m ? fn(m) : "");
      root.innerHTML = `${m ? leadHtml(m) : ""}<div class="grid">${[
        m ? indexTiles(m) : failed("No market data in this build yet."),
        market(rangeTile),
        market(biggestTile),
        market(rotationBox),
        exchangesTile(),
        paperTile(),
        resultsTile(),
        closestTile(),
      ].join("")}</div>`;
      const part = (key) => root.querySelector(`[data-key="${key}"]`);
      const quiet = (el) => (e) => { console.warn("desk", e); const box = el.querySelector(".d-fill"); if (box) box.innerHTML = nothing("Could not load this."); };

      const range = part("range"), paper = part("paper"), results = part("results"), near = part("closest"), ex = part("exchanges");
      // not awaited: each file arrives on its own and only fills its own tiles
      if (range) fillRange(range, findMarket(m, "^NDX")).catch(quiet(range));
      fillPaper(paper).catch(quiet(paper));
      fillResearch(results, near).catch((e) => { quiet(results)(e); quiet(near)(e); });

      mountGlobe(ex.querySelector("canvas"));
      calendarReady.then(() => { if (ex.isConnected) refreshExchanges(ex); });
      const timer = setInterval(() => { if (ex.isConnected) refreshExchanges(ex); else clearInterval(timer); }, 30000);
    },
  });
}
