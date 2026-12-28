// Tab "Returns": monthly heat table, calendar years, rolling 12 months, distribution of monthly returns.
import { esc } from "./util.js";
import { barsChart, heatTable, bindHeat, heatStyle, readoutHtml } from "./charts-lab.js";
import { isNum, fNum, fPct, fSgnPct, dir, MONTHS, table, card, none, capCls, more, whyNoDaily } from "./lab-kit.js";
import { C, legend, lineBlock } from "./strategy-overview.js";
import { reveal } from "./reveal.js";

export function render(root, t, { bmName, signal }) {
  const grid = t.tables?.monthly_grid, cy = t.tables?.calendar_years || [], c = t.curves || {};
  const held = !!t.daily_withheld;
  const hist = t.tables?.monthly_histogram;
  const roll = [["ret", "Return", c.rolling_return_12m, (v) => fPct(v, 0)], ["sh", "Sharpe, total return", c.rolling_sharpe_12m, (v) => fNum(v, 1)], ["ex", "Excess", c.rolling_excess_return_12m ? { strategy: c.rolling_excess_return_12m } : null, (v) => fSgnPct(v, 0)]].filter((r) => r[2] && r[2].strategy);
  root.innerHTML = `
    ${card("Monthly returns", grid?.years?.length ? `<div class="scroll-x sv-heat"></div><div class="readout sv-heatread" aria-live="polite">Tap a month for its return.</div>` : none(held ? whyNoDaily(t) : "No monthly table in this record."), { meta: "% per month", info: "Each cell is one calendar month, compounded from the daily returns; the last column is the whole year. Green is a gain, red a loss, the deeper the colour the bigger the move. Tap a cell for its value." })}
    <div class="sv-pair sv-rtpair">
      ${card("Calendar years", cy.length ? `<div class="sv-ytable"></div>` : none("No calendar-year table in this record."), { meta: `${cy.length} years`, info: cy.length ? "Returns compound the daily figures." : "" })}
      ${card("Rolling 12 months", roll.length ? `<div class="seg sv-rollsel" role="group" aria-label="Rolling 12 months">${roll.map(([k, l], i) => `<button type="button" data-k="${k}" aria-pressed="${!i}"><span>${l}</span></button>`).join("")}</div><div class="sv-roll"></div>` : none(held ? whyNoDaily(t, "No rolling figures: ") : "The record is too short for a 12-month window."), { meta: "trailing 252 days", info: "Return, total-return Sharpe or excess return over the benchmark measured over the trailing twelve months, so you can see whether the edge is steady or came in one stretch. The first year of the file has no value." })}
    </div>
    ${card("Distribution of monthly returns", hist?.bins?.length ? `<div class="sv-hist"></div>` : none(held ? whyNoDaily(t, "No histogram: ") : "No histogram in this record."), { meta: "number of months", info: "How many months fell in each return band. A strategy whose bars sit to the right of the benchmark's, or with a thinner left tail, has smaller bad months." })}`;
  const $ = (s) => root.querySelector(s);

  if (grid?.years?.length) {
    const months = grid.months || MONTHS;
    const yrs = grid.years.map((y, i) => i).reverse(); // newest first
    const all = grid.returns.flat().filter(isNum).map(Math.abs).sort((a, b) => a - b);
    const scale = Math.max(0.02, all[Math.floor(all.length * 0.9)] || 0.05);
    $(".sv-heat").innerHTML = heatTable({
      rows: yrs.map((i) => String(grid.years[i])), cols: months, values: yrs.map((i) => grid.returns[i]),
      fmt: (v) => fNum(isNum(v) ? v * 100 : v, 1), color: (v) => heatStyle(v, scale), cls: "mh",
      totals: yrs.map((i) => ({ text: fNum(isNum(grid.year_total[i]) ? grid.year_total[i] * 100 : null, 1), style: heatStyle(grid.year_total[i], scale * 2.5) })), totalHead: "Year",
    });
    bindHeat($(".sv-heat"), (r, col) => {
      const i = yrs[r], v = grid.returns[i][col];
      $(".sv-heatread").innerHTML = `<span>${months[col]} ${grid.years[i]}: <b class="${dir(v)}">${fSgnPct(v)}</b></span>`;
      reveal($(".sv-heatread"), { from: root.querySelector(".sv-heat td.sel"), back: "Back to the table", signal });
    }, { signal });
  }

  if (cy.length) {
    const anyBm = cy.some((r) => isNum(r.benchmark)), anyEw = cy.some((r) => isNum(r.bench_ew)), top = cy.slice().reverse();
    $(".sv-ytable").innerHTML = table({
      head: ["Year", "Strategy", ...(anyBm ? [esc(bmName)] : []), ...(anyEw ? ["Equal-weight"] : []), ...(anyBm ? ["Excess"] : [])],
      rows: top.map((r, i) => ({ cls: capCls(i, 10), grp: "sv-yrs", cells: [`${r.year}${r.partial ? "*" : ""}`, `<span class="${dir(r.strategy)}">${fPct(r.strategy)}</span>`, ...(anyBm ? [fPct(r.benchmark)] : []), ...(anyEw ? [fPct(r.bench_ew)] : []), ...(anyBm ? [`<span class="${dir(r.excess_vs_benchmark)}">${fSgnPct(r.excess_vs_benchmark)}</span>`] : [])] })),
    }) + `<div class="more-wrap">${more("sv-yrs", cy.length, 10)}</div>${cy.some((r) => r.partial) ? `<p class="sv-foot">* partial year</p>` : ""}`;
  }

  if (roll.length) {
    let part = null;
    signal.addEventListener("abort", () => part?.abort(), { once: true });
    const draw = (k) => {
      const [, label, d, f] = roll.find((r) => r[0] === k);
      part?.abort();
      part = new AbortController();
      const box = document.createElement("div");
      box.className = "sv-chart";
      $(".sv-roll").replaceChildren(box);
      lineBlock(box, { x: c.dates, zero: true, fmt: f, signal: part.signal, label: `Rolling 12 months, ${label}`, series: [
        { name: "Strategy", values: d.strategy, color: C.strategy, width: 1.75 },
        ...(d.benchmark ? [{ name: bmName, values: d.benchmark, color: C.bm, width: 1.25 }] : []),
      ] });
    };
    draw(roll[0][0]);
    const sel = $(".sv-rollsel");
    sel.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-k]");
      if (!b) return;
      sel.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      draw(b.dataset.k);
    }, { signal });
  }

  if (hist?.bins?.length) {
    const bw = hist.bin_width || 0.01, d = bw < 0.01 ? 1 : 0, bins = hist.bins;
    const anyBm = bins.some((b) => isNum(b.benchmark_count));
    const series = [{ name: "Strategy", values: bins.map((b) => b.strategy_count), color: C.strategy }, ...(anyBm ? [{ name: bmName, values: bins.map((b) => b.benchmark_count), color: C.bm }] : [])];
    const box = $(".sv-hist");
    box.innerHTML = `<div class="readout sv-read" aria-live="polite"></div><div class="sv-plot"></div>${legend(series)}`;
    const count = (v) => (isNum(v) ? String(v) : "–");
    const show = (i) => {
      box.querySelector(".readout").innerHTML = i == null ? "Tap a band for its count." : readoutHtml([
        ["Band", `${fPct(bins[i].bin_lo, d)} to ${fPct(bins[i].bin_hi, d)}`],
        ...series.map((s) => [s.name, count(s.values[i])]),
      ]);
    };
    show(null);
    barsChart(box.querySelector(".sv-plot"), { cats: bins.map((b) => fPct(b.bin_lo, d)), series, fmt: (v) => String(Math.round(v)), signal, label: "Distribution of monthly returns", onRead: show });
  }
}
