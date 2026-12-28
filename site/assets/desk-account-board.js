// The Paper board's tiles of our own account: its overview tile (the Alpaca account uses the same one), a tile per
// book, the largest positions and the way to a new trade. Figures and words come from desk-account-data.js.
import { tile } from "./tiles.js";
import { viz } from "./viz.js";
import { esc, isNum, fSgnPct, dShort } from "./lab-kit.js";
import { icon } from "./icons.js";
import { tone } from "./paper-data.js";
import { bookMini, courseLine } from "./charts-paper.js";
import { deskHref, tradeHref, fUsd, whenText, asofOf, splitOf, positionsOf, waitingOf, sinceStart, duringToday, nextText, nameFor, AFTERWARDS } from "./desk-account-data.js";

const put = (html, w, h) => html.replace(/--w:\d+;--h:\d+/, `--w:${w};--h:${h}`);

// ------------------------------------------------------------------ the overview
/** Our account in the shape of an overview tile. */
export function deskOverview(d) {
  const s = splitOf(d), day = duringToday(d), start = sinceStart(d), today = day.value.length >= 2;
  return {
    equity: d.equity, today: d.today, todayWord: "Today", ret: d.ret, start: d.start, when: whenText(asofOf(d)),
    split: [["Long", s.long], ...(s.short < 0 ? [["Short", s.short]] : []), ["Cash", s.cash]],
    values: today ? day.value : start.value, base: 0, span: today ? "today" : "since the start",
  };
}

/** One account: value, today, since the start, a small line, where the money is and the time of the figures. */
export function overviewTile({ key, title, href, equity, today, todayWord, ret, start, when, split, values, base, span, w, c, filled }) {
  const since = `Since ${start ? dShort(start) : "the start"}`;
  const line = values.filter(isNum).length >= 2;
  const label = `${title}, paper money, ${when}: ${fUsd(equity)}${isNum(today) ? `, ${todayWord.toLowerCase()} ${fSgnPct(today, 2)}` : ""}${isNum(ret) ? `, ${fSgnPct(ret, 2)} ${since.toLowerCase()}` : ""}. ${split.map(([k, v]) => `${k} ${fUsd(v)}`).join(", ")}`;
  const stat = (k, v) => (isNum(v) ? `<div><dt>${esc(k)}</dt><dd class="mono ${tone(v)}">${fSgnPct(v, 2)}</dd></div>` : "");
  return put(tile({
    key, title, href, label, size: "wide", at: [c, 1], phone: [2, 3], cls: `da-over ${filled ? "signal" : "high"}`,
    right: `<span class="mono">${esc(when)}</span>`,
    body: `<div class="da-top"><p class="da-eq mono">${fUsd(equity)}</p><dl>${stat(todayWord, today)}${stat(since, ret)}</dl></div>
      ${line ? viz((x, y) => courseLine(x, y, values, { base: base ?? values.find(isNum), label: `${title} ${span}` }), "da-line") : '<div class="da-line"></div>'}
      <p class="da-split">${split.map(([k, v]) => `<span>${esc(k)} <b class="mono">${fUsd(v)}</b></span>`).join("")}${line ? `<span class="da-what">line: ${esc(span)}</span>` : ""}</p>`,
  }), w, 3);
}

// ------------------------------------------------------------------ the books
const dot = (b) => (b.kind === "own" ? "" : `<span class="da-mk${b.market === "open" ? " on" : ""}"><i></i>${b.market === "open" ? "open" : "closed"}</span>`);

function bookTile(b, c, r, w) {
  const s = sinceStart(b), own = b.kind === "own", n = (b.positions || []).length, wait = waitingOf(b).length;
  const bench = b.benchmark && isNum(b.bench_ret) ? `${b.benchmark} ${fSgnPct(b.bench_ret, 2)}` : "";
  const next = b.next ? `Next ${nextText(b.next)}` : "";
  const foot = own ? [n ? `${n} ${n === 1 ? "position" : "positions"}` : "No position yet", wait ? `${wait} waiting` : ""].filter(Boolean).join(" · ") : next;
  const moved = s.value.filter(isNum).length >= 2 && (n || (b.trades || []).length);
  return put(tile({
    key: `desk-${b.id}`, title: b.short, href: deskHref(b.id), size: "medium", at: [c, r], phone: [2, 3], cls: "da-book", right: dot(b),
    label: [`${b.short}, paper money: ${fUsd(b.equity)}`, `${fSgnPct(b.ret, 2)} since the start`, bench, `today ${fSgnPct(b.today, 2)}`, own ? "" : `market ${b.market}`, foot].filter(Boolean).join(", "),
    body: `<div class="da-b"><div class="da-fig"><p class="da-eq mono">${fUsd(b.equity)}</p>
        <p class="da-two"><b class="mono ${tone(b.ret)}">${fSgnPct(b.ret, 2)}</b> <span>since start</span></p>
        ${bench ? `<p class="da-two"><b class="mono">${esc(bench.split(" ")[1])}</b> <span>${esc(b.benchmark)}</span></p>` : ""}
        <p class="da-two"><b class="mono ${tone(b.today)}">${fSgnPct(b.today, 2)}</b> <span>today</span></p></div>
      ${moved ? viz((x, y) => bookMini(x, y, { model: s.value, benchmark: s.bench }, { label: `${b.short} since the start${b.benchmark ? `, dashed ${b.benchmark}` : ""}` }), "da-line") : '<div class="da-line"></div>'}</div>
      <p class="da-foot">${esc(foot)}</p>`,
  }), w, 4);
}

const MOST = 9;
function positionsTile(d, c, r, w) {
  const all = positionsOf(d), rows = all.slice(0, MOST);
  const said = rows.slice(0, 5).map((p) => `${p.symbol}${p.side === "short" ? " short" : ""} ${fUsd(p.value)}, today ${fSgnPct(p.today, 2)}`).join("; ");
  return put(tile({
    key: "desk-positions", title: "Largest positions", href: deskHref("", "positions"), size: "medium", at: [c, r], phone: [2, 4], cls: "deep", right: `<span class="mono">${all.length}</span>`,
    label: `Largest positions of our account: ${said || "none"}`,
    body: rows.length ? `<ul class="da-pos">${rows.map((p) => `<li><b class="mono">${esc(p.symbol)}</b><small>${p.side === "short" ? "short" : esc(nameFor(p))}</small><span class="mono">${fUsd(p.value)}</span><span class="mono ${tone(p.today)}">${fSgnPct(p.today, 2)}</span></li>`).join("")}</ul>` : '<p class="pb-none">No position yet</p>',
  }), w, 4);
}

/** The heading with "Add a trade", a tile per book and the largest positions. */
export function deskSection(d) {
  const n = d.books.length, per = n <= 3 ? n + 1 : 4, w = 12 / per;
  const tiles = d.books.map((b, i) => bookTile(b, 1 + (i % per) * w, 1 + Math.floor(i / per) * 4, w));
  const left = per - (n % per); // the positions take what the last row leaves
  tiles.push(positionsTile(d, 1 + (n % per) * w, 1 + Math.floor(n / per) * 4, left * w));
  return `<section class="pb-sec" aria-labelledby="pb-ours"><header class="pb-h"><h2 id="pb-ours">Our account</h2><p>${esc([AFTERWARDS, ...(d.notes || [])].join(" "))}</p><a class="pill dk-add" href="${tradeHref()}">${icon("plus", 16)}Add a trade</a></header>
    <div class="grid">${tiles.join("")}</div></section>`;
}
