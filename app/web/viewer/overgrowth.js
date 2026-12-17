// Overgrowth (doc 35, section 6), drawn from each place's level (0 to 100) and the overgrown
// road tiles the server sends:
//   20 to 50   grass at the foot of the walls, a few vines; tufts in the road
//   50 to 80   vines up the walls, moss on the roof, bushes at the door; half the road green
//   80 to 100  covered in green, a young tree through a ruined roof; the road almost gone
(() => {
"use strict";
const { poly, hash } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const GREEN = ["#5f8a3a", "#4c7a30", "#6e9a44", "#3f6a2a"];

function tuft(ctx, sx, sy, size, k) {
  ctx.fillStyle = GREEN[k % GREEN.length];
  ctx.beginPath(); ctx.ellipse(sx, sy, size * 1.4, size, 0, 0, Math.PI * 2); ctx.fill();
}

function vine(ctx, x, y, top, k, seed) {
  const z = Iso.Cam.zoom;
  ctx.strokeStyle = GREEN[seed % GREEN.length]; ctx.lineWidth = Math.max(1, 1.2 * z);
  ctx.beginPath();
  let [px, py] = S(x, y, 6);
  ctx.moveTo(px, py);
  for (let s = 1; s <= 5; s++) {
    const [nx, ny] = S(x + (hash(seed, s) - 0.5) * 0.25, y, 6 + (top - 6) * k * (s / 5));
    ctx.lineTo(nx, ny); px = nx; py = ny;
  }
  ctx.stroke();
}

function place(ctx, p) {
  const g = p.overgrowth || 0;
  if (g < 20) return;
  const z = Iso.Cam.zoom, k = g / 100, count = Math.round(3 + p.w * 3 * k);
  for (let i = 0; i < count; i++) {  // grass and bushes along the front
    const u = hash(p.x * 7 + i, p.y * 3 + i), [sx, sy] = S(p.x + u * p.w, p.y + p.h + 0.1, 6);
    tuft(ctx, sx, sy, (2 + 4 * k * hash(i, p.x)) * z, i);
  }
  if (!p.indoor) return;
  const vines = g >= 50 ? Math.round(2 + p.w * k * 2) : 1;
  for (let i = 0; i < vines; i++) vine(ctx, p.x + (i + 0.5) * (p.w / vines), p.y + p.h - 0.05, 6 + 22, Math.min(1, k * 1.2), p.x + i);
  if (g >= 80 && (Wear.rank(p) >= 4)) {  // a young tree through the ruin
    const [sx, sy] = S(p.x + p.w / 2, p.y + p.h / 2, 6);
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
