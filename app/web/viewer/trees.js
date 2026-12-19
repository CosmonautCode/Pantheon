// The island's woods (the user's choice of 2026-12-19): half cone trees, half spruce. A big
// island has thousands of trees, so each kind and size is drawn once into a small image at the
// current zoom and each tree is one copy of it, on whole pixels so nothing is resampled (they do
// not sway: a second copy for the crown cost more than the old trees). Trees look the same from
// every camera turn, so a turn needs no new images; a new zoom redraws only the eight images.
(() => {
"use strict";
const T = TreeShapes, KINDS = [T.cone, T.spruce], SIZES = 4;
const MAX_IMAGES = 32;
const BOX = { left: 20, right: 20, up: 66, down: 8 };  // image bounds round the foot, in px at zoom 1
const cache = new Map();

// Which tree and size grows on tile (x, y): fixed by the tile, so it never changes.
function pick(x, y) {
  const r = Eng.hash(x * 1.7, y * 2.3), k = Math.min(SIZES - 1, Math.floor(Eng.hash(y, x) * SIZES));
  return [r < 0.5 ? 0 : 1, k];
}
function sprite(kind, size, zoom) {
  const dpr = window.devicePixelRatio || 1, key = `${kind}|${size}|${zoom.toFixed(4)}|${dpr}`;
  let s = cache.get(key);
  if (s) return s;
  const w = Math.ceil((BOX.left + BOX.right) * zoom * dpr), h = Math.ceil((BOX.up + BOX.down) * zoom * dpr), canvas = document.createElement("canvas");
  canvas.width = w; canvas.height = h;
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  KINDS[kind](g, BOX.left * zoom, BOX.up * zoom, zoom, (size + 0.5) / SIZES, 0);
  s = { canvas, w: w / dpr, h: h / dpr, dpr };
  if (cache.size >= MAX_IMAGES) cache.delete(cache.keys().next().value);
  cache.set(key, s);
  return s;
}
// Draw the tree on tile (x, y).
function draw(ctx, x, y) {
  const zoom = Iso.Cam.zoom, [kind, size] = pick(x, y), s = sprite(kind, size, zoom), d = s.dpr;
  const [sx, sy] = Iso.screen(x + 0.5, y + 0.5, 6);
  ctx.drawImage(s.canvas, Math.round((sx - BOX.left * zoom) * d) / d, Math.round((sy - BOX.up * zoom) * d) / d, s.w, s.h);
}

window.Trees = { draw, pick, clear: () => cache.clear() };
})();
