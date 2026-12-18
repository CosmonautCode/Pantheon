// The detailed models (the user's designs of 2026-12-18): convex solids whose hidden faces are
// culled, light from the camera's upper left, and decoration drawn in each face's own (u, v)
// space. While a place is drawn (state.place), its paint fades with its state (Wear.tint) and
// its windows board up (board). Shapes, roofs and signs: model_shapes.js.
(() => {
"use strict";
const S = (x, y, z) => Iso.screen(x, y, z);
const ZS = 20;  // screen pixels of height per tile, for light and culling
const LIGHT = [0.38, 0.67, 0.91];  // camera frame: right wall dim, left wall bright, tops brightest
const state = { pass: "scene", place: null, win: 0, now: 0 };

function rgb(c) {
  if (c.startsWith("#")) { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  return (c.match(/[\d.]+/g) || [0, 0, 0]).slice(0, 3).map(Number);
}
function mix(a, b, t) {
  const p = rgb(a), q = rgb(b);
  return `rgb(${p.map((v, i) => Math.round(v + (q[i] - v) * t)).join(",")})`;
}
function shade(c, f) {
  return `rgb(${rgb(c).map((v) => Math.max(0, Math.min(255, Math.round(v * f)))).join(",")})`;
}
function hash(x, y) {
  let h = (Math.round(x * 1000) * 374761393 + Math.round(y * 1000) * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}
function poly(ctx, pts, fill) {
  ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
}
function stroke(ctx, pts, colour, width, close = false) {
  ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  if (close) ctx.closePath();
  ctx.strokeStyle = colour; ctx.lineWidth = width * Iso.Cam.zoom; ctx.lineJoin = "round"; ctx.stroke();
}

// A world direction in the camera frame (quarter turns only change x and y).
function turn([dx, dy, dz]) {
  const [ax, ay] = Iso.rot(dx, dy), [ox, oy] = Iso.rot(0, 0);
  return [ax - ox, ay - oy, dz];
}
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const metric = (p) => [p[0], p[1], p[2] / ZS];

// A face: corner points and a frame (O + u*U + v*V). The normal points away from ``centre``.
function face(pts, O, U, V, centre, colour, deco) {
  const m = pts.map(metric);
  let n = cross(sub(m[1], m[0]), sub(m[2], m[0]));
  const mid = m.reduce((s, p) => [s[0] + p[0] / m.length, s[1] + p[1] / m.length, s[2] + p[2] / m.length], [0, 0, 0]);
  if (dot(n, sub(mid, metric(centre))) < 0) n = n.map((v) => -v);
  const len = Math.hypot(...n);
  return { pts, O, U, V, n: n.map((v) => v / len), colour, deco };
}
const VIEW = [1, 1, 16 / ZS];  // toward the viewer: (1, 1, 16 px) keeps the same screen point
function facing(f) {
  return dot(turn(f.n), VIEW) / Math.hypot(...VIEW);
}
function visible(f) {
  return facing(f) > 1e-6;
}
function light(f) {
  const n = turn(f.n);
  return 0.55 + 0.55 * Math.max(0, dot(n, LIGHT));
}
// The colour of paint on this face: faded by the place's state, then lit by the sun.
function lit(f, colour) {
  return shade(state.place ? Wear.tint(colour, state.place) : colour, light(f));
}
function at(f, u, v) {
  return S(f.O[0] + u * f.U[0] + v * f.V[0], f.O[1] + u * f.U[1] + v * f.V[1], f.O[2] + u * f.U[2] + v * f.V[2]);
}
function rect(ctx, f, u0, v0, u1, v1, colour) {
  poly(ctx, [at(f, u0, v0), at(f, u1, v0), at(f, u1, v1), at(f, u0, v1)], lit(f, colour));
}
function shape(ctx, f, uvs, colour) {
  poly(ctx, uvs.map(([u, v]) => at(f, u, v)), lit(f, colour));
}
function line(ctx, f, u0, v0, u1, v1, colour, width) {
  stroke(ctx, [at(f, u0, v0), at(f, u1, v1)], lit(f, colour), width);
}
// Many lines of one colour in one stroke: segs [[u0, v0, u1, v1], ...] (far fewer canvas calls).
function lines(ctx, f, segs, colour, width) {
  if (!segs.length) return;
  ctx.beginPath();
  for (const [u0, v0, u1, v1] of segs) { const a = at(f, u0, v0), b = at(f, u1, v1); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); }
  ctx.strokeStyle = lit(f, colour); ctx.lineWidth = width * Iso.Cam.zoom; ctx.lineJoin = "round"; ctx.stroke();
}
// Many rectangles, one fill for each colour: list [[u0, v0, u1, v1, colour], ...].
function rects(ctx, f, list) {
  const by = new Map();
  for (const r of list) { if (!by.has(r[4])) by.set(r[4], []); by.get(r[4]).push(r); }
  for (const [colour, group] of by) {
    ctx.beginPath();
    for (const [u0, v0, u1, v1] of group) {
      const a = at(f, u0, v0), b = at(f, u1, v0), c = at(f, u1, v1), d = at(f, u0, v1);
      ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.lineTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.closePath();
    }
    ctx.fillStyle = lit(f, colour); ctx.fill();
  }
}
// A shade in one of a few steps, so a surface of varied stones batches into a few fills.
const vary = (colour, f) => shade(colour, Math.round(f * 20) / 20);
function oval(ctx, f, u, v, ru, rv, colour, n = 14) {
  const pts = [];
  for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; pts.push(at(f, u + Math.cos(a) * ru, v + Math.sin(a) * rv)); }
  poly(ctx, pts, lit(f, colour));
}
// Something that gives light at night. In the scene pass it is its day colour. In the lights
// pass (viewer.js) it paints its night colour; everything else drawn there erases, so a light
// shows only where nothing in front of it covers it.
function emit(ctx, pts, day, nightColour) {
  if (state.pass !== "lights" || !nightColour) return poly(ctx, pts, day);
  ctx.save(); ctx.globalCompositeOperation = "source-over"; poly(ctx, pts, nightColour); ctx.restore();
}
// A lit pane: its day colour, and lit by night.
function glass(ctx, f, uvs, day, nightColour) {
  const pts = uvs.map(([u, v]) => at(f, u, v));
  emit(ctx, pts, lit(f, day), nightColour);
}
// A window of the place being drawn, boarded up as its state worsens (or nailed shut from
// inside): draws the boards and returns true, or returns false for glass.
function board(ctx, f, uvs) {
  const p = state.place;
  if (!p) return false;
  const pts = uvs.map(([u, v]) => at(f, u, v)), i = state.win++;
  if (p.boarded) { Wear.nailed(ctx, pts); return true; }
  if (Wear.boarded(p, i)) { Wear.planks(ctx, pts); return true; }
  return false;
}
function clip(ctx, f, draw) {
  ctx.save(); ctx.beginPath();
  f.pts.forEach((p, i) => { const [x, y] = S(...p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
  ctx.closePath(); ctx.clip(); draw(); ctx.restore();
}
// The underside of a roof slope that faces away: only its overhang shows, past the walls.
function underside(ctx, faces) {
  for (const f of faces) if (!visible(f)) poly(ctx, f.pts.map((p) => S(...p)), shade(f.colour, 0.42));
}
function drawFaces(ctx, faces) {
  for (const f of faces) {
    if (!visible(f)) continue;
    poly(ctx, f.pts.map((p) => S(...p)), lit(f, f.colour));
    if (f.deco) clip(ctx, f, () => f.deco(ctx, f));
  }
}

// A box: faces with frames whose u runs left to right seen from outside, v upward.
function box(x0, y0, z0, x1, y1, z1, colour, deco = {}) {
  const c = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2], w = x1 - x0, d = y1 - y0;
  return [
    face([[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], [x0, y1, z0], [1, 0, 0], [0, 0, 1], c, colour, deco.s && ((g, f) => deco.s(g, f, w))),
    face([[x1, y0, z0], [x0, y0, z0], [x0, y0, z1], [x1, y0, z1]], [x1, y0, z0], [-1, 0, 0], [0, 0, 1], c, colour, deco.n && ((g, f) => deco.n(g, f, w))),
    face([[x1, y1, z0], [x1, y0, z0], [x1, y0, z1], [x1, y1, z1]], [x1, y1, z0], [0, -1, 0], [0, 0, 1], c, colour, deco.e && ((g, f) => deco.e(g, f, d))),
    face([[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]], [x0, y0, z0], [0, 1, 0], [0, 0, 1], c, colour, deco.w && ((g, f) => deco.w(g, f, d))),
    face([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [x0, y0, z1], [1, 0, 0], [0, 1, 0], c, deco.topColour || colour, deco.top),
  ];
}

window.Eng = { state, S, ZS, rgb, mix, shade, hash, poly, stroke, face, visible, facing, light, lit, at,
  rect, shape, line, lines, rects, vary, oval, emit, glass, board, clip, drawFaces, underside, box, turn, sub };
})();
