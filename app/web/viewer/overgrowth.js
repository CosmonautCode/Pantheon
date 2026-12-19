// Overgrowth (doc 35, section 6), drawn from each place's level (0 to 100) and the overgrown
// road tiles the server sends. It grows on the structure that is really there (structure.js):
//   20 to 50   grass at the foot of the walls, a first vine; tufts in the road
//   50 to 80   vines up every front face, moss along the eaves, ivy up the Statue's robe
//   80 to 100  faces covered to the top, a young tree through a ruin; the road almost gone
// Open ground (the Park, the Square, the Market) has no walls: grass along its front edge.
(() => {
"use strict";
const { poly, hash } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const GREEN = ["#5f8a3a", "#4c7a30", "#6e9a44", "#3f6a2a"];

function tuft(ctx, sx, sy, size, k) {
  ctx.fillStyle = GREEN[k % GREEN.length];
  ctx.beginPath(); ctx.ellipse(sx, sy, size * 1.4, size, 0, 0, Math.PI * 2); ctx.fill();
}

const along = (w, u, z) => S(w.a[0] + (w.b[0] - w.a[0]) * u, w.a[1] + (w.b[1] - w.a[1]) * u, z);
const length = (w) => Math.hypot(w.b[0] - w.a[0], w.b[1] - w.a[1]) || 1;

// A vine up face w from its foot, starting at t along it and reaching ``reach`` of its height.
function climb(ctx, w, t, reach, seed) {
  const z = Iso.Cam.zoom, len = length(w), top = w.z0 + (w.z1 - w.z0) * reach, steps = 6, pts = [];
  for (let s = 0; s <= steps; s++) {
    const u = Math.min(0.98, Math.max(0.02, t + (hash(seed, s) - 0.5) * 0.3 / len));
    pts.push(along(w, u, w.z0 + (top - w.z0) * (s / steps)));
  }
  ctx.strokeStyle = GREEN[seed % GREEN.length]; ctx.lineWidth = Math.max(1, 1.2 * z);
  ctx.beginPath(); ctx.moveTo(...pts[0]); pts.slice(1).forEach((p) => ctx.lineTo(...p)); ctx.stroke();
  pts.forEach(([sx, sy], i) => i % 2 && tuft(ctx, sx, sy, 1.3 * z, seed + i));  // leaves
}

// Ivy up the Statue's robe: two uneven strands winding round it, narrowing to the shoulders.
function robe(ctx, f, k) {
  const z = Iso.Cam.zoom, [sx, sy] = S(f.x, f.y, f.z), rise = f.h * Math.min(1, k * 1.1);
  for (const [strand, phase] of [[0, 0], [1, 2.6]]) {
    const pts = [];
    for (let s = 0; s <= 12; s++) {
      const h = rise * (s / 12) * (strand ? 0.8 : 1), width = 6 - 3 * (h / 22);
      const x = width * Math.sin(phase + h * 0.32) + (hash(f.x + strand, s) - 0.5) * 1.5;
      pts.push([sx + x * z, sy - h * z]);
    }
    ctx.strokeStyle = GREEN[strand + 1]; ctx.lineWidth = Math.max(1, 1.1 * z);
    ctx.beginPath(); ctx.moveTo(...pts[0]);
    for (let i = 1; i < pts.length - 1; i++) {
      const [mx, my] = [(pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2];
      ctx.quadraticCurveTo(pts[i][0], pts[i][1], mx, my);
    }
    ctx.stroke();
    pts.forEach(([x, y], i) => i % 3 === 1 && tuft(ctx, x, y, 1.5 * z, i + strand));  // leaves
  }
}

function open(ctx, p, k) {
  const z = Iso.Cam.zoom, count = Math.round(3 + p.w * 3 * k);
  for (let i = 0; i < count; i++) {
    const u = hash(p.x * 7 + i, p.y * 3 + i), [sx, sy] = S(p.x + u * p.w, p.y + p.h + 0.1, 6);
    tuft(ctx, sx, sy, (2 + 4 * k * hash(i, p.x)) * z, i);
  }
}

function place(ctx, p) {
  const g = p.overgrowth || 0;
  if (g < 20) return;
  const z = Iso.Cam.zoom, k = g / 100;
  if (!p.indoor || p.kind === "site" || p.building) return open(ctx, p, k);
  const shape = Structure.of(p);
  shape.walls.forEach((w, wi) => {
    const len = length(w), seed = p.x * 31 + p.y * 17 + wi * 7;
    if (w.z0 === shape.foot) {  // grass along the foot of the face
      const tufts = Math.round(1 + len * 2 * k);
      for (let i = 0; i < tufts; i++) tuft(ctx, ...along(w, hash(seed, i), w.z0), (1.5 + 3 * k * hash(i, seed)) * z, i);
    }
    const vines = g >= 50 ? Math.max(1, Math.round(len * k * 1.2)) : wi === 0 ? 1 : 0;
    for (let i = 0; i < vines; i++) {
      const t = (i + 0.5) / vines + (hash(seed, i + 9) - 0.5) * 0.3 / vines;
      climb(ctx, w, t, Math.min(1, k * 1.25) * (0.6 + 0.4 * hash(seed + i, 3)), seed + i);
    }
  });
  if (shape.roof && g >= 50) {  // moss along the eaves
    shape.roof.walls.forEach((w, wi) => {
      const patches = Math.round(length(w) * k * 1.5);
      for (let i = 0; i < patches; i++) tuft(ctx, ...along(w, hash(wi + p.x, i), w.z0 + shape.roof.r * 0.15), (1.5 + 2 * k) * z, i + wi);
    });
  }
  if (shape.figure && g >= 50) robe(ctx, shape.figure, k);
  if (g >= 80 && shape.ruin) {  // a young tree through the ruin
    const [sx, sy] = S(...shape.centre);
    ctx.fillStyle = "#6b4a2a"; ctx.fillRect(sx - 1.5 * z, sy - 20 * z, 3 * z, 20 * z);
    tuft(ctx, sx, sy - 22 * z, 9 * z, 1);
  }
}

// The road tiles grown over: green over the path, more as the level rises.
function roads(ctx, grown) {
  for (const [key, level] of Object.entries(grown || {})) {
    const [x, y] = key.split(",").map(Number), a = Math.min(0.75, level / 120);
    poly(ctx, [S(x, y, 6.02), S(x + 1, y, 6.02), S(x + 1, y + 1, 6.02), S(x, y + 1, 6.02)], `rgba(95,138,58,${a})`);
  }
}

window.Overgrowth = { place, roads };
})();
