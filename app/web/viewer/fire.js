// Fire on a building (doc 35, section 3; redrawn to the user's design of 2026-12-19), from the
// place's fire level, 1 to 100. Flames are tongues that lick and lean, in three layers (red,
// orange, yellow). They come out of the windows of the walls the camera sees, more of them as it
// grows, and blacken the wall; from 40 the roof burns and embers rise; smoke thickens all along.
// A burnt-out shell smokes faintly. Flames shine at night: they paint in the lights pass. The
// ground around a fire is lit orange at night. Everything flickers from ``now``.
(() => {
"use strict";
const E = Eng, S = (x, y, z) => Iso.screen(x, y, z);
const LAYERS = [["#d8431f", "#e8552a", 1, 1], ["#f28a22", "#ff9d33", 0.68, 0.74], ["#ffd95a", "#ffe98a", 0.36, 0.46]];

// One tongue as a polygon: wide near its foot, drawn to a point that sways.
function tongue(x, y, w, h, now, seed) {
  const L = [], R = [], n = 8;
  for (let i = 0; i <= n; i++) {
    const t = i / n, half = w * Math.sin(Math.PI * Math.pow(0.22 + 0.78 * t, 1.25)) * (1 - t * 0.25);
    const lean = Math.sin(now / 150 + seed * 5 + t * 3.4) * w * 0.5 * t + t * t * w * 0.35;
    L.push([x - half + lean, y - h * t]); R.push([x + half + lean, y - h * t]);
  }
  return [...L, ...R.reverse()];
}
// A fire of several tongues round one foot: every red one first, the yellow hearts last.
function blaze(ctx, sx, sy, size, now, seed, n = 3) {
  const z = Iso.Cam.zoom;
  for (const [day, night, kw, kh] of LAYERS) for (let i = 0; i < n; i++) {
    const off = n === 1 ? 0 : (i / (n - 1) - 0.5) * size * 0.62, tall = 1 - Math.abs(off) / size * 0.7;
    const h = size * tall * (0.82 + 0.18 * Math.sin(now / 110 + seed * 9 + i * 2.1)) * kh;
    E.emit(ctx, tongue(sx + off * z, sy, size * 0.25 * kw * z, h * z, now, seed + i), day, night);
  }
}
function smoke(ctx, sx, sy, now, k, seed) {
  const z = Iso.Cam.zoom, n = Math.round(5 + 13 * k), puffs = [];
  for (let i = 0; i < n; i++) {
    const t = (now / (4200 - 1200 * k) + i / n + seed) % 1;
    puffs.push([t, sx + (t * t * (16 + 22 * k) + Math.sin(i * 2.4 + t * 5) * (2 + 5 * t)) * z, sy - t * (34 + 48 * k) * z, (3 + t * (7 + 9 * k)) * z]);
  }
  puffs.sort((a, b) => b[0] - a[0]);
  for (const [t, x, y, r] of puffs) {
    const a = Math.min(1, t * 6) * Math.pow(1 - t, 1.1) * (0.35 + 0.4 * k);
    ctx.fillStyle = `rgba(44,42,42,${a})`; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
    ctx.fillStyle = `rgba(112,108,106,${a * 0.6})`; ctx.beginPath(); ctx.arc(x - r * 0.25, y - r * 0.3, r * 0.62, 0, 7); ctx.fill();
  }
}
function embers(ctx, sx, sy, now, k, seed) {
  const z = Iso.Cam.zoom;
  for (let i = 0; i < Math.round(14 * k); i++) {
    const t = (now / 1500 + i * 0.137 + seed) % 1, r = (1.1 - t * 0.7) * z;
    const x = sx + (Math.sin(i * 2.3) * 16 + t * 18 + Math.sin(now / 200 + i) * 2) * z, y = sy - t * 62 * z;
    E.emit(ctx, [[x - r, y], [x, y - r], [x + r, y], [x, y + r]], "#ff9a3a", "#ffc05a");
  }
}
// The two walls the camera sees, each as a function of u (0..1) and height giving a point.
function walls(p) {
  const x0 = p.x + 0.18, x1 = p.x + p.w - 0.18, y0 = p.y + 0.2, y1 = p.y + p.h - 0.32, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, mid = Iso.depth(cx, cy);
  return [[x0, y1, x1, y1], [x0, y0, x1, y0], [x1, y0, x1, y1], [x0, y0, x0, y1]]
    .filter(([a, b, c, d]) => Iso.depth((a + c) / 2, (b + d) / 2) > mid)
    .map(([a, b, c, d]) => ({ len: Math.hypot(c - a, d - b), at: (u, z) => S(a + (c - a) * u, b + (d - b) * u, z) }));
}
function soot(ctx, w, u, z0, z1) {
  const half = 0.28 / w.len;
  ctx.fillStyle = "rgba(20,16,14,0.45)"; ctx.beginPath();
  [[u - half, z0], [u + half, z0], [u + half * 1.7, z1], [u - half * 1.5, z1]].forEach(([a, z], i) => (i ? ctx.lineTo(...w.at(a, z)) : ctx.moveTo(...w.at(a, z))));
  ctx.closePath(); ctx.fill();
}
// How high the roof burns: by the building's height (its label sits just over it), low on a ruin.
const roofOf = (p) => (Wear.rank(p) >= 4 ? 14 : Math.min(48, (Models.labelZ(p) ?? 42) - 7));

// The firelight on the ground at night, laid under the buildings (viewer.js).
function ground(ctx, p) {
  if (E.state.pass === "lights") return;
  const k = (p.fire || 0) / 100, [gx, gy] = S(p.x + p.w / 2, p.y + p.h + 0.5, 6), r = (40 + 80 * k) * Iso.Cam.zoom;
  ctx.fillStyle = `rgba(255,140,50,${0.08 + 0.12 * k})`;
  ctx.beginPath(); ctx.ellipse(gx, gy, r, r * 0.5, 0, 0, Math.PI * 2); ctx.fill();
}
// The fire at place ``p``.
function draw(ctx, p, now) {
  const k = (p.fire || 0) / 100, seed = ((p.x * 13 + p.y * 7) % 10) / 10, cx = p.x + p.w / 2, cy = p.y + p.h / 2;
  if (!k) {
    if (p.burnt && Wear.rank(p) >= 5) smoke(ctx, ...S(cx, cy, 10), now, 0.1, seed);  // embers smoulder
    return;
  }
  const roof = roofOf(p), spots = [];
  walls(p).forEach((w, j) => {
    const n = Math.max(1, Math.round(w.len / 1.2));
    for (let i = 0; i < n; i++) spots.push([w, (i + 0.5) / n, i + j * 7]);
  });
  if (k < 0.7) smoke(ctx, ...S(cx, cy, roof + 1), now, k, seed);
  for (const [w, u, i] of spots.slice(0, Math.max(1, Math.ceil(spots.length * Math.min(1, k * 1.25))))) {
    soot(ctx, w, u, 13, 19); blaze(ctx, ...w.at(u, 13), 7 + 13 * k, now, seed + i, 2);
  }
  if (k >= 0.7) smoke(ctx, ...S(cx, cy, roof + 11), now, k, seed);
  if (k < 0.4) return;
  const n = Math.round(1 + 4 * k);
  for (let i = 0; i < n; i++) blaze(ctx, ...S(p.x + 0.5 + ((i + 0.5) / n) * (p.w - 1), cy, roof), 12 + 22 * k, now, seed + i * 3, 3);
  embers(ctx, ...S(cx, cy, roof + 5), now, k, seed);
}

window.Fire = { draw, ground };
})();
