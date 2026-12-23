// The island terrain: one cached image per rotation and zoom, then blitted under the camera.
(() => {
"use strict";
const HEIGHTS = { "~": 0, w: 2, s: 4, W: 9 };
const COLOURS = {
  '"': "#7db35a", T: "#78ad55", ",": "#8fc66a", s: "#e6d49d", ".": "#cdb38a", P: "#c2b6a2",
  F: "#7f6141", w: "#5aa9d6", W: "#9c7246", "#": "#b9ae9c", D: "#b9ae9c",
};
const SEA = { deep: "#2b6896", shallow: "#4392bf" };
let grid = null, shore = null;

function hash(x, y) {
  let h = (x * 374761393 + y * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}
function shade(hex, f) {
  const n = parseInt(hex.slice(1), 16);
  const c = [n >> 16, (n >> 8) & 255, n & 255].map((v) => Math.max(0, Math.min(255, Math.round(v * f))));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
const height = (ch) => (ch in HEIGHTS ? HEIGHTS[ch] : 6);
const at = (x, y) => (x >= 0 && y >= 0 && x < Iso.W && y < Iso.H ? grid[y][x] : "~");

function setGrid(rows) {
  grid = rows;
  Iso.setSize(rows[0].length, rows.length);
  shore = rows.map((row, y) => [...row].map((ch, x) => {
    if (ch !== "~") return 0;
    for (let d = 1; d <= 2; d++) for (let a = -d; a <= d; a++) for (let b = -d; b <= d; b++) {
      if (at(x + a, y + b) !== "~") return d;
    }
    return 9;
  }));
  levels = {}; job = null;
}

function poly(ctx, pts, fill) {
  ctx.beginPath();
  ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}

function prism(ctx, P, x, y, top, base, colour) {
  const corners = [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]];
  const up = corners.map(([cx, cy]) => P(cx, cy, top));
  if (top > base) {
    const down = corners.map(([cx, cy]) => P(cx, cy, base));
    let low = 0;
    for (let i = 1; i < 4; i++) if (up[i][1] > up[low][1]) low = i;
    for (const other of [(low + 3) % 4, (low + 1) % 4]) {
      const f = up[other][0] < up[low][0] ? 0.78 : 0.62;
      poly(ctx, [up[low], up[other], down[other], down[low]], shade(colour, f));
    }
  }
  poly(ctx, up, colour);
  return up;
}

function detail(ctx, P, x, y, ch, z) {
  const r = hash(x, y), dot = (u, v, c, s = 1.6) => {
    const [sx, sy] = P(x + u, y + v, z);
    ctx.fillStyle = c;
    ctx.fillRect(sx - s / 2, sy - s / 2, s, s);
  };
  if (ch === "F") {
    for (let i = 0.2; i < 1; i += 0.3) for (let j = 0.25; j < 1; j += 0.5) dot(i, j, y % 2 ? "#c9b043" : "#5f9a3b", 2.2);
  } else if (ch === ",") {
    if (r > 0.7) dot(0.3 + r * 0.4, 0.6, r > 0.85 ? "#f2a7c3" : "#f5e17a", 2);
  } else if (ch === '"' && r > 0.8) {
    dot(r, 1 - r, "#5f9a45", 2);
  } else if (ch === "s" && r > 0.75) {
    dot(r, 0.5, "#cdb97f", 1.5);
  }
}

// Detail levels the terrain is drawn at. Zooming scales the nearest finished level, so a
// wheel tick never redraws thousands of tiles; a sharper level is drawn in the background.
const LEVELS = [0.25, 0.5, 1, 1.6];
const MAX_SIDE = 6144;

function levelFor(zoom, dpr) {
  const b = Iso.bbox();
  const fits = LEVELS.filter((l) => (b.x1 - b.x0) * l * dpr < MAX_SIDE && (b.y1 - b.y0) * l * dpr < MAX_SIDE);
  return fits.find((l) => l >= zoom) || fits[fits.length - 1];
}

// A level is drawn in slices of a few milliseconds per frame, so a new level never freezes
// the view. Until it is done the nearest finished level is scaled in its place.
function startJob(dpr, zoom) {
  const { Cam } = Iso;
  const b = Iso.bbox(), pad = 30;
  const w = Math.ceil((b.x1 - b.x0) * zoom + pad * 2), h = Math.ceil((b.y1 - b.y0) * zoom + pad * 2);
  const canvas = document.createElement("canvas");
  canvas.width = w * dpr; canvas.height = h * dpr;
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const P = (x, y, z = 0) => {
    const [lx, ly] = Iso.local(x, y, z);
    return [(lx - b.x0) * zoom + pad, (ly - b.y0) * zoom + pad];
  };
  const tiles = [];
  for (let y = 0; y < Iso.H; y++) for (let x = 0; x < Iso.W; x++) tiles.push([Iso.depth(x + 0.5, y + 0.5), x, y]);
  tiles.sort((p, q) => p[0] - q[0]);
  return { ctx, P, tiles, i: 0, done: { canvas, w, h, x0: b.x0, y0: b.y0, pad, zoom, rot: Cam.rot, rows: grid.length,
    snow: window.Snow?.level() || 0 } };
}

function step(job, budgetMs) {
  const { ctx, P, tiles } = job, end = performance.now() + budgetMs;
  while (job.i < tiles.length && (budgetMs === Infinity || (job.i & 63) || performance.now() < end)) {
    const [, x, y] = tiles[job.i++];
    const ch = grid[y][x];
    if (ch === "~") {
      const d = shore[y][x];
      poly(ctx, [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]].map(([cx, cy]) => P(cx, cy, 0)),
        d === 9 ? SEA.deep : d === 2 ? "#3880b0" : SEA.shallow);
      continue;
    }
    const base = COLOURS[ch] || COLOURS['"'];
    const top = height(ch), bottom = ch === "W" && at(x, y + 1) === "~" ? -6 : 0;
    prism(ctx, P, x, y, top, bottom, shade(base, 0.94 + hash(x, y) * 0.1));
    if (GroundTex.ROAD.has(ch)) GroundTex.setts(ctx, P, x, y, top, at, job.done.zoom >= 1);
    else if (ch === "W") { GroundTex.pilings(ctx, P, x, y, top, bottom); GroundTex.planks(ctx, P, x, y, top, GroundTex.runOf(at, x, y)); }
    else detail(ctx, P, x, y, ch, top);
  }
  if (job.i >= tiles.length && !job.grounds) {
    job.grounds = true;
    openGrounds(job);
    if (window.Snow?.level()) for (const [, x, y] of tiles) Snow.tile(ctx, P, x, y, grid[y][x], height(grid[y][x]));  // over the places' own ground too
  }
  return job.i >= tiles.length;
}

// The open places' own ground (paving, crops, lawn: outdoor.js) over their tiles. Their models
// draw through the camera, so the camera is pointed at this image while they draw.
let open = [], openSig = "";
function openGrounds(job) {
  const C = Iso.Cam, keep = { zoom: C.zoom, x: C.x, y: C.y }, d = job.done;
  Object.assign(C, { zoom: d.zoom, x: d.pad - d.x0 * d.zoom, y: d.pad - d.y0 * d.zoom });
  try { for (const p of open) Outdoor.ground(job.ctx, p); } finally { Object.assign(C, keep); }
}
// The open places on the map: when one moves, comes or goes, the terrain is drawn again.
function setPlaces(list) {
  const o = list.filter((p) => window.Outdoor && Outdoor.has(p)), sig = o.map((p) => [p.key, p.x, p.y, p.w, p.h, p.door].join(",")).join(";");
  if (sig === openSig) return;
  open = o; openSig = sig; levels = {}; job = null;
}

let levels = {}, job = null;

function draw(ctx, dpr) {
  const { Cam } = Iso;
  if (!grid) return;
  const stale = (c) => !c || c.rot !== Cam.rot || c.rows !== grid.length || c.snow !== (window.Snow?.level() || 0);
  if (Object.values(levels).some(stale)) { levels = {}; job = null; }
  const want = levelFor(Cam.zoom, dpr);
  if (!Object.keys(levels).length) {
    // First draw, a rotation or a new map: one small level now, the rest in slices.
    const first = startJob(dpr, LEVELS[0]);
    step(first, Infinity);
    levels[LEVELS[0]] = first.done;
  }
  // Draw the wanted level first, then warm every other level, so zooming finds them ready.
  const usable = LEVELS.filter((l) => l === levelFor(l, dpr));
  const next = !levels[want] ? want : usable.find((l) => !levels[l]);
  if (!job && next !== undefined) job = startJob(dpr, next);
  if (job && step(job, 6)) { levels[job.done.zoom] = job.done; job = null; }
  const have = Object.values(levels).sort((p, q) => Math.abs(p.zoom - Cam.zoom) - Math.abs(q.zoom - Cam.zoom) || q.zoom - p.zoom);
  const cache = levels[want] || have.find((c) => c.zoom >= Cam.zoom) || have[0];
  const k = Cam.zoom / cache.zoom;
  ctx.drawImage(cache.canvas, Cam.x + (cache.x0 * cache.zoom - cache.pad) * k, Cam.y + (cache.y0 * cache.zoom - cache.pad) * k, cache.w * k, cache.h * k);
}

// Moving glints on the open water, drawn every frame over the cached ground.
function waves(ctx, now) {
  if (!grid) return;
  ctx.strokeStyle = "rgba(255,255,255,0.35)";
  ctx.lineWidth = Math.max(1, Iso.Cam.zoom);
  for (let i = 0; i < 160; i++) {
    const x = Math.floor(hash(i, 7) * Iso.W), y = Math.floor(hash(i, 11) * Iso.H);
    if (grid[y][x] !== "~") continue;
    const phase = (now / 1400 + hash(i, 3) * 6) % 6;
    if (phase > 1) continue;
    const [sx, sy] = Iso.screen(x + 0.5, y + 0.5, 0);
    const len = 6 * Iso.Cam.zoom * Math.sin(phase * Math.PI);
    ctx.beginPath(); ctx.moveTo(sx - len, sy); ctx.lineTo(sx + len, sy); ctx.stroke();
  }
}

window.Ground = { setGrid, setPlaces, draw, waves, clear: () => { levels = {}; job = null; }, height: (x, y) => height(at(Math.floor(x), Math.floor(y))), at, hash, shade, poly };
})();
