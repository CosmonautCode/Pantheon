// Fire on a building (doc 35, section 3), drawn from the place's fire level, 1 to 100:
//   1 to 30   smoke from one window and a small flame at the door
//   30 to 70  flames from the windows and the roof, thick smoke
//   70 to 100 the whole roof alight, sparks, smoke drifting with the wind
// A burnt-out shell smokes faintly. At night the ground around a fire is lit orange (a tint on
// the ground, not a glow on the building). Everything flickers from ``now``.
(() => {
"use strict";
const S = (x, y, z) => Iso.screen(x, y, z);
const HEIGHT = 24;  // about a building's roof line

function flame(ctx, sx, sy, size, now, seed) {
  const z = Iso.Cam.zoom, f = 0.75 + 0.25 * Math.sin(now / 90 + seed * 7);
  const h = size * f * z, w = size * 0.45 * z;
  ctx.fillStyle = "rgba(240,90,30,0.9)";
  ctx.beginPath(); ctx.moveTo(sx - w, sy); ctx.quadraticCurveTo(sx - w * 0.6, sy - h * 0.6, sx, sy - h);
  ctx.quadraticCurveTo(sx + w * 0.6, sy - h * 0.6, sx + w, sy); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "rgba(255,200,70,0.95)";
  ctx.beginPath(); ctx.moveTo(sx - w * 0.5, sy); ctx.quadraticCurveTo(sx - w * 0.3, sy - h * 0.4, sx, sy - h * 0.6);
  ctx.quadraticCurveTo(sx + w * 0.3, sy - h * 0.4, sx + w * 0.5, sy); ctx.closePath(); ctx.fill();
}

function smoke(ctx, sx, sy, now, thick, seed) {
  const z = Iso.Cam.zoom;
  for (let i = 0; i < 2 + thick * 4; i++) {
    const t = ((now / (2200 - thick * 900) + i / (2 + thick * 4) + seed) % 1);
    ctx.fillStyle = `rgba(60,58,56,${(0.25 + thick * 0.35) * (1 - t)})`;
    ctx.beginPath();
    ctx.arc(sx + t * (10 + thick * 14) * z, sy - t * (30 + thick * 40) * z, (3 + t * (6 + thick * 8)) * z, 0, Math.PI * 2);
    ctx.fill();
  }
}

function sparks(ctx, sx, sy, now, seed) {
  const z = Iso.Cam.zoom;
  ctx.fillStyle = "rgba(255,210,90,0.9)";
  for (let i = 0; i < 8; i++) {
    const t = ((now / 900 + i / 8 + seed) % 1), dx = Math.sin(i * 2.3 + seed) * 14 * t;
    ctx.fillRect(sx + dx * z, sy - t * 45 * z, 1.5 * z, 1.5 * z);
  }
}

// The fire at place ``p``. ``night`` tints the ground around it.
function draw(ctx, p, now, night) {
  const level = p.fire || 0;
  const cx = p.x + p.w / 2, cy = p.y + p.h / 2, seed = (p.x * 13 + p.y * 7) % 10 / 10;
  if (!level) {
    if (p.burnt && Wear.rank(p) >= 5) smoke(ctx, ...S(cx, cy, 10), now, 0.1, seed);  // embers smoulder
    return;
  }
  const k = level / 100;
  if (night) {
    const [gx, gy] = S(cx, p.y + p.h + 0.5, 6), r = (40 + 80 * k) * Iso.Cam.zoom;
    ctx.fillStyle = `rgba(255,140,50,${0.08 + 0.12 * k})`;
    ctx.beginPath(); ctx.ellipse(gx, gy, r, r * 0.5, 0, 0, Math.PI * 2); ctx.fill();
  }
  const [dx, dy] = p.door || [cx, p.y + p.h];
  flame(ctx, ...S(dx + 0.5, dy - 0.1, 6), 6 + 10 * k, now, seed);  // at the door
  if (level >= 30) {
    for (let i = 0; i < Math.round(1 + 3 * k); i++) {
      const u = (i + 0.5) / Math.round(1 + 3 * k);
      flame(ctx, ...S(p.x + 0.3 + u * (p.w - 0.6), p.y + p.h - 0.1, 6 + HEIGHT * 0.5), 6 + 12 * k, now, seed + i);
    }
  }
  if (level >= 70) {
    for (let i = 0; i < 4; i++) flame(ctx, ...S(p.x + 0.5 + (i / 3) * (p.w - 1), cy, 6 + HEIGHT), 14 + 14 * k, now, seed + i * 3);
    sparks(ctx, ...S(cx, cy, 6 + HEIGHT + 6), now, seed);
  }
  smoke(ctx, ...S(cx, cy, 6 + HEIGHT + 8), now, Math.min(1, k * 1.3), seed);
}

window.Fire = { draw };
})();
