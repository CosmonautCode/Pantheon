// The open places (the user's designs of 2026-12-19), part 1: shared parts, the Square and the
// Market. A model returns { ground(ctx), items }: ground is flat paint laid into the terrain
// image (ground.js); items are props [depth, draw, footprint] that outdoor.js keeps as images.
// item.top is how high a prop reaches (px at zoom 1); item.lit marks one that shines at night.
(() => {
"use strict";
const E = Eng, K = Kit, BASE = 6, R2 = 16 * Math.SQRT2;
const S = (x, y, z) => Iso.screen(x, y, z);
const quad = (x0, y0, x1, y1, z) => [S(x0, y0, z), S(x1, y0, z), S(x1, y1, z), S(x0, y1, z)];
const flat = (ctx, x0, y0, x1, y1, z, c) => E.poly(ctx, quad(x0, y0, x1, y1, z), c);
const mark = (item, top, lit = false) => Object.assign(item, { top, lit });
function ring(cx, cy, r, z, n = 32) {
  const p = [];
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; p.push(S(cx + Math.cos(a) * r, cy + Math.sin(a) * r, z)); }
  return p;
}
// A round solid with a true ground radius (a basin, a bowl, a bollard), shaded left to right.
function drum(ctx, x, y, z0, z1, r, colour, top) {
  const zm = Iso.Cam.zoom, [bx, by] = S(x, y, z0), [, ty] = S(x, y, z1), rx = r * R2 * zm, ry = rx / 2;
  const g = ctx.createLinearGradient(bx - rx, 0, bx + rx, 0);
  g.addColorStop(0, E.shade(colour, 1)); g.addColorStop(0.35, E.shade(colour, 1.08)); g.addColorStop(1, E.shade(colour, 0.64));
  ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(bx - rx, ty); ctx.lineTo(bx - rx, by);
  ctx.ellipse(bx, by, rx, ry, 0, Math.PI, 0, true); ctx.lineTo(bx + rx, ty); ctx.closePath(); ctx.fill();
  if (top !== null) { ctx.fillStyle = top || E.shade(colour, 1.12); ctx.beginPath(); ctx.ellipse(bx, ty, rx, ry, 0, 0, 7); ctx.fill(); }
}
// Stone paving: slabs in staggered courses over mortar.
function paving(ctx, x0, y0, x1, y1, z, base, size = 0.5) {
  flat(ctx, x0, y0, x1, y1, z, E.shade(base, 0.76));
  for (let y = y0, row = 0; y < y1 - 1e-6; y += size, row++) for (let x = x0 - (row % 2) * size / 2; x < x1; x += size) {
    const a = Math.max(x0, x) + 0.025, b = Math.min(x1, x + size) - 0.025;
    if (b > a) flat(ctx, a, y + 0.025, b, Math.min(y1, y + size) - 0.025, z, E.shade(base, 0.9 + E.hash(x * 3, y * 5) * 0.18));
  }
}
function tree(x, y, kind, k = 0.5) {
  return mark(K.prop(x - 0.25, y - 0.25, x + 0.25, y + 0.25, (ctx) => { const [sx, sy] = S(x, y, BASE); TreeShapes[kind](ctx, sx, sy, Iso.Cam.zoom, k, 0); }), 62);
}
function planter(x, y, flowers = ["#e0566a", "#f2c94c", "#f4f0e6"]) {
  return mark(K.prop(x - 0.25, y - 0.25, x + 0.25, y + 0.25, (ctx) => {
    E.drawFaces(ctx, E.box(x - 0.25, y - 0.25, BASE, x + 0.25, y + 0.25, BASE + 4, "#cbbfa6", { topColour: "#6b4a30" }));
    const zm = Iso.Cam.zoom;
    for (let i = 0; i < 9; i++) {
      const [sx, sy] = S(x - 0.17 + E.hash(i, x) * 0.34, y - 0.17 + E.hash(y, i) * 0.34, BASE + 4);
      ctx.fillStyle = "#4f8a3a"; ctx.beginPath(); ctx.arc(sx, sy - 1.2 * zm, 2 * zm, 0, 7); ctx.fill();
      ctx.fillStyle = flowers[i % flowers.length]; ctx.beginPath(); ctx.arc(sx, sy - 2.6 * zm, 1 * zm, 0, 7); ctx.fill();
    }
  }), 12);
}
const lamp = (x, y, h = 20) => mark(K.lampPost(x, y, h), h + 10, true);
const bench = (x, y, c) => mark(K.bench(x, y, c), 12);
// Which side of the place its door is on (s, n, w or e), and the gap it leaves in a fence
// along that side, as a fraction of the side.
function doorSide(P) {
  if (!P.door) return "s";
  const [dx, dy] = P.door;
  return dy >= P.y + P.h ? "s" : dy < P.y ? "n" : dx < P.x ? "w" : dx >= P.x + P.w ? "e" : "s";
}
function gap(P, side) {
  if (doorSide(P) !== side || !P.door) return null;
  const along = side === "s" || side === "n", len = along ? P.w : P.h, at = along ? P.door[0] - P.x : P.door[1] - P.y;
  return [Math.max(0, (at + 0.05) / len), Math.min(1, (at + 0.95) / len)];
}

// ---- The Square: flagstones, a ring of setts round a three-tier fountain, the notice board,
// benches, planters, cypresses and lamps.
function square(P) {
  const cx = P.x + P.w / 2, cy = P.y + P.h / 2, f = Math.max(0.45, Math.min(1, (P.h / 2 - 0.9) / 1.5, (P.w / 2 - 1.2) / 1.5));
  const ground = (ctx) => {
    paving(ctx, P.x, P.y, P.x + P.w, P.y + P.h, BASE, "#d9cdb4");
    for (const [x0, y0, x1, y1] of [[P.x, P.y, P.x + P.w, P.y + 0.12], [P.x, P.y + P.h - 0.12, P.x + P.w, P.y + P.h], [P.x, P.y, P.x + 0.12, P.y + P.h], [P.x + P.w - 0.12, P.y, P.x + P.w, P.y + P.h]]) flat(ctx, x0, y0, x1, y1, BASE, "#eee6d4");
    for (const [r, c] of [[2.35, "#9d9282"], [2.25, "#c4b79e"], [1.85, "#a9364a"], [1.72, "#c4b79e"]]) E.poly(ctx, ring(cx, cy, r * f, BASE), c);
    ctx.strokeStyle = "#9d9282"; ctx.lineWidth = 0.8 * Iso.Cam.zoom; ctx.beginPath();
    for (let i = 0; i < 36; i++) {
      const a = (i / 36) * Math.PI * 2;
      ctx.moveTo(...S(cx + Math.cos(a) * 1.86 * f, cy + Math.sin(a) * 1.86 * f, BASE)); ctx.lineTo(...S(cx + Math.cos(a) * 2.25 * f, cy + Math.sin(a) * 2.25 * f, BASE));
    }
    ctx.stroke();
  };
  const R = 1.5 * f, fountain = mark(K.prop(cx - R, cy - R, cx + R, cy + R, (ctx) => {
    const zm = Iso.Cam.zoom, ice = window.Snow?.frozen();  // plan 39: frozen while snow lies
    const deep = ice ? "#b9d3e3" : "#3f7fa6", water = ice ? "#dceaf3" : "#5b9cc4";
    drum(ctx, cx, cy, BASE, BASE + 4, R, "#d6cab2", "#e6dcc6");
    E.poly(ctx, ring(cx, cy, R * 0.88, BASE + 4), deep); E.poly(ctx, ring(cx - 0.08 * f, cy - 0.08 * f, R * 0.73, BASE + 4), water);
    ctx.strokeStyle = ice ? "rgba(140,170,195,0.55)" : "rgba(230,245,255,0.6)"; ctx.lineWidth = 0.7 * zm;
    for (const r of [0.37, 0.57]) { ctx.beginPath(); ring(cx, cy, R * r, BASE + 4).forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.stroke(); }
    drum(ctx, cx, cy, BASE + 4, BASE + 15, 0.22 * f, "#d6cab2");
    drum(ctx, cx, cy, BASE + 15, BASE + 17, 0.75 * f, "#d6cab2", water);
    drum(ctx, cx, cy, BASE + 17, BASE + 24, 0.13 * f, "#d6cab2");
    drum(ctx, cx, cy, BASE + 24, BASE + 25.4, 0.38 * f, "#d6cab2", water);
    drum(ctx, cx, cy, BASE + 25.4, BASE + 28, 0.07 * f, "#e6dcc6");
    if (ice) {  // icicles hang from the bowls where the water fell
      ctx.strokeStyle = "rgba(235,246,252,0.95)"; ctx.lineWidth = 1.1 * zm; ctx.beginPath();
      for (let i = 0; i < 14; i++) {
        const a = (i / 14) * Math.PI * 2, c = Math.cos(a) * f, s = Math.sin(a) * f, long = 1.5 + E.hash(i, 3) * 2.5;
        for (const [r, z] of [[0.75, BASE + 15], [0.38, BASE + 24]]) { const [x0, y0] = S(cx + c * r, cy + s * r, z); ctx.moveTo(x0, y0); ctx.lineTo(x0, y0 + long * zm); }
      }
      ctx.stroke();
      return;
    }
    ctx.strokeStyle = "rgba(200,232,250,0.85)"; ctx.lineWidth = 0.9 * zm; ctx.beginPath();   // water falling from the bowls
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2, c = Math.cos(a) * f, s = Math.sin(a) * f;
      const [x0, y0] = S(cx + c * 0.75, cy + s * 0.75, BASE + 16), [x1, y1] = S(cx + c * 1.05, cy + s * 1.05, BASE + 4.5);
      ctx.moveTo(x0, y0); ctx.quadraticCurveTo(x0 + (x1 - x0) * 0.6, y0, x1, y1);
      const [u0, v0] = S(cx + c * 0.38, cy + s * 0.38, BASE + 25), [u1, v1] = S(cx + c * 0.6, cy + s * 0.6, BASE + 17);
      ctx.moveTo(u0, v0); ctx.quadraticCurveTo(u0 + (u1 - u0) * 0.6, v0, u1, v1);
    }
    ctx.stroke();
  }), 36);
  const items = [fountain, bench(cx - 0.25, P.y + 0.45, "#7a5230"), bench(P.x + 1.2, P.y + P.h - 0.6), bench(P.x + P.w - 1.8, P.y + P.h - 0.6),
    planter(P.x + 0.5, P.y + 0.5), planter(P.x + 0.5, P.y + P.h - 0.5, ["#8e4585", "#f4f0e6"]), planter(P.x + P.w - 0.5, P.y + P.h - 0.5),
    lamp(P.x + 0.25, P.y + Math.min(1.6, P.h / 2), 20), lamp(P.x + P.w - 0.25, P.y + Math.min(1.6, P.h / 2), 20), lamp(cx - R - 0.4, cy + R + 0.4, 20), lamp(cx + R + 0.4, cy + R + 0.4, 20)];
  if (P.w >= 6) items.push(tree(P.x + 1.4, P.y + 0.55, "cypress", 0.3), tree(P.x + 2.4, P.y + 0.5, "cypress", 0.7));
  if (P.w >= 7) items.push(OutdoorParts.noticeBoard(P.x + P.w - 2.7, P.y + 0.35));
  return { ground, items };
}

// ---- The Market: cobbles, stalls under striped canvas (fruit, vegetables, fish, bread), a hand
// cart and crates. Stall i stands where the old stall i stood, and only while it stands.
function market(P, stands = () => true) {
  const ground = (ctx) => paving(ctx, P.x, P.y, P.x + P.w, P.y + P.h, BASE, "#b9ad96", 0.25);
  const items = [], y = P.y + Math.max(0, Math.min(0.9, P.h - 2.05));
  for (let x = P.x, i = 0; x < P.x + P.w - 0.5; x += 2, i++) {
    const w = Math.min(1.65, P.x + P.w - x - 0.1);
    if (w >= 0.8 && stands(i)) items.push(OutdoorParts.stall(x, y, i, w));
  }
  items.push(lamp(P.x + 0.15, P.y + 0.3, 20), lamp(P.x + Math.min(4.95, P.w - 0.3), P.y + 0.3, 20));
  if (P.w >= 6 && y > P.y + 0.6) items.push(OutdoorParts.cart(P.x + P.w - 1.05, P.y + 0.15));
  if (P.h >= 2.5) items.push(OutdoorParts.crates(P.x + 0.1, P.y + P.h - 0.5, "#a88458"));
  return { ground, items };
}

window.OutdoorModels = { square, market };
window.OutdoorKit = { S, quad, flat, mark, ring, drum, paving, tree, planter, lamp, bench, doorSide, gap, BASE, R2 };
})();
