// Building states on open places (doc 35, section 5): the Market, the Square, the Park, the
// Harbour, the Farm, the Graveyard and the Olive Grove have no walls, so their state shows on
// the ground: litter and broken boards when damaged, bare and broken patches when unsafe, and a
// field of debris when ruined. Stalls and benches thin out as the place falls apart.
(() => {
"use strict";
const { poly, hash } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const OPEN = new Set(["market", "square", "park", "port", "farm", "graveyard", "olive_grove"]);
const BARE = { farm: "#8a6f4c", olive_grove: "#8a7a5a", park: "#7d8a55" };

// Does stall or bench number ``i`` still stand? Fewer as the state gets worse.
function stands(p, i) {
  const lost = [0, 0, 0.15, 0.35, 0.7, 1][Wear.rank(p)];
  return hash(p.x + i * 17, p.y + i * 5) >= lost;
}

function patch(ctx, gx, gy, size, colour) {
  poly(ctx, [S(gx, gy, 6.05), S(gx + size, gy, 6.05), S(gx + size, gy + size * 0.7, 6.05), S(gx, gy + size * 0.7, 6.05)], colour);
}

function board(ctx, gx, gy, k) {
  const a = hash(gx * 7 + k, gy * 3), l = 0.5 + 0.4 * a, d = [Math.cos(a * 6), Math.sin(a * 6)];
  const [p0, p1] = [S(gx, gy, 6.1), S(gx + d[0] * l, gy + d[1] * l, 6.1)];
  ctx.strokeStyle = "#6b4e33"; ctx.lineWidth = Math.max(1, 2 * Iso.Cam.zoom);
  ctx.beginPath(); ctx.moveTo(p0[0], p0[1]); ctx.lineTo(p1[0], p1[1]); ctx.stroke();
}

// The ground layer of a damaged open place (drawn under people and stalls).
function draw(ctx, p) {
  const r = Wear.rank(p);
  if (!OPEN.has(p.kind) || r < 2) return;
  const count = Math.round(p.w * p.h * [0, 0, 0.12, 0.25, 0.45, 0.6][r]);
  for (let k = 0; k < count; k++) {
    const gx = p.x + hash(p.x + k * 13, p.y + k) * (p.w - 0.6), gy = p.y + hash(p.y + k * 29, p.x + k) * (p.h - 0.6);
    if (BARE[p.kind] && k % 2 === 0) patch(ctx, gx, gy, 0.6 + 0.5 * hash(k, p.x), BARE[p.kind]);
    else if (k % 3 === 0) patch(ctx, gx, gy, 0.35, Wear.tint("#8b8376", p));
    else board(ctx, gx, gy, k);
  }
  if (r >= 4) Wear.rubble(ctx, p, Math.round(p.w * 1.2));
}

window.OpenWear = { OPEN, draw, stands };
})();
