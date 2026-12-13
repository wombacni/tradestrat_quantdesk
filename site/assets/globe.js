export const LAND = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAf4AP/AAAAAAAAAAAAAAAAAAAAAAAAX/z///+AAAAAAAABAAAAAAAAAAAAAYd8P///wAA+AAAAAA8AAAAAAAAAAAwAnw////4AAIAAAAAAGAAAAAAAAAAADivwAf//wAAAAADAAf/wAHYAAAAAADoi3sAP//gAAAAAMAD///sAAAAgBgACfwz/AD/+gAAAwAEHf///+/8gBAP/7/nJdjwD/+AAAH/AA7f///////f4P//////h8H/gAAAf/6//f////////Mf/////9H4D8AeAA+ev///////////AP/////4A0B4AAAD5/////////////Af3////gHgA4AAAH5///////////LwAHgH///gHkAAAAAH4/////////+CIAABAB///4D+AAAAGCx/////////4A8AAIAAf///n/gAAAOCD/////////wA4AAAAAf///n/wAAAbP///////////AgAAAAAP/////wAAADf//////////9AAAAAAAF////0YAAAB///////////9AAAAAAAD////8EAAAB///////////5AAAAAAAD////2AAAAB/f5f///////wAAAAAAAD////gAAAAfxnwP///////jAAAAAAAD////AAAAAPCb3///////+CAAAAAAAD///8AAAAAfALf//////+ECAAAAAAAB///8AAAAAGHQP///////mMAAAAAAAA///8AAAAAH+Ai///////E8AAAAAAAAf//wAAAAAP/AA///////BgAAAAAAAAP//gAAAAAf/73///////gAAAAAAAAAD/AQAAAAAf////f/////gAAAAAAAAAF+AQAAAAB///+/n/////AAAAAAAAAAC+AAAAAAB///+f0H////AAAAAAAAAAAeAwAAAAD////f/B///8gAAAAAAAAAAeGEAAAAH////v+B/z/AAAAAAAAAAAAPMAgAAAD////n+A/B+gAAAAAAAAAAAD8AAAAAD////n4AeB/AgAAAAAAAAAAAPAAAAAH////3gAcAfAgAAAAAAAAAAADAAAAAD////6AAcAfggAAAAAAAAAAABDwAAAD////8wAMATAIAAAAAAAAAAAAr/AAAB/////gAKASAAAAAAAAAAAAAAH/gAAA/////gACAAAIAAAAAAAAAAAAH/8AAAaH///AAAAsGAAAAAAAAAAAAAH/+AAAAB//+AAAAUOAAAAAAAAAAAAAP/+AAAAB//8AAAAYegAAAAAAAAAAAAP//gAAAD//4AAAAMeBgAAAAAAAAAAAP//8AAAB//wAAAAGdiuAAAAAAAAAAAf///AAAA//wAAAACAQHgAAAAAAAAAAP///gAAA//wAAAABwAHwgAAAAAAAAAH///AAAA//wAAAAACIDQIAAAAAAAAAH//+AAAAf/wAAAAAAAAAAAAAAAAAAAD//+AAAA//wgAAAAABxAAAAAAAAAAAD//+AAAA//wgAAAAAPxgBAAAAAAAAAA//8AAAA//jgAAAAAf5gAAAAAAAAAAAf/8AAAA//DgAAAAAf/gAAAAAAAAAAAf/8AAAAf/DAAAAAD//4CAAAAAAAAAAf/wAAAAf/DAAAAAH//4AAAAAAAAAAAf/AAAAAf+CAAAAAH//8AAAAAAAAAAAf/AAAAAP8AAAAAAH//+AAAAAAAAAAA/+AAAAAP8AAAAAAH//+AAAAAAAAAAA/+AAAAAH4AAAAAAD//+AAAAAAAAAAA/8AAAAAHwAAAAAADwf8AAAAAAAAAAA/gAAAAAAAAAAAAACAH4AIAAAAAAAAB/wAAAAAAAAAAAAAAAD4AEAAAAAAAAB+AAAAAAAAAAAAAAAAAAAGAAAAAAAAB6AAAAAAAAAAAAAAAAAwAMAAAAAAAAA8AAAAAAAAAAAAAAAAAQAYAAAAAAAAB4AAAAAAAAAAAAAAAAAAAwAAAAAAAAB4AAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAAAAAAACAAAAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAAAAAAAAAABwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMAAAAAAAAAeAAIP+f/gAAAAAAAAAAAMAAAAAAABP/+H//////AAAAAAAAAAA+AAAAAf////8////////AAAAAAAOEAPAAAB///////////////gAAAP//T//8AAAH//////////////+AAAH/////4AAAH///////////////8AAE//////4ABw////////////////8AAAD//////gCA////////////////wAAAf/////////////////////////+A/4A///////////////////////////////////////////////////////////////////////////////////////";

// Background: a slowly turning globe drawn from land dots, with quiet arcs between financial centres.
// Canvas 2D, ~30 fps, paused when the tab is hidden, a still frame for reduced motion.
// Land mask: Natural Earth 1:110m land (public domain), rasterised to a 2° grid (180 × 90 bits).

const W = 180, H = 90;
const bits = Uint8Array.from(atob(LAND), (c) => c.charCodeAt(0));
const isLand = (lat, lon) => {
  const r = Math.min(H - 1, Math.max(0, Math.floor((90 - lat) / 2)));
  const c = Math.min(W - 1, Math.max(0, Math.floor((lon + 180) / 2)));
  const i = r * W + c;
  return (bits[i >> 3] >> (7 - (i & 7))) & 1;
};
const rad = Math.PI / 180;
const vec = (lat, lon) => [Math.cos(lat * rad) * Math.sin(lon * rad), Math.sin(lat * rad), Math.cos(lat * rad) * Math.cos(lon * rad)];

// evenly spread points (Fibonacci sphere), kept where there is land
const DOTS = [];
{
  const N = 6400, ga = Math.PI * (3 - Math.sqrt(5));
  for (let i = 0; i < N; i++) {
    const y = 1 - (2 * (i + 0.5)) / N, r = Math.sqrt(1 - y * y), t = ga * i;
    const lat = Math.asin(y) / rad, lon = ((Math.atan2(r * Math.sin(t), r * Math.cos(t)) / rad + 540) % 360) - 180;
    if (isLand(lat, lon)) DOTS.push(vec(lat, lon));
  }
}
const HUBS = {
  ny: [40.7, -74], chi: [41.9, -87.6], tor: [43.7, -79.4], sao: [-23.5, -46.6], lon: [51.5, -0.1],
  fra: [50.1, 8.7], zur: [47.4, 8.5], dxb: [25.2, 55.3], bom: [19.1, 72.9], sin: [1.35, 103.8],
  hkg: [22.3, 114.2], sha: [31.2, 121.5], tyo: [35.7, 139.7], syd: [-33.9, 151.2],
};
const LINKS = [["ny", "lon"], ["lon", "fra"], ["fra", "zur"], ["lon", "dxb"], ["dxb", "bom"], ["bom", "sin"], ["sin", "hkg"],
  ["hkg", "tyo"], ["sha", "tyo"], ["sin", "syd"], ["ny", "chi"], ["chi", "tor"], ["ny", "sao"], ["tyo", "ny"], ["lon", "sin"], ["fra", "sha"]];
const H3 = Object.fromEntries(Object.entries(HUBS).map(([k, [a, b]]) => [k, vec(a, b)]));

function arc(a, b, n = 48) {
  const dot = Math.min(1, Math.max(-1, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]));
  const om = Math.acos(dot), so = Math.sin(om) || 1, lift = 0.06 + 0.18 * (om / Math.PI);
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, k1 = Math.sin((1 - t) * om) / so, k2 = Math.sin(t * om) / so, h = 1 + lift * Math.sin(Math.PI * t);
    pts.push([(k1 * a[0] + k2 * b[0]) * h, (k1 * a[1] + k2 * b[1]) * h, (k1 * a[2] + k2 * b[2]) * h]);
  }
  return pts;
}
const ARCS = LINKS.map(([a, b], i) => ({ pts: arc(H3[a], H3[b]), phase: (i * 0.37) % 1, speed: 0.05 + (i % 5) * 0.012 }));

export function startGlobe(canvas) {
  const ctx = canvas.getContext("2d");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let w = 0, h = 0, dpr = 1, cx = 0, cy = 0, R = 0, ink = "#fff", accent = "#4c8dff", light = false;
  const tilt = 0.32, ct = Math.cos(tilt), st = Math.sin(tilt);

  function colors() {
    const cs = getComputedStyle(document.documentElement);
    ink = cs.getPropertyValue("--ink").trim() || "#e8eaed";
    accent = cs.getPropertyValue("--accent").trim() || "#4c8dff";
    light = document.documentElement.dataset.theme === "light";
  }
  function size() {
    dpr = Math.min(2, window.devicePixelRatio || 1);
    w = innerWidth; h = innerHeight;
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    canvas.style.width = `${w}px`; canvas.style.height = `${h}px`;
    const wide = w >= 900;
    // sits behind the page header: top right on phones, right half on desktop
    R = wide ? Math.min(w, h) * 0.4 : Math.min(w * 0.5, h * 0.26);
    cx = wide ? w * 0.74 : w * 0.8;
    cy = wide ? h * 0.42 : R * 0.95 + 40;
  }
  // rotate around the y axis by spin, then tilt toward the viewer
  const project = (p, spin) => {
    const cs = Math.cos(spin), sn = Math.sin(spin);
    const x = p[0] * cs + p[2] * sn, z0 = -p[0] * sn + p[2] * cs;
    const y = p[1] * ct - z0 * st, z = p[1] * st + z0 * ct;
    return [cx + x * R, cy - y * R, z];
  };
  const visible = (x, y, z) => z > 0 || Math.hypot(x - cx, y - cy) > R;

  function frame(t) {
    const spin = 0.35 + t * 0.00005; // start over the Atlantic, ~2 min per turn
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const base = light ? 0.7 : 0.8;
    // faint limb
    ctx.globalAlpha = base * 0.25;
    ctx.strokeStyle = ink; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.stroke();
    // land dots, brighter toward the viewer
    ctx.fillStyle = ink;
    const s = R > 260 ? 1.7 : 1.4;
    for (const p of DOTS) {
      const [x, y, z] = project(p, spin);
      if (z < -0.05) continue;
      ctx.globalAlpha = base * (0.16 + 0.7 * Math.max(0, z));
      ctx.fillRect(x - s / 2, y - s / 2, s, s);
    }
    // arcs and a travelling pulse
    ctx.strokeStyle = accent; ctx.fillStyle = accent; ctx.lineWidth = 1;
    for (const a of ARCS) {
      const P = a.pts.map((q) => project(q, spin));
      ctx.globalAlpha = base * 0.45;
      ctx.beginPath();
      let pen = false;
      for (const [x, y, z] of P) {
        if (visible(x, y, z)) { pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y); pen = true; } else pen = false;
      }
      ctx.stroke();
      const u = (a.phase + t * 0.001 * a.speed) % 1;
      const [x, y, z] = P[Math.floor(u * (P.length - 1))];
      if (visible(x, y, z)) {
        ctx.globalAlpha = base * 0.9 * Math.sin(Math.PI * u);
        ctx.beginPath(); ctx.arc(x, y, 1.8, 0, Math.PI * 2); ctx.fill();
      }
    }
    // hubs
    for (const p of Object.values(H3)) {
      const [x, y, z] = project(p, spin);
      if (z <= 0) continue;
      ctx.globalAlpha = base * (0.35 + 0.6 * z);
      ctx.beginPath(); ctx.arc(x, y, 2.2, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = base * 0.18 * z;
      ctx.beginPath(); ctx.arc(x, y, 6 + 2 * Math.sin(t * 0.002 + x), 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  let last = 0, raf = 0;
  const loop = (t) => {
    raf = requestAnimationFrame(loop);
    if (t - last < 33) return; // ~30 fps is plenty for a background
    last = t;
    frame(t);
  };
  colors(); size();
  if (reduce) frame(0); else raf = requestAnimationFrame(loop);
  addEventListener("resize", () => { size(); if (reduce) frame(0); });
  new MutationObserver(() => { colors(); if (reduce) frame(0); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) cancelAnimationFrame(raf);
    else if (!reduce) raf = requestAnimationFrame(loop);
  });
}
