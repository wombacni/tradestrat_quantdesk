// "Compare strategies" (Paper board): the tested strategies over the last 12 months or the year to date.
// A tile with the three best and three worst, and a full view with the list, a chart rebased to 100 and a
// table. The address holds the period and the selection: #/paper/compare[/<1y|ytd>[/<id,id,…|none>]].
// Everything is read from data/compare.json (quantdesk/compare.py): backtest records, not the paper account.
import { registerView } from "./router.js";
import { tile, failed } from "./tiles.js";
import { getJSON } from "./util.js";
import { $, $$, esc, isNum, fPct, fSgnPct, dLong, dir, pill, auditTag, table, none, infoBtn, famLabel, VLABEL, TWO_JUDGMENTS } from "./lab-kit.js";
import { linesChart } from "./charts.js";
import { reveal } from "./reveal.js";

export const MAX = 6;
const PERIODS = { "1y": "Last 12 months", ytd: "Year to date" };
const BENCH = { SPY: { color: "var(--sec)", dash: "5 3", width: 1 }, QQQ: { color: "var(--faint)", dash: "2 3", width: 1.2 } };

export const loadCompare = () => getJSON("data/compare.json").then((d) => (d?.schema === 1 && d.strategies?.length ? d : null)).catch(() => null);

export const compareHref = (period = "1y", ids = null) =>
  `#/paper/compare${ids ? `/${period}/${ids.length ? ids.map(encodeURIComponent).join(",") : "none"}` : period === "1y" ? "" : `/${period}`}`;

/** Strategies with a return in the period, best first; then the others, by name. */
export function ranked(d, period) {
  const ret = (s) => s.periods?.[period]?.ret;
  return [...d.strategies].sort((a, b) => Number(isNum(ret(b))) - Number(isNum(ret(a))) || (ret(b) ?? 0) - (ret(a) ?? 0) || a.name.localeCompare(b.name));
}
/** The three best and three worst over 12 months. Overlay tests of another strategy are left out. */
export function extremes(d) {
  const list = ranked(d, "1y").filter((s) => !s.variant_of && isNum(s.periods?.["1y"]?.ret));
  const best = list.slice(0, 3);
  return { best, worst: list.slice(Math.max(best.length, list.length - 3)).reverse() };
}

const adviceWord = (s) => (s.advice ? `${s.advice.verdict}` : "");
const verdictWords = (s) => [VLABEL[s.verdict] || s.verdict, adviceWord(s)].filter(Boolean).join(" · ");

/** Why a strategy has no figures for the period, or "". */
export function missing(s, d, period) {
  if (s.periods?.[period]) return "";
  if (s.end && d.starts && s.end <= d.starts[period]) return `record ends ${dLong(s.end)}, before this period`;
  return s.daily ? "no figures for this period" : "no daily path";
}

// ------------------------------------------------------------------ the tile
export function tileHtml(d) {
  const size = { size: "large", phone: [2, 6] };
  const title = "Compare strategies";
  if (!d) return tile({ ...size, key: "compare", title, body: '<p class="cmp-none">No research results in this build.</p>' });
  const { best, worst } = extremes(d);
  const rows = (list) => list.map((s) => `<li><span class="cmp-nm"><span>${esc(s.name)}</span><small>${esc(verdictWords(s))}</small></span><b class="mono ${dir(s.periods["1y"].ret)}">${fSgnPct(s.periods["1y"].ret, 1)}</b></li>`).join("");
  const said = (list) => list.map((s) => `${s.name} ${fSgnPct(s.periods["1y"].ret, 1)}, ${verdictWords(s)}`).join("; ");
  const html = tile({
    ...size, key: "compare", title, href: "#/paper/compare", right: "backtest · 12 months",
    label: `${title}: backtest records, not the paper account. Best over 12 months: ${said(best)}. Worst: ${said(worst)}.`,
    body: `<div class="cmp-tile"><div><h4>Best</h4><ul>${rows(best)}</ul></div><div><h4>Worst</h4><ul>${rows(worst)}</ul></div></div>`,
  });
  // the whole width of the board, below everything else
  return html.replace(/--w:\d+;--h:\d+/, "--w:12;--h:3");
}

/** Adds the tile to the end of the Paper board. */
export async function addCompareTile(root) {
  const d = await loadCompare();
  let grid = $(".grid", root);
  if (!grid) {
    if (!d) return;
    root.insertAdjacentHTML("beforeend", '<div class="grid"></div>');
    grid = $(".grid", root);
  }
  grid.insertAdjacentHTML("beforeend", tileHtml(d));
}

// ------------------------------------------------------------------ the view
/** The lines of the chart from the period's first day, each 100 there. */
export function series(d, period, chosen) {
  const from = Math.max(0, d.dates.indexOf(d.starts?.[period]));
  const x = d.dates.slice(from);
  const rebased = (path) => {
    const base = path?.[from];
    return isNum(base) ? path.slice(from).map((v) => (isNum(v) ? (v / base) * 100 : null)) : null;
  };
  const lines = [];
  for (const { s, slot } of chosen) {
    const values = s.periods?.[period] && rebased(s.path);
    if (values) lines.push({ name: s.name, values, color: `var(--cmp-c${slot + 1})`, width: 1.8 });
  }
  for (const [name, style] of Object.entries(BENCH)) {
    const values = rebased(d.benchmarks?.[name]);
    if (values) lines.push({ name, values, ...style });
  }
  return { x, series: lines };
}

const last = (values) => { for (let i = values.length - 1; i >= 0; i--) if (isNum(values[i])) return values[i]; return null; };

function tableHtml(d, period, chosen) {
  if (!chosen.length) return none("Choose up to six strategies below.");
  return table({
    cls: "cmp-tb",
    head: ["Strategy", "Return", "Volatility", "Largest loss", "Minus SPY", "Record ends"],
    fold: { 2: 3, 4: 1, 5: [0, (end) => `ends ${end}`] },
    rows: chosen.map(({ s, slot }) => {
      const p = s.periods?.[period], why = missing(s, d, period);
      const note = [why || (s.daily ? "" : "no daily path: return from the record's figures"), s.tradable ? "" : "not tradable"].filter(Boolean).join(" · ");
      const excess = isNum(p?.ret) && isNum(p?.spy) ? p.ret - p.spy : null;
      return {
        cells: [
          `<span class="cmp-name"><i class="cmp-key" style="--k:var(--cmp-c${slot + 1})"></i><a class="rv-link" href="#/research/s/${encodeURIComponent(s.id)}">${esc(s.name)}</a></span>
           <span class="cmp-marks">${pill(s.verdict)}${auditTag(s.advice)}</span>${note ? `<span class="cmp-why">${esc(note)}</span>` : ""}`,
          `<span class="${dir(p?.ret)}">${fSgnPct(p?.ret, 1)}</span>`,
          fPct(p?.vol, 1),
          fSgnPct(p?.mdd, 1),
          `<span class="${dir(excess)}">${fSgnPct(excess, 1)}</span>`,
          s.end ? dLong(s.end) : "–",
        ],
      };
    }),
  });
}

function rowHtml(s) {
  const bits = [famLabel(s.family), verdictWords(s), s.daily ? "daily path" : "no daily path"].filter(Boolean);
  return `<li data-id="${esc(s.id)}" data-find="${esc(`${s.name} ${s.id} ${bits.join(" ")}`.toLowerCase())}"><label class="cmp-row"><input type="checkbox" value="${esc(s.id)}"><span class="cmp-nm"><span>${esc(s.name)}</span><small>${esc(bits.join(" · "))}</small></span><b class="mono"></b></label></li>`;
}

async function open(el, params, ctx) {
  ctx.setHead({ title: "Compare strategies" });
  const d = await loadCompare();
  if (ctx.signal.aborted) return;
  if (!d) { el.innerHTML = failed("No research results in this build yet."); return; }
  ctx.setHead({ title: "Compare strategies", tags: d.synthetic ? ['<span class="synth">Synthetic benchmark</span>'] : [] });

  let period = params.period;
  const byId = new Map(d.strategies.map((s) => [s.id, s]));
  // id -> colour slot; without a selection in the address the three best are chosen
  const picked = new Map();
  const want = params.ids ?? ranked(d, period).filter((s) => !s.variant_of && s.periods?.[period]).slice(0, 3).map((s) => s.id);
  for (const id of want) if (byId.has(id) && picked.size < MAX) picked.set(id, picked.size);
  const chosen = () => [...picked].map(([id, slot]) => ({ s: byId.get(id), slot }));

  el.innerHTML = `<div class="cmp">
    <p class="cmp-say">Backtest records, not the paper account. Each record ends on the date shown. A strategy not marked Passed did not pass the desk's bar; the tag beside it is the advice. ${infoBtn("cmp-about", "Compare strategies")}</p>
    <div class="info" id="cmp-about"><p>Net daily returns of each research record, after its assumed costs, up to ${dLong(d.asof)} at the latest. A period starts at the last close on or before a year ago, or at the last close of last year. Minus SPY compares the same days.${d.strategies.some((s) => !s.daily) ? " A record whose daily returns would give away one instrument's prices has no daily path: it shows its year-to-date return where its figures hold one, and no line." : ""}</p><p>${TWO_JUDGMENTS}</p></div>
    <div class="cmp-main">
      <div class="seg" role="group" aria-label="Period">${Object.entries(PERIODS).map(([k, l]) => `<button type="button" data-p="${k}" aria-pressed="${k === period}"><span>${l}</span></button>`).join("")}</div>
      <div class="readout cmp-read"></div>
      <div class="plot cmp-plot"></div>
      <div class="cmp-table"></div>
    </div>
    <section class="cmp-pick" aria-label="Choose strategies">
      <div class="cmp-head"><h3>Strategies</h3><span class="cmp-count" role="status"></span></div>
      <input type="search" class="cmp-find" placeholder="Search" aria-label="Search the tested strategies" autocomplete="off" enterkeyhint="search">
      <ul class="cmp-list"></ul>
      <p class="rs-none cmp-nothing" hidden>Nothing found.</p>
    </section></div>`;

  const read = $(".cmp-read", el), plot = $(".cmp-plot", el), list = $(".cmp-list", el), find = $(".cmp-find", el);
  let lines = series(d, period, chosen());
  const readout = (i) => {
    const at = (s) => (i == null ? last(s.values) : s.values[i]);
    const row = (label, value, color = "transparent") => `<span><i class="cmp-key" style="--k:${color}"></i><em>${esc(label)}</em> <b>${value}</b></span>`;
    read.innerHTML = [
      row(i == null ? "Start = 100 on" : "On", dLong(i == null ? lines.x[0] : lines.x[i])),
      ...lines.series.map((s) => row(s.name, isNum(at(s)) ? at(s).toFixed(1) : "–", s.color)),
    ].join("");
  };
  const chart = linesChart(plot, { ...lines, base: 100, fmt: (v) => v.toFixed(0), label: "Growth of 100 over the period", signal: ctx.signal, onRead: readout });

  const address = () => ctx.replace(compareHref(period, [...picked.keys()]));
  const marks = () => {
    for (const li of list.children) {
      const box = $("input", li), on = picked.has(li.dataset.id);
      box.checked = on;
      box.disabled = !on && picked.size >= MAX;
      li.style.setProperty("--k", on ? `var(--cmp-c${picked.get(li.dataset.id) + 1})` : "var(--line)");
    }
    $(".cmp-count", el).textContent = `${picked.size} of ${MAX} selected`;
  };
  const draw = () => {
    lines = series(d, period, chosen());
    chart.redraw(lines);
    readout(null);
    $(".cmp-table", el).innerHTML = tableHtml(d, period, chosen());
    marks();
  };
  const fill = () => { // the list in the order of the period; only a change of period reorders it
    list.innerHTML = ranked(d, period).map(rowHtml).join("");
    for (const li of list.children) {
      const s = byId.get(li.dataset.id), ret = s.periods?.[period]?.ret, b = $("b", li);
      b.textContent = isNum(ret) ? fSgnPct(ret, 1) : "–";
      b.className = `mono ${dir(ret)}`;
    }
    filter();
  };
  const filter = () => {
    const q = find.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const li of list.children) {
      li.hidden = !q.every((w) => li.dataset.find.includes(w));
      shown += !li.hidden;
    }
    $(".cmp-nothing", el).hidden = shown > 0;
  };

  find.addEventListener("input", filter, { signal: ctx.signal });
  list.addEventListener("change", (e) => {
    const id = e.target.value;
    if (!e.target.checked) picked.delete(id);
    else if (picked.size < MAX) picked.set(id, [...Array(MAX).keys()].find((k) => ![...picked.values()].includes(k)));
    draw();
    address();
    // several are picked in a row: the reader is asked, not moved
    reveal($(".cmp-main", el), { from: list, back: "Back to the list", ask: `${picked.size} selected, see chart`, signal: ctx.signal });
  }, { signal: ctx.signal });
  $(".seg", el).addEventListener("click", (e) => {
    const b = e.target.closest("button[data-p]");
    if (!b || b.dataset.p === period) return;
    period = b.dataset.p;
    $$("button[data-p]", el).forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
    fill();
    draw();
    address();
  }, { signal: ctx.signal });

  fill();
  draw();
  if (!params.ids) address(); // the link now says what is shown
}

/** `#/paper/compare[/<period>[/<ids>]]` */
export function matchCompare(parts) {
  if (parts[0] !== "paper" || parts[1] !== "compare" || parts.length > 4) return null;
  const period = PERIODS[parts[2]] ? parts[2] : "1y";
  const ids = parts[3] ? (parts[3] === "none" ? [] : parts[3].split(",")) : null;
  return { period, ids };
}

export function initCompare() {
  registerView({ match: matchCompare, open });
}
