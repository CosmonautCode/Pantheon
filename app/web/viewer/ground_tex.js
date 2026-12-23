// Textures painted into the terrain image (the user's choice of 2026-12-19): roads of stone
// setts with a kerb where they meet grass, planks on the quay and the pier, and dark pilings
// down the sides of the quay. Each takes the terrain's projection P(x, y, z).
(() => {
"use strict";
const { poly, shade, hash } = Ground;
const ROAD = new Set([".", "D", "P"]);
const quad = (P, x0, y0, x1, y1, z) => [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)];

// One road tile of setts: small stones in staggered courses over dark joints. Close in each
// stone is drawn; far out the tile is their mean colour. ``at`` gives a neighbour's tile.
function setts(ctx, P, x, y, z, at, fine) {
  if (!fine) { poly(ctx, quad(P, x, y, x + 1, y + 1, z), shade("#aca18c", 0.96 + hash(x, y) * 0.06)); return kerb(ctx, P, x, y, z, at); }
  poly(ctx, quad(P, x, y, x + 1, y + 1, z), "#8f8678");
  for (let j = 0; j < 4; j++) for (let i = -1; i < 4; i++) {
    const u0 = Math.max(0, i * 0.25 + (j % 2) * 0.125), u1 = Math.min(1, i * 0.25 + (j % 2) * 0.125 + 0.25);
    if (u1 - u0 < 0.05) continue;
    poly(ctx, quad(P, x + u0 + 0.02, y + j * 0.25 + 0.02, x + u1 - 0.02, y + j * 0.25 + 0.23, z), shade("#bcb19c", 0.86 + hash(x * 4 + i, y * 4 + j) * 0.24));
  }
  kerb(ctx, P, x, y, z, at);
}
// A pale kerb stone along each side of a road tile that meets grass or trees.
function kerb(ctx, P, x, y, z, at) {
  const edge = { n: [x, y, x + 1, y + 0.08, at(x, y - 1)], s: [x, y + 0.92, x + 1, y + 1, at(x, y + 1)], w: [x, y, x + 0.08, y + 1, at(x - 1, y)], e: [x + 0.92, y, x + 1, y + 1, at(x + 1, y)] };
  for (const [x0, y0, x1, y1, ch] of Object.values(edge)) if (ch === '"' || ch === "T" || ch === ",") poly(ctx, quad(P, x0, y0, x1, y1, z), "#d4cbb8");
}
// Planks with seams and nails, along the longer run of the deck (``along``: "x" or "y").
function planks(ctx, P, x, y, z, along, lw = 0.8) {
  for (let k = 0; k < 5; k++) {
    const a = k * 0.2, c = shade("#a87a4a", 0.88 + hash(x * 5 + k, y) * 0.2);
    poly(ctx, along === "x" ? quad(P, x, y + a + 0.012, x + 1, y + a + 0.188, z) : quad(P, x + a + 0.012, y, x + a + 0.188, y + 1, z), c);
  }
  ctx.strokeStyle = "rgba(60,35,15,0.5)"; ctx.lineWidth = lw; ctx.beginPath();
  for (let k = 0; k < 5; k++) {
    const a = k * 0.2, cut = hash(k, x * 3 + y) * 0.8 + 0.1;
    if (along === "x") { ctx.moveTo(...P(x + cut, y + a, z)); ctx.lineTo(...P(x + cut, y + a + 0.2, z)); } else { ctx.moveTo(...P(x + a, y + cut, z)); ctx.lineTo(...P(x + a + 0.2, y + cut, z)); }
  }
  ctx.stroke();
}
// The planks of a deck tile run along the deck: across a tile whose neighbours left or right
// are deck too, else up and down.
const runOf = (at, x, y) => (at(x - 1, y) === "W" || at(x + 1, y) === "W" ? "x" : "y");
// The sides of a deck tile over the water: a timber beam at the top, dark pilings, weed at the
// waterline. Only the two sides the camera sees are drawn, as prism() does.
function pilings(ctx, P, x, y, top, base) {
  const c = [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]], up = c.map(([a, b]) => P(a, b, top));
  let low = 0;
  for (let i = 1; i < 4; i++) if (up[i][1] > up[low][1]) low = i;
  for (const o of [(low + 3) % 4, (low + 1) % 4]) {
    const [ax, ay] = c[low], [bx, by] = c[o], side = (t0, t1, z0, z1, colour) => poly(ctx, [P(ax + (bx - ax) * t0, ay + (by - ay) * t0, z1), P(ax + (bx - ax) * t1, ay + (by - ay) * t1, z1), P(ax + (bx - ax) * t1, ay + (by - ay) * t1, z0), P(ax + (bx - ax) * t0, ay + (by - ay) * t0, z0)], colour);
    side(0, 1, base, top, "#2e2418");
    for (const t of [0.1, 0.6]) side(t, t + 0.18, base, top - 1.6, "#4a3220");
    side(0, 1, top - 1.6, top, "#6e4a2a");
    side(0, 1, base, Math.min(top, base + 1.4), "#3f5a3a");
  }
}

// Closer in than the sharpest terrain image (1.6) the terrain is stretched and fine seams blur,
// so the deck's planks are drawn again, sharp, over it: only the deck tiles on screen, a few
// dozen. Nothing higher than the deck stands in front of it in the terrain, so this is safe.
function deck(ctx, tiles, onScreen) {
  if (Iso.Cam.zoom <= 1.6) return;
  const P = (x, y, z) => Iso.screen(x, y, z), at = Ground.at;
  for (const [x, y] of tiles) {
    if (!onScreen(x, y, 60)) continue;
    poly(ctx, quad(P, x, y, x + 1, y + 1, 9), shade("#9c7246", 0.97));
    planks(ctx, P, x, y, 9, runOf(at, x, y), 0.5 * Iso.Cam.zoom);
    window.Snow?.deck(ctx, quad(P, x, y, x + 1, y + 1, 9));
  }
}

// A pier tile out past the harbour, drawn among the boat and the villagers at its own depth
// (viewer.js), so the pier hides a boat behind it and a boat in front covers it.
function pierTile(ctx, x, y) {
  const P = (a, b, z) => Iso.screen(a, b, z), at = Ground.at;
  pilings(ctx, P, x, y, 9, at(x, y + 1) === "~" ? -6 : 0);
  poly(ctx, quad(P, x, y, x + 1, y + 1, 9), shade("#9c7246", 0.97));
  planks(ctx, P, x, y, 9, runOf(at, x, y), 0.5 * Iso.Cam.zoom);
  window.Snow?.deck(ctx, quad(P, x, y, x + 1, y + 1, 9));
}

window.GroundTex = { deck, pierTile, setts, planks, pilings, runOf, ROAD };
})();
