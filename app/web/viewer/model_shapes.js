// Shapes for the detailed models: gable roofs, painted signs, round things (columns, drums,
// tanks), a lattice mast, small lights, and the order of a model's parts (scene).
(() => {
"use strict";
const { S, face, sub, at, lit, shade, poly, emit, state } = Eng;
// A gable roof over [x0, x1] x [y0, y1], its ridge along x (axis "x") or y: two slopes (v 0 at the
// eave, 1 at the ridge) and two gable triangles in wall colour. ``o``: the overhang past the walls.
function gable(x0, y0, x1, y1, zt, zr, o, roofColour, wallColour, deco = {}, axis = "x") {
  const P = axis === "x" ? (a, b, z) => [a, b, z] : (a, b, z) => [b, a, z];
  const [a0, a1, b0, b1] = axis === "x" ? [x0, x1, y0, y1] : [y0, y1, x0, x1];
  const bm = (b0 + b1) / 2, c = [(x0 + x1) / 2, (y0 + y1) / 2, zt];
  const drop = ((zr - zt) / ((b1 - b0) / 2)) * o, ze = zt - drop, L = a1 - a0 + 2 * o;
  const s = [P(a0 - o, b1 + o, ze), P(a1 + o, b1 + o, ze), P(a1 + o, bm, zr), P(a0 - o, bm, zr)];
  const n = [P(a1 + o, b0 - o, ze), P(a0 - o, b0 - o, ze), P(a0 - o, bm, zr), P(a1 + o, bm, zr)];
  const frame = (q) => [q[0], sub(q[1], q[0]).map((v) => v / L), sub(q[3], q[0])];
  const endFrame = (q) => [q[0], sub(q[1], q[0]).map((v) => v / (b1 - b0)), [0, 0, 1]];
  const e0 = [P(a0, b0, zt), P(a0, b1, zt), P(a0, bm, zr)], e1 = [P(a1, b1, zt), P(a1, b0, zt), P(a1, bm, zr)];
  const endDeco = deco.end && ((g, f) => deco.end(g, f, b1 - b0, zr - zt));
  return {
    slopes: [
      face(s, ...frame(s), c, roofColour, deco.slope && ((g, f) => deco.slope(g, f, L))),
      face(n, ...frame(n), c, roofColour, deco.slope && ((g, f) => deco.slope(g, f, L))),
    ],
    ends: [face(e0, ...endFrame(e0), c, wallColour, endDeco), face(e1, ...endFrame(e1), c, wallColour, endDeco)],
    eaves: [s, n], ridge: [P(a0 - o, bm, zr), P(a1 + o, bm, zr)],
  };
}

// Text painted on a face: (u, v) is the middle of its baseline; ``px`` its height in pixels.
const KU = Math.hypot(16, 8);  // screen pixels per tile along a wall at zoom 1
function label(ctx, f, u, v, text, px, colour, weight = "700", font = "Georgia, serif") {
  const o = at(f, u, v), du = at(f, u + 1, v), dv = at(f, u, v + 1);
  ctx.save();
  ctx.transform((du[0] - o[0]) / KU, (du[1] - o[1]) / KU, -(dv[0] - o[0]), -(dv[1] - o[1]), o[0], o[1]);
  ctx.font = `${weight} ${px}px ${font}`; ctx.textAlign = "center"; ctx.fillStyle = lit(f, colour);
  ctx.fillText(text, 0, 0); ctx.restore();
}
// Draw in a face's own pixels: fn(ctx) with x along u (KU px a tile) and y downward in px.
function paint(ctx, f, u, v, fn) {
  const o = at(f, u, v), du = at(f, u + 1, v), dv = at(f, u, v + 1);
  ctx.save();
  ctx.transform((du[0] - o[0]) / KU, (du[1] - o[1]) / KU, -(dv[0] - o[0]), -(dv[1] - o[1]), o[0], o[1]);
  fn(ctx); ctx.restore();
}

// A round thing seen from any side (a column, a drum, a tank): the same from every camera turn.
function cylinder(ctx, x, y, z0, z1, r, colour, top) {
  const zm = Iso.Cam.zoom, [bx, by] = S(x, y, z0), [, ty] = S(x, y, z1), rx = r * KU * zm * 0.9, ry = rx * 0.5;
  const g = ctx.createLinearGradient(bx - rx, 0, bx + rx, 0);
  g.addColorStop(0, shade(colour, 1.02)); g.addColorStop(0.35, shade(colour, 1.08)); g.addColorStop(1, shade(colour, 0.66));
  ctx.fillStyle = g;
  ctx.beginPath(); ctx.moveTo(bx - rx, ty); ctx.lineTo(bx - rx, by); ctx.ellipse(bx, by, rx, ry, 0, Math.PI, 0, true);
  ctx.lineTo(bx + rx, ty); ctx.closePath(); ctx.fill();
  ctx.fillStyle = top || shade(colour, 1.1); ctx.beginPath(); ctx.ellipse(bx, ty, rx, ry, 0, 0, Math.PI * 2); ctx.fill();
}
// A fluted column: a cylinder with a base, a capital and grooves.
function column(ctx, x, y, z0, z1, r, colour) {
  cylinder(ctx, x, y, z0, z0 + 1.2, r * 1.3, shade(colour, 0.95));
  cylinder(ctx, x, y, z0 + 1.2, z1 - 1.4, r, colour);
  const zm = Iso.Cam.zoom, [bx, by] = S(x, y, z0 + 1.2), [, ty] = S(x, y, z1 - 1.4), rx = r * KU * zm * 0.9;
  ctx.strokeStyle = shade(colour, 0.78); ctx.lineWidth = Math.max(0.5, 0.35 * zm);
  for (const k of [-0.55, -0.15, 0.25, 0.6]) { ctx.beginPath(); ctx.moveTo(bx + k * rx, by + 0.3 * zm); ctx.lineTo(bx + k * rx, ty); ctx.stroke(); }
  cylinder(ctx, x, y, z1 - 1.4, z1, r * 1.35, shade(colour, 1.02));
}
// A lattice mast: four legs tapering from a square base, braced on its two front faces.
function mast(ctx, x, y, z0, z1, w0, w1, colour, braces = 8) {
  const at = (t, sx, sy) => { const w = w0 + (w1 - w0) * t; return S(x + sx * w, y + sy * w, z0 + (z1 - z0) * t); };
  const legs = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
  ctx.strokeStyle = colour; ctx.lineWidth = Math.max(0.6, 0.55 * Iso.Cam.zoom);
  for (const [a, b] of legs) { const p = at(0, a, b), q = at(1, a, b); ctx.beginPath(); ctx.moveTo(...p); ctx.lineTo(...q); ctx.stroke(); }
  ctx.lineWidth = Math.max(0.4, 0.3 * Iso.Cam.zoom);
  for (let k = 0; k < braces; k++) {
    const t0 = k / braces, t1 = (k + 1) / braces;
    for (const [a, b, c, d] of [[1, -1, 1, 1], [-1, 1, 1, 1], [-1, -1, 1, -1], [-1, -1, -1, 1]]) {
      ctx.beginPath(); ctx.moveTo(...at(t0, a, b)); ctx.lineTo(...at(t1, c, d)); ctx.moveTo(...at(t0, c, d)); ctx.lineTo(...at(t1, a, b));
      ctx.moveTo(...at(t1, a, b)); ctx.lineTo(...at(t1, c, d)); ctx.stroke();
    }
  }
}
// A light that shows over the night sky: a small dot (screen point) drawn again in the lights pass.
function lamp(ctx, x, y, z, r, day, night) {
  const [sx, sy] = S(x, y, z), rr = r * Iso.Cam.zoom, pts = [];
  for (let i = 0; i < 10; i++) { const a = (i / 10) * Math.PI * 2; pts.push([sx + Math.cos(a) * rr, sy + Math.sin(a) * rr]); }
  emit(ctx, pts, day, night);
}

// An item may carry its footprint [x0, y0, x1, y1]: when two footprints are apart along a
// camera axis, the one nearer the camera is drawn later, whatever their centres say.
function span(box) {
  const pts = [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]].map(([x, y]) => Iso.rot(x, y));
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
// Every pair is compared: footprints apart along a camera axis give a fixed order; the rest
// follow their depth. Then a topological sort, the nearest-to-the-back first when free.
function scene(items, ctx) {
  const n = items.length, after = items.map(() => []), need = items.map(() => 0);
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const a = items[i], b = items[j];
    if (!a[2] || !b[2]) continue;
    const p = span(a[2]), q = span(b[2]), e = 1e-6;
    const aFirst = p[2] <= q[0] + e || p[3] <= q[1] + e, bFirst = q[2] <= p[0] + e || q[3] <= p[1] + e;
    if (aFirst && !bFirst) { after[i].push(j); need[j]++; } else if (bFirst && !aFirst) { after[j].push(i); need[i]++; }
  }
  const done = new Array(n).fill(false);
  for (let k = 0; k < n; k++) {
    let pick = -1;
    for (let i = 0; i < n; i++) if (!done[i] && need[i] === 0 && (pick < 0 || items[i][0] < items[pick][0])) pick = i;
    if (pick < 0) pick = items.findIndex((_, i) => !done[i]);  // a cycle: fall back to the first left
    done[pick] = true; after[pick].forEach((j) => need[j]--);
    items[pick][1](ctx);
  }
}

Object.assign(Eng, { gable, label, paint, cylinder, column, mast, lamp, scene, KU });
})();
