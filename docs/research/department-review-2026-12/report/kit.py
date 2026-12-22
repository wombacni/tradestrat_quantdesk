"""SVG chart helpers and page shell for the department review PDF (no dependencies)."""
from __future__ import annotations

import base64
import html
import math
from pathlib import Path

ROOT = Path("<repo>")
BLUE, INK, SOFT, LINE, FAINT = "#2f6fed", "#15171a", "#6b7078", "#dfe2e6", "#f4f5f7"
GREEN, RED, GREY = "#1f9d6b", "#d2483c", "#a9aeb6"
PALETTE = [BLUE, "#15171a", "#1f9d6b", "#8a63d2", "#d2483c", "#a9aeb6", "#c98a1b", "#2aa3b8"]


def esc(t: object) -> str:
    return html.escape(str(t))


def num(v: float, d: int = 2) -> str:
    s = f"{v:.{d}f}"
    return s.replace("-", "\u2212")


def _font(name: str) -> str:
    data = (ROOT / "site/assets/fonts" / name).read_bytes()
    return base64.b64encode(data).decode()


def css() -> str:
    return f"""
@font-face {{ font-family: Geist; src: url(data:font/woff2;base64,{_font('Geist-Variable.woff2')}) format('woff2'); font-weight: 100 900; }}
@font-face {{ font-family: 'Geist Mono'; src: url(data:font/woff2;base64,{_font('GeistMono-Variable.woff2')}) format('woff2'); font-weight: 100 900; }}
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{ font-family: Geist, 'Helvetica Neue', sans-serif; color: {INK}; font-size: 9.4pt; line-height: 1.45; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
.page {{ width: 210mm; height: 297mm; padding: 17mm 17mm 15mm; position: relative; page-break-after: always; overflow: hidden; }}
.page:last-child {{ page-break-after: auto; }}
.foot {{ position: absolute; left: 17mm; right: 17mm; bottom: 8mm; display: flex; justify-content: space-between; font-size: 7pt; color: {SOFT}; font-family: 'Geist Mono', monospace; letter-spacing: .02em; }}
.kicker {{ font-family: 'Geist Mono', monospace; font-size: 7.2pt; letter-spacing: .12em; text-transform: uppercase; color: {BLUE}; margin: 0 0 2.5mm; }}
h1 {{ font-size: 21pt; line-height: 1.12; font-weight: 620; letter-spacing: -.02em; margin: 0 0 3mm; }}
h2 {{ font-size: 11pt; font-weight: 620; margin: 5.5mm 0 1.6mm; letter-spacing: -.005em; }}
h3 {{ font-size: 8pt; font-weight: 600; margin: 0 0 1mm; color: {SOFT}; text-transform: uppercase; letter-spacing: .08em; font-family: 'Geist Mono', monospace; }}
p {{ margin: 0 0 2.2mm; }}
.lead {{ font-size: 11pt; line-height: 1.42; color: #2b2e33; max-width: 160mm; margin-bottom: 4mm; }}
.soft {{ color: {SOFT}; }}
.small {{ font-size: 7.8pt; color: {SOFT}; line-height: 1.4; }}
.mono {{ font-family: 'Geist Mono', monospace; }}
b, strong {{ font-weight: 620; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7mm; }}
.cols3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5mm; }}
.c64 {{ display: grid; grid-template-columns: 1.5fr 1fr; gap: 7mm; }}
.c46 {{ display: grid; grid-template-columns: 1fr 1.5fr; gap: 7mm; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 3mm 0 4mm; }}
.tile {{ border: .3mm solid {LINE}; border-radius: 2mm; padding: 3mm 3.2mm 2.6mm; }}
.tile .v {{ font-family: 'Geist Mono', monospace; font-size: 16pt; font-weight: 560; letter-spacing: -.02em; line-height: 1.1; }}
.tile .l {{ font-size: 7.4pt; color: {SOFT}; margin-top: 1mm; line-height: 1.3; }}
.tile.accent {{ background: {INK}; color: #fff; border-color: {INK}; }}
.tile.accent .l {{ color: #c9cdd3; }}
.card {{ border: .3mm solid {LINE}; border-radius: 2mm; padding: 3.5mm 4mm; margin-bottom: 3mm; }}
.card.fill {{ background: {FAINT}; border-color: {FAINT}; }}
.card.dark {{ background: {INK}; color: #fff; border-color: {INK}; }}
.card.dark .soft, .card.dark .small {{ color: #c9cdd3; }}
.card.dark h3 {{ color: #9aa0a8; }}
.card p:last-child {{ margin-bottom: 0; }}
ul {{ margin: 0 0 2mm; padding-left: 4mm; }}
li {{ margin-bottom: 1.1mm; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8pt; }}
th {{ text-align: left; font-weight: 560; color: {SOFT}; font-size: 7pt; text-transform: uppercase; letter-spacing: .06em; padding: 1.2mm 1.5mm; border-bottom: .3mm solid {INK}; font-family: 'Geist Mono', monospace; }}
td {{ padding: 1.25mm 1.5mm; border-bottom: .2mm solid {LINE}; vertical-align: top; }}
td.n, th.n {{ text-align: right; font-family: 'Geist Mono', monospace; white-space: nowrap; }}
.tag {{ display: inline-block; font-family: 'Geist Mono', monospace; font-size: 6.6pt; letter-spacing: .05em; text-transform: uppercase; padding: .5mm 1.6mm; border-radius: 1mm; background: {FAINT}; color: {SOFT}; white-space: nowrap; }}
.tag.go {{ background: #e3f4ec; color: #137a50; }}
.tag.no {{ background: #fbe7e4; color: #a8362c; }}
.tag.wait {{ background: #e6eefd; color: #2456c4; }}
.cap {{ font-size: 7.4pt; color: {SOFT}; margin-top: 1mm; line-height: 1.35; }}
svg text {{ font-family: 'Geist Mono', monospace; }}
.cover {{ background: {INK}; color: #fff; padding: 24mm 20mm; }}
.cover h1 {{ font-size: 34pt; line-height: 1.05; max-width: 150mm; margin-top: 52mm; }}
.cover .kicker {{ color: #7fa6ff; }}
.cover .lead {{ color: #d4d8de; font-size: 12.5pt; max-width: 150mm; margin-top: 7mm; }}
.cover .meta {{ position: absolute; left: 20mm; right: 20mm; bottom: 20mm; display: grid; grid-template-columns: repeat(4, 1fr); gap: 6mm; font-size: 8pt; color: #b7bcc4; border-top: .2mm solid #3a3e45; padding-top: 5mm; }}
.cover .meta b {{ display: block; color: #fff; font-family: 'Geist Mono', monospace; font-size: 15pt; font-weight: 540; margin-bottom: 1mm; }}
.step {{ display: grid; grid-template-columns: 9mm 1fr; gap: 2mm; margin-bottom: 2.6mm; }}
.step .i {{ font-family: 'Geist Mono', monospace; color: {BLUE}; font-size: 10pt; font-weight: 600; }}
"""


def page(body: str, n: int, title: str = "QuantDesk department review") -> str:
    return (f'<section class="page">{body}<div class="foot"><span>{esc(title)} · 22 Dec 2026</span>'
            f'<span>{n:02d}</span></div></section>')


def forest(rows, width=520, row_h=19, lo=-1.0, hi=1.8, label_w=150, unit="Sharpe", ref=None, value_w=92):
    """rows: (label, value, lo, hi, colour or None, extra dot value or None)."""
    plot_w = width - label_w - value_w
    h = row_h * len(rows) + 26
    x = lambda v: label_w + (max(lo, min(hi, v)) - lo) / (hi - lo) * plot_w
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%">']
    ticks = [t / 2 for t in range(math.ceil(lo * 2), math.floor(hi * 2) + 1)]
    for t in ticks:
        out.append(f'<line x1="{x(t):.1f}" y1="6" x2="{x(t):.1f}" y2="{h-18}" stroke="{INK if t == 0 else LINE}" stroke-width="{0.9 if t == 0 else 0.6}"/>')
        out.append(f'<text x="{x(t):.1f}" y="{h-6}" font-size="7" fill="{SOFT}" text-anchor="middle">{num(t,1)}</text>')
    if ref is not None:
        out.append(f'<line x1="{x(ref):.1f}" y1="6" x2="{x(ref):.1f}" y2="{h-18}" stroke="{BLUE}" stroke-width="0.8" stroke-dasharray="3 2"/>')
    for i, r in enumerate(rows):
        label, v, l, u = r[0], r[1], r[2], r[3]
        col = r[4] if len(r) > 4 and r[4] else INK
        y = 8 + row_h * i + row_h / 2
        out.append(f'<text x="0" y="{y+2.6:.1f}" font-size="7.6" fill="{INK}" style="font-family:Geist,sans-serif">{esc(label)}</text>')
        if l is not None and u is not None:
            out.append(f'<line x1="{x(l):.1f}" y1="{y:.1f}" x2="{x(u):.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="1.6" stroke-linecap="round" opacity=".45"/>')
        if len(r) > 5 and r[5] is not None:
            out.append(f'<circle cx="{x(r[5]):.1f}" cy="{y:.1f}" r="2.6" fill="#fff" stroke="{col}" stroke-width="1.2"/>')
        out.append(f'<circle cx="{x(v):.1f}" cy="{y:.1f}" r="3.3" fill="{col}"/>')
        txt = num(v) + (f"  [{num(l,1)}, {num(u,1)}]" if l is not None and u is not None else "")
        out.append(f'<text x="{width}" y="{y+2.6:.1f}" font-size="7.2" fill="{SOFT}" text-anchor="end">{txt}</text>')
    out.append("</svg>")
    return "".join(out)


def hbars(rows, width=520, row_h=17, label_w=170, lo=None, hi=None, fmt=lambda v: num(v), colour=None):
    """rows: (label, value[, colour])."""
    vals = [r[1] for r in rows]
    lo = min(0, min(vals)) if lo is None else lo
    hi = max(0, max(vals)) if hi is None else hi
    if hi == lo:
        hi = lo + 1
    plot_w = width - label_w - 48
    x = lambda v: label_w + (v - lo) / (hi - lo) * plot_w
    h = row_h * len(rows) + 6
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%">']
    out.append(f'<line x1="{x(0):.1f}" y1="0" x2="{x(0):.1f}" y2="{h}" stroke="{INK}" stroke-width=".7"/>')
    for i, r in enumerate(rows):
        y = 3 + row_h * i
        col = (r[2] if len(r) > 2 and r[2] else colour) or (BLUE if r[1] >= 0 else GREY)
        x0, x1 = sorted((x(0), x(max(lo, min(hi, r[1])))))
        out.append(f'<text x="0" y="{y+row_h/2+2.2:.1f}" font-size="7.6" fill="{INK}" style="font-family:Geist,sans-serif">{esc(r[0])}</text>')
        out.append(f'<rect x="{x0:.1f}" y="{y+2.5:.1f}" width="{max(0.8, x1-x0):.1f}" height="{row_h-6}" rx="1.5" fill="{col}"/>')
        tx = x1 + 4 if r[1] >= 0 else x0 - 4
        anchor = "start" if r[1] >= 0 else "end"
        out.append(f'<text x="{tx:.1f}" y="{y+row_h/2+2.4:.1f}" font-size="7.2" fill="{SOFT}" text-anchor="{anchor}">{fmt(r[1])}</text>')
    out.append("</svg>")
    return "".join(out)


def lines(series, width=520, height=190, log=False, ylab="", yfmt=lambda v: num(v, 1), zero=False, pad_r=86):
    """series: list of (name, [(x_float, y)], colour or None, dash or None). x in fractional years."""
    xs = [p[0] for s in series for p in s[1]]
    ys = [p[1] for s in series for p in s[1]]
    f = (lambda v: math.log(v)) if log else (lambda v: v)
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(map(f, ys)), max(map(f, ys))
    if zero:
        y0, y1 = min(y0, 0), max(y1, 0)
    pad_l, pad_t, pad_b = 30, 8, 18
    X = lambda v: pad_l + (v - x0) / (x1 - x0) * (width - pad_l - pad_r)
    Y = lambda v: pad_t + (1 - (f(v) - y0) / (y1 - y0 or 1)) * (height - pad_t - pad_b)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%">']
    # y grid
    if log:
        cands = [0.25, 0.5, 1, 2, 3, 5, 8, 10, 15, 20, 30, 50, 100]
        gy = [c for c in cands if y0 <= math.log(c) <= y1]
    else:
        span = y1 - y0
        step = 10 ** math.floor(math.log10(span / 4 or 1))
        for m in (1, 2, 2.5, 5, 10):
            if span / (step * m) <= 6:
                step *= m
                break
        gy = [math.ceil(y0 / step) * step + i * step for i in range(int(span / step) + 1)]
    for g in gy:
        out.append(f'<line x1="{pad_l}" y1="{Y(g):.1f}" x2="{width-pad_r}" y2="{Y(g):.1f}" stroke="{INK if (g == 0 and not log) else LINE}" stroke-width=".6"/>')
        out.append(f'<text x="{pad_l-4}" y="{Y(g)+2.5:.1f}" font-size="7" fill="{SOFT}" text-anchor="end">{yfmt(g)}</text>')
    yr0, yr1 = math.ceil(x0), math.floor(x1)
    stepx = max(1, round((yr1 - yr0) / 7))
    for yr in range(yr0, yr1 + 1, stepx):
        out.append(f'<text x="{X(yr):.1f}" y="{height-5}" font-size="7" fill="{SOFT}" text-anchor="middle">{yr}</text>')
    ends = []
    for i, s in enumerate(series):
        col = (s[2] if len(s) > 2 and s[2] else PALETTE[i % len(PALETTE)])
        dash = f' stroke-dasharray="{s[3]}"' if len(s) > 3 and s[3] else ""
        d = " ".join(f'{"M" if j == 0 else "L"}{X(px):.1f},{Y(py):.1f}' for j, (px, py) in enumerate(s[1]))
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.25"{dash} stroke-linejoin="round"/>')
        ends.append([Y(s[1][-1][1]), s[0], col])
    ends.sort()
    for k in range(1, len(ends)):
        if ends[k][0] - ends[k - 1][0] < 9:
            ends[k][0] = ends[k - 1][0] + 9
    for yv, name, col in ends:
        out.append(f'<text x="{width-pad_r+4}" y="{yv+2.5:.1f}" font-size="7.2" fill="{col}">{esc(name)}</text>')
    if ylab:
        out.append(f'<text x="{pad_l}" y="6" font-size="6.6" fill="{SOFT}">{esc(ylab)}</text>')
    out.append("</svg>")
    return "".join(out)


def heat(labels, matrix, width=300, lo=-1.0, hi=1.0, label_w=92):
    n = len(labels)
    cell = (width - label_w) / n
    h = cell * n + 54
    out = [f'<svg viewBox="0 0 {width} {h:.0f}" width="100%">']

    def colour(v):
        if v is None:
            return "#fff"
        t = max(-1, min(1, v / max(abs(lo), abs(hi))))
        if t >= 0:
            a, b = (255, 255, 255), (47, 111, 237)
        else:
            a, b = (255, 255, 255), (210, 72, 60)
            t = -t
        return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

    for i, la in enumerate(labels):
        y = 50 + cell * i
        out.append(f'<text x="{label_w-4}" y="{y+cell/2+2.5:.1f}" font-size="6.6" fill="{INK}" text-anchor="end" style="font-family:Geist,sans-serif">{esc(la)}</text>')
        xx = label_w + cell * i + cell / 2
        out.append(f'<text x="{xx:.1f}" y="46" font-size="6.6" fill="{INK}" transform="rotate(-40 {xx:.1f} 46)" style="font-family:Geist,sans-serif">{esc(la)}</text>')
        for j in range(n):
            v = matrix[i][j]
            out.append(f'<rect x="{label_w+cell*j:.1f}" y="{y:.1f}" width="{cell-1:.1f}" height="{cell-1:.1f}" rx="1.2" fill="{colour(v)}" stroke="{LINE}" stroke-width=".3"/>')
            if v is not None and i != j:
                tc = "#fff" if abs(v) > 0.6 else INK
                out.append(f'<text x="{label_w+cell*j+cell/2-.5:.1f}" y="{y+cell/2+2.2:.1f}" font-size="6" fill="{tc}" text-anchor="middle">{num(v,1) if abs(v)<0.95 else num(v,1)}</text>')
    out.append("</svg>")
    return "".join(out)


def scatter(points, width=330, height=220, xlab="", ylab="", xlo=None, xhi=None, ylo=None, yhi=None):
    """points: (label, x, y, colour or None)."""
    xs = [p[1] for p in points]
    ys = [p[2] for p in points]
    xlo = min(xs) if xlo is None else xlo
    xhi = max(xs) if xhi is None else xhi
    ylo = min(ys) if ylo is None else ylo
    yhi = max(ys) if yhi is None else yhi
    pl, pr, pt, pb = 30, 12, 8, 24
    X = lambda v: pl + (v - xlo) / (xhi - xlo) * (width - pl - pr)
    Y = lambda v: pt + (1 - (v - ylo) / (yhi - ylo)) * (height - pt - pb)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%">']
    out.append(f'<rect x="{pl}" y="{pt}" width="{width-pl-pr}" height="{height-pt-pb}" fill="none" stroke="{LINE}" stroke-width=".6"/>')
    if xlo < 0 < xhi:
        out.append(f'<line x1="{X(0):.1f}" y1="{pt}" x2="{X(0):.1f}" y2="{height-pb}" stroke="{INK}" stroke-width=".6"/>')
    if ylo < 0 < yhi:
        out.append(f'<line x1="{pl}" y1="{Y(0):.1f}" x2="{width-pr}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".6"/>')
    for v in (xlo, xhi):
        out.append(f'<text x="{X(v):.1f}" y="{height-pb+9}" font-size="6.8" fill="{SOFT}" text-anchor="middle">{num(v,1)}</text>')
    for v in (ylo, yhi):
        out.append(f'<text x="{pl-3}" y="{Y(v)+2.4:.1f}" font-size="6.8" fill="{SOFT}" text-anchor="end">{num(v,1)}</text>')
    for p in points:
        col = p[3] if len(p) > 3 and p[3] else BLUE
        out.append(f'<circle cx="{X(p[1]):.1f}" cy="{Y(p[2]):.1f}" r="3" fill="{col}" opacity=".9"/>')
        out.append(f'<text x="{X(p[1])+5:.1f}" y="{Y(p[2])+2.4:.1f}" font-size="6.4" fill="{INK}" style="font-family:Geist,sans-serif">{esc(p[0])}</text>')
    out.append(f'<text x="{(pl+width-pr)/2:.1f}" y="{height-3}" font-size="6.8" fill="{SOFT}" text-anchor="middle">{esc(xlab)}</text>')
    out.append(f'<text x="8" y="{(pt+height-pb)/2:.1f}" font-size="6.8" fill="{SOFT}" text-anchor="middle" transform="rotate(-90 8 {(pt+height-pb)/2:.1f})">{esc(ylab)}</text>')
    out.append("</svg>")
    return "".join(out)


def dots(score: int, of: int = 5, col: str = BLUE) -> str:
    return "".join(f'<span style="display:inline-block;width:1.9mm;height:1.9mm;border-radius:50%;margin-right:.6mm;background:{col if i < score else LINE}"></span>' for i in range(of))


def vbars(rows, width=560, height=120, fmt=lambda v: num(v, 0), ylab="", lo=None, hi=None):
    """rows: (label, value[, colour]). Vertical bars around zero."""
    vals = [r[1] for r in rows]
    lo = min(0, min(vals)) if lo is None else lo
    hi = max(0, max(vals)) if hi is None else hi
    pl, pr, pt, pb = 6, 6, 14, 14
    bw = (width - pl - pr) / len(rows)
    Y = lambda v: pt + (1 - (v - lo) / (hi - lo)) * (height - pt - pb)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%">']
    for i, r in enumerate(rows):
        col = (r[2] if len(r) > 2 and r[2] else (BLUE if r[1] >= 0 else RED))
        x = pl + bw * i + bw * 0.16
        y0, y1 = sorted((Y(0), Y(r[1])))
        out.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw*0.68:.1f}" height="{max(0.8, y1-y0):.1f}" rx="1.5" fill="{col}"/>')
        ty = y0 - 3
        out.append(f'<text x="{x+bw*0.34:.1f}" y="{ty:.1f}" font-size="6.6" fill="{SOFT}" text-anchor="middle">{fmt(r[1])}</text>')
        out.append(f'<text x="{x+bw*0.34:.1f}" y="{height-4}" font-size="6.8" fill="{SOFT}" text-anchor="middle">{esc(r[0])}</text>')
    out.append(f'<line x1="{pl}" y1="{Y(0):.1f}" x2="{width-pr}" y2="{Y(0):.1f}" stroke="{INK}" stroke-width=".7"/>')
    if ylab:
        out.append(f'<text x="{pl}" y="7" font-size="6.6" fill="{SOFT}">{esc(ylab)}</text>')
    out.append("</svg>")
    return "".join(out)


def timeline(items, width=560, height=92):
    """items: (date label, title, sub). Evenly spaced milestones."""
    n = len(items)
    pl, pr = 34, 34
    step = (width - pl - pr) / (n - 1)
    out = [f'<svg viewBox="0 0 {width} {height}" width="100%">']
    out.append(f'<line x1="{pl}" y1="30" x2="{width-pr}" y2="30" stroke="{INK}" stroke-width="1"/>')
    for i, (d, t, s) in enumerate(items):
        x = pl + step * i
        out.append(f'<circle cx="{x:.1f}" cy="30" r="4" fill="{BLUE}"/>')
        out.append(f'<text x="{x:.1f}" y="16" font-size="7.4" fill="{INK}" text-anchor="middle" font-weight="600">{esc(d)}</text>')
        out.append(f'<text x="{x:.1f}" y="48" font-size="7" fill="{INK}" text-anchor="middle" style="font-family:Geist,sans-serif;font-weight:600">{esc(t)}</text>')
        for j, line in enumerate(s.split("|")):
            out.append(f'<text x="{x:.1f}" y="{59+j*9}" font-size="6.6" fill="{SOFT}" text-anchor="middle" style="font-family:Geist,sans-serif">{esc(line)}</text>')
    out.append("</svg>")
    return "".join(out)
