// The trees (the user's designs of 2026-12-19): the cone tree and the spruce of the woods, the
// olive of the grove, the cypress and the broadleaf of the town. Each draws in screen space from
// its ground point (sx, sy) at zoom z, so it is the same from every camera turn. k (0..1) varies
// its size; sway moves its crown.
(() => {
"use strict";
const E = Eng;

function shadow(ctx, sx, sy, rx, z) {
  ctx.fillStyle = "rgba(10,30,10,0.22)"; ctx.beginPath(); ctx.ellipse(sx + 2 * z, sy + 0.5 * z, rx, rx * 0.42, 0, 0, 7); ctx.fill();
}
function trunk(ctx, sx, sy, w, h, colour) {
  ctx.fillStyle = colour; ctx.fillRect(sx - w / 2, sy - h, w, h);
  ctx.fillStyle = E.shade(colour, 0.7); ctx.fillRect(sx, sy - h, w / 2, h);
}
// A tier of needles: a skirt with a ragged hem, light on the left half and dark on the right.
function tier(ctx, sx, top, bottom, w, colour, sway, z, teeth) {
  const hem = (side) => {
    const pts = [];
    for (let i = 0; i <= teeth; i++) {
      const t = i / teeth;
      pts.push([sx + sway + side * w * (1 - t), bottom + (i % 2 ? -1.6 * z : 0.6 * z) - Math.sin(t * Math.PI) * 0.8 * z]);
    }
    return pts;
  };
  E.poly(ctx, [[sx + sway * 1.4, top], ...hem(-1)], E.shade(colour, 1.12));
  E.poly(ctx, [[sx + sway * 1.4, top], ...hem(1)], E.shade(colour, 0.78));
}

function cone(ctx, sx, sy, z, k = 0.5, sway = 0, colour = "#2f6b3a") {
  shadow(ctx, sx, sy, 8 * z, z); trunk(ctx, sx, sy, 3 * z, 10 * z, "#6b4a2b");
  const s = 0.95 + k * 0.2;
  for (let i = 0; i < 3; i++) {
    const w = (9 - i * 2.5) * z * s, top = sy - (12 + i * 7) * z * s;
    E.poly(ctx, [[sx - w + sway, top + 8 * z], [sx + w + sway, top + 8 * z], [sx + sway, top - 6 * z * s]], E.shade(colour, 0.9 + i * 0.1));
  }
}
function spruce(ctx, sx, sy, z, k = 0.5, sway = 0, colour = "#2f5f3a") {
  const H = (40 + k * 12) * z, W = (11 + k * 3) * z, n = 6;
  shadow(ctx, sx, sy, W * 0.9, z); trunk(ctx, sx, sy, 2.6 * z, 8 * z, "#5a3c26");
  for (let i = 0; i < n; i++) {
    const t = i / n, bottom = sy - 5 * z - t * (H - 10 * z), w = W * (1 - t * 0.8);
    tier(ctx, sx, bottom - H * 0.26, bottom, w, E.shade(colour, 0.9 + t * 0.2), sway * (t + 0.2), z, 6);
  }
  E.poly(ctx, [[sx + sway * 1.3 - 1.4 * z, sy - H + 4 * z], [sx + sway * 1.3 + 1.4 * z, sy - H + 4 * z], [sx + sway * 1.5, sy - H - 2 * z]], E.shade(colour, 1.1));
}
// The Italian cypress: a tall dark flame.
function cypress(ctx, sx, sy, z, k = 0.5, sway = 0, colour = "#2a4f30") {
  const H = (42 + k * 14) * z, W = (4.6 + k) * z, prof = [0, 0.82, 1, 0.96, 0.85, 0.7, 0.52, 0.32, 0.12, 0];
  shadow(ctx, sx, sy, W * 1.4, z); trunk(ctx, sx, sy, 1.8 * z, 4 * z, "#4e3624");
  const side = (s) => prof.map((p, i) => { const t = i / (prof.length - 1); return [sx + s * p * W + sway * t * 1.6, sy - 3 * z - t * (H - 3 * z)]; });
  const L = side(-1), R = side(1);
  E.poly(ctx, [...L, [sx + sway * 1.6, sy - H], ...[...R].reverse()], E.shade(colour, 0.8));
  E.poly(ctx, [...L, ...L.map(([, y], i) => [sx + sway * (i / (L.length - 1)) * 1.6, y]).reverse()], E.shade(colour, 1.08));
  for (let i = 0; i < 12; i++) {
    const t = 0.1 + E.hash(i, k * 9) * 0.8, w = W * prof[Math.round(t * (prof.length - 1))], x = sx + (E.hash(k * 7, i) - 0.5) * 1.4 * w + sway * t * 1.6;
    ctx.fillStyle = E.shade(colour, 0.66 + E.hash(i, 3) * 0.5); ctx.beginPath(); ctx.ellipse(x, sy - 3 * z - t * (H - 3 * z), 1.4 * z, 2.4 * z, 0, 0, 7); ctx.fill();
  }
}
// Round clumps of leaves: a dark rim below, the clump, and light on the upper left.
function blobs(ctx, cx, cy, z, list, colour) {
  for (const [dx, dy, r] of list) { ctx.fillStyle = E.shade(colour, 0.72); ctx.beginPath(); ctx.arc(cx + (dx + 1) * z, cy + (dy + 1) * z, r * z, 0, 7); ctx.fill(); }
  for (const [dx, dy, r] of list) {
    ctx.fillStyle = E.shade(colour, 0.92 + (dx < 0 ? 0.08 : 0) + (dy < -6 ? 0.1 : 0)); ctx.beginPath(); ctx.arc(cx + dx * z, cy + dy * z, r * z * 0.92, 0, 7); ctx.fill();
  }
  for (const [dx, dy, r] of list) if (dx <= 0 && dy <= -3) {
    ctx.fillStyle = E.shade(colour, 1.2); ctx.beginPath(); ctx.arc(cx + (dx - r * 0.3) * z, cy + (dy - r * 0.35) * z, r * 0.4 * z, 0, 7); ctx.fill();
  }
}
function broadleaf(ctx, sx, sy, z, k = 0.5, sway = 0, colour = "#477f36") {
  shadow(ctx, sx, sy, 11 * z, z); trunk(ctx, sx, sy, 3 * z, 12 * z, "#6b4a2b");
  ctx.strokeStyle = "#6b4a2b"; ctx.lineWidth = 1.6 * z; ctx.beginPath();
  ctx.moveTo(sx, sy - 10 * z); ctx.lineTo(sx - 4 * z, sy - 16 * z); ctx.moveTo(sx, sy - 11 * z); ctx.lineTo(sx + 4 * z, sy - 17 * z); ctx.stroke();
  const s = 0.9 + k * 0.25;
  blobs(ctx, sx + sway, sy - 20 * z * s, z * s, [[-7, 2, 6], [6, 2, 6.5], [0, 3, 6], [-4, -4, 6.5], [5, -4, 6], [0, -9, 6], [-8, -3, 4.5], [9, -2, 4.5]], colour);
}
// The olive: a squat twisted trunk and a wide, airy, silver-green crown, with olives.
function olive(ctx, sx, sy, z, k = 0.5, sway = 0) {
  shadow(ctx, sx, sy, 12 * z, z);
  ctx.lineCap = "round";
  for (const [w, c, d] of [[4.4, "#6e6252", 0], [2.2, "#8f826e", -0.8]]) {
    ctx.strokeStyle = c; ctx.lineWidth = w * z; ctx.beginPath();
    ctx.moveTo(sx + d * z, sy); ctx.bezierCurveTo(sx - 4 * z, sy - 4 * z, sx + 4 * z, sy - 7 * z, sx + d * z, sy - 11 * z);
    ctx.moveTo(sx + d * z, sy - 10 * z); ctx.quadraticCurveTo(sx - 4 * z, sy - 13 * z, sx - 7 * z, sy - 16 * z);
    ctx.moveTo(sx + d * z, sy - 10 * z); ctx.quadraticCurveTo(sx + 5 * z, sy - 12 * z, sx + 7 * z, sy - 16 * z); ctx.stroke();
  }
  ctx.lineCap = "butt";
  const cx = sx + sway, cy = sy - 19 * z, list = [[-8, 1, 5], [8, 1, 5], [0, 2, 5], [-4, -3, 5.5], [4, -3, 5.5], [0, -7, 5], [-10, -3, 3.5], [10, -3, 3.5]];
  blobs(ctx, cx, cy, z, list, "#8a9a68");
  for (let i = 0; i < 14; i++) {
    const [dx, dy, r] = list[i % list.length], a = E.hash(i, k * 5) * 7, d = E.hash(k * 3, i) * r * 0.8;
    ctx.fillStyle = i % 3 ? "#b8c49a" : "#3a3048";
    ctx.beginPath(); ctx.arc(cx + (dx + Math.cos(a) * d) * z, cy + (dy + Math.sin(a) * d) * z, (i % 3 ? 1.1 : 0.8) * z, 0, 7); ctx.fill();
  }
}

window.TreeShapes = { cone, spruce, cypress, broadleaf, olive };
})();
