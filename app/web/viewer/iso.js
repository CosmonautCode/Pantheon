// Isometric camera: rotate the grid in quarter turns, project to the screen, pan and zoom.
(() => {
"use strict";
let W = 48, H = 32;
const TW = 32, TH = 16;
const Cam = { x: 0, y: 0, zoom: 1, rot: 0, follow: null, version: 0 };

function rot(x, y, r = Cam.rot) {
  if (r === 1) return [H - y, x];
  if (r === 2) return [W - x, H - y];
  if (r === 3) return [y, W - x];
  return [x, y];
}
function unrot(rx, ry, r = Cam.rot) {
  if (r === 1) return [ry, H - rx];
  if (r === 2) return [W - rx, H - ry];
  if (r === 3) return [W - ry, rx];
  return [rx, ry];
}
// Position at zoom 1 relative to the map origin (no camera offset).
function local(x, y, z = 0) {
  const [rx, ry] = rot(x, y);
  return [((rx - ry) * TW) / 2, ((rx + ry) * TH) / 2 - z];
}
function screen(x, y, z = 0) {
  const [lx, ly] = local(x, y, z);
  return [lx * Cam.zoom + Cam.x, ly * Cam.zoom + Cam.y];
}
function depth(x, y) {
  const [rx, ry] = rot(x, y);
  return rx + ry;
}
function unproject(sx, sy) {
  const lx = (sx - Cam.x) / Cam.zoom, ly = (sy - Cam.y) / Cam.zoom + 6;
  const a = (2 * lx) / TW, b = (2 * ly) / TH;
  return unrot((a + b) / 2, (b - a) / 2);
}
function bbox() {
  const pts = [[0, 0], [W, 0], [W, H], [0, H]].map(([x, y]) => local(x, y));
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys) - 80, y1: Math.max(...ys) + 20 };
}
function lookAt(gx, gy, vw, vh) {
  const [lx, ly] = local(gx, gy);
  Cam.x = vw / 2 - lx * Cam.zoom;
  Cam.y = vh / 2 - ly * Cam.zoom;
}
function fit(vw, vh) {
  const b = bbox();
  glide.target = null;
  Cam.zoom = Math.max(0.15, Math.min(2.5, Math.min(vw / (b.x1 - b.x0), vh / (b.y1 - b.y0)) * 0.95));
  lookAt(W / 2, H / 2, vw, vh);
  Cam.version++;
}
function setSize(w, h) {
  W = w;
  H = h;
  Cam.version++;
}
// Wheel and keys set a target; ease() moves the camera a little toward it each frame.
const glide = { target: null, sx: 0, sy: 0 };
function zoomAt(factor, sx, sy) {
  glide.target = Math.max(0.15, Math.min(3, (glide.target ?? Cam.zoom) * factor));
  glide.sx = sx; glide.sy = sy;
}
function ease() {
  if (glide.target === null) return;
  const gap = glide.target / Cam.zoom;
  const done = Math.abs(gap - 1) < 0.002;
  zoomNow(done ? gap : Math.pow(gap, 0.22), glide.sx, glide.sy);
  if (done) glide.target = null;
}
function zoomNow(factor, sx, sy) {
  const before = Cam.zoom;
  Cam.zoom = Math.max(0.15, Math.min(3, Cam.zoom * factor));
  const k = Cam.zoom / before;
  Cam.x = sx - (sx - Cam.x) * k;
  Cam.y = sy - (sy - Cam.y) * k;
  Cam.version++;
}
function rotate(dir, vw, vh) {
  const [gx, gy] = unproject(vw / 2, vh / 2);
  Cam.rot = (Cam.rot + dir + 4) % 4;
  lookAt(gx, gy, vw, vh);
  Cam.version++;
}
function pan(dx, dy) {
  Cam.x += dx;
  Cam.y += dy;
  Cam.follow = null;
}

window.Iso = { get W() { return W; }, get H() { return H; }, setSize, TW, TH, Cam, rot, local, screen, depth, unproject, bbox, lookAt, fit, zoomAt, ease, rotate, pan };
})();
