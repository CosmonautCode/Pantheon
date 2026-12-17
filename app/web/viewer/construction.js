// A building site (doc 35, section 2), drawn by its progress, 0 to 1:
//   0          pegs and string round the footprint, and a sign
//   to 0.25    a dug foundation, a pile of materials, a cement mixer
//   to 0.6     walls rising with the progress, scaffolding round them
//   to 0.9     full walls, a bare roof frame, scaffolding
//   to 1       the roof going on, the scaffolding coming down
// A ruin being rebuilt is drawn the same way over its own footprint.
(() => {
"use strict";
const { poly, shade } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const WALL = "#cdbfa6", WOOD = "#9a7448", STEEL = "#8d949c";

function line(ctx, a, b, colour, width = 1) {
  ctx.strokeStyle = colour; ctx.lineWidth = Math.max(1, width * Iso.Cam.zoom);
  ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
}

function pegs(ctx, x0, y0, x1, y1) {
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  corners.forEach(([x, y], i) => {
    line(ctx, S(x, y, 6), S(x, y, 11), WOOD, 1.5);
    const [nx, ny] = corners[(i + 1) % 4];
    line(ctx, S(x, y, 10), S(nx, ny, 10), "#e8e2d0", 0.6);
  });
}

function sign(ctx, x, y, text) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, 6);
  line(ctx, [sx, sy], [sx, sy - 14 * z], WOOD, 1.5);
  ctx.fillStyle = "#f2ead6"; ctx.fillRect(sx - 14 * z, sy - 22 * z, 28 * z, 9 * z);
  ctx.fillStyle = "#3a2a18"; ctx.font = `${Math.max(7, Math.round(6 * z))}px Segoe UI, sans-serif`;
  ctx.fillText(text.slice(0, 14), sx - 12 * z, sy - 15.5 * z);
}

function mixer(ctx, x, y, now) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, 6), turn = Math.sin(now / 300) * z;
  ctx.fillStyle = "#e0a030"; ctx.beginPath(); ctx.ellipse(sx, sy - 6 * z, 5 * z, 4 * z + turn * 0.3, 0.4, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#555"; ctx.fillRect(sx - 4 * z, sy - 2 * z, 8 * z, 2 * z);
}

function pile(ctx, x, y) {
  for (let i = 0; i < 3; i++) {
    const [sx, sy] = S(x + i * 0.25, y, 6 + i * 2);
    ctx.fillStyle = i % 2 ? "#b8b0a0" : WOOD; ctx.fillRect(sx - 6, sy - 3, 12 * Iso.Cam.zoom, 3 * Iso.Cam.zoom);
  }
}

function scaffold(ctx, x0, y0, x1, y1, top) {
  for (const [x, y] of [[x0 - 0.15, y1 + 0.15], [x1 + 0.15, y1 + 0.15], [x1 + 0.15, y0 - 0.15], [(x0 + x1) / 2, y1 + 0.15]]) {
    line(ctx, S(x, y, 6), S(x, y, top + 3), STEEL, 1);
  }
  for (let z = 12; z < top; z += 7) line(ctx, S(x0 - 0.15, y1 + 0.15, z), S(x1 + 0.15, y1 + 0.15, z), STEEL, 1);
}

function draw(ctx, p, now) {
  const k = Math.max(0, Math.min(1, p.progress || 0));
  const [x0, y0, x1, y1] = [p.x + 0.1, p.y + 0.1, p.x + p.w - 0.1, p.y + p.h - 0.1];
  const what = (p.building || "site").replace(/_/g, " ");
  if (k < 0.01) { pegs(ctx, x0, y0, x1, y1); sign(ctx, x0 + 0.3, y1 + 0.3, `new ${what}`); return; }
  poly(ctx, [S(x0, y0, 6.2), S(x1, y0, 6.2), S(x1, y1, 6.2), S(x0, y1, 6.2)], "#7d6a52");  // the dug ground
  if (k < 0.25) { pile(ctx, x1 - 0.8, y1 + 0.4); mixer(ctx, x0 + 0.6, y1 + 0.5, now); return; }
  const full = 20, wallTop = 6 + full * Math.min(1, (k - 0.25) / 0.35);
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  for (const [i, j] of [[0, 1], [1, 2], [2, 3], [3, 0]]) {
    const a = corners[i], b = corners[j];
    poly(ctx, [S(a[0], a[1], 6), S(b[0], b[1], 6), S(b[0], b[1], wallTop), S(a[0], a[1], wallTop)], shade(WALL, j % 2 ? 0.8 : 0.95));
  }
  if (k >= 0.6) {  // the roof frame, then the roof
    const ridge = [(x0 + x1) / 2, (y0 + y1) / 2], top = wallTop + 9;
    for (const [x, y] of corners) line(ctx, S(x, y, wallTop), S(ridge[0], ridge[1], top), WOOD, 1.2);
    if (k >= 0.9) poly(ctx, [S(x0, y1, wallTop), S(x1, y1, wallTop), S(ridge[0], ridge[1], top)], shade("#a9483a", 0.9));
  }
  if (k < 0.95) scaffold(ctx, x0, y0, x1, y1, wallTop);
  pile(ctx, x1 + 0.2, y1 + 0.5);
}

window.Construction = { draw };
})();
