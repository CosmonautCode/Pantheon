// The detailed models in the game (the user's designs of 2026-12-18): which model each kind of
// place has, a house style for each home, and the drawing. A model is drawn once into an image
// for its camera turn, zoom and state, and that image is reused each frame: the scene image by
// day, and at night, in the lights pass (viewer.js), its own lights. Smoke and flags move, so
// they are drawn live over the image. A ruin keeps the old broken shell (buildings.js).
(() => {
"use strict";
const MAKE = {
  home: (p) => Houses.body(p, homeStyle(p)),
  town_hall: (p) => CivicModels.hall(p), terminal: (p) => CivicModels.statue(p), radio_station: (p) => CivicModels.radio(p),
  tavern: (p) => Town.tavern(p), cafe: (p) => Town.cafe(p), clinic: (p) => Town.clinic(p),
  watch_house: (p) => Town.watch(p), workshop: (p) => Town.workshop(p), bank: (p) => Town.bank(p),
  library: (p) => Town.library(p), press: (p) => Town.press(p), fire_station: (p) => Town.fire(p),
  black_market: (p) => Town.black(p),
};
// How high each model reaches (for its image) and where its name label sits.
const HEIGHT = { town_hall: 120, radio_station: 135, terminal: 70 };
const LABEL = { town_hall: 82, terminal: 64, radio_station: 40, tavern: 54, cafe: 42, clinic: 36,
  watch_house: 42, workshop: 40, bank: 38, library: 46, press: 48, fire_station: 38, black_market: 30 };
const VARIANTS = {
  A: [{}, { shutter: "#3f8f6a" }, { shutter: "#d4a032", roof: "#b8583a" }],
  B: [{}, { plaster: "#e9cfa8" }, { plaster: "#f0d6d0", roof: "#5e5248" }],
  C: [{}, { door: "#2f6aa8" }, { door: "#3f7a4a", roof: "#4a5560" }],
};

// Home n has style A, B or C in turn, and one of its style's colour variants.
function homeStyle(p) {
  const n = parseInt(String(p.key).split("_")[1], 10) || Math.round(p.x * 7 + p.y * 13);
  const style = "ABC"[n % 3], variant = VARIANTS[style][Math.floor(n / 3) % 3];
  return Houses["style" + style](variant);
}

const has = (p) => !!MAKE[p.kind];
const cache = new Map();  // key -> image; the oldest go first
const byPlace = new Map();  // the same images by place and look: base -> Map(level -> image)
const MAX_IMAGES = 90;
const MAX_ZOOM = 2.5;  // images are never drawn larger: closer in, they are scaled (at most 1.2x)
const LEVELS = 2;  // zoom steps kept for each place: the newest and the one before
const STEP = 1.06;  // images are drawn at zoom steps 6% apart and scaled to the zoom between
const SETTLE_MS = 150;  // the zoom must rest this long before sharper images are drawn
const PER_FRAME = 1;  // sharper images drawn in one frame while the zoom rests (the canvas
// draws lazily, so a time budget would not see the real cost: a count does)
const pace = { zoom: null, changed: 0, now: 0, drawn: 0 };  // drawn: images drawn, for tests

// Each frame (viewer.js): note whether the zoom is moving, and start this frame's count.
function frame(still = false) {
  pace.now = performance.now(); pace.left = PER_FRAME;
  if (still) { pace.zoom = Iso.Cam.zoom; pace.changed = 0; pace.left = Infinity; return; }  // a picture: every image sharp at once
  if (Iso.Cam.zoom !== pace.zoom) { pace.zoom = Iso.Cam.zoom; pace.changed = pace.now; }
}
// May a sharper image be drawn now? Not while zooming, and only a few a frame.
const mayDraw = () => pace.now - pace.changed > SETTLE_MS && pace.left > 0;

// The model of place ``p`` as an image, for this camera and the pass ("scene"/"lights"). While
// the zoom moves, or the frame's budget is spent, the nearest zoom step already drawn is scaled
// instead; a place never drawn yet is drawn at once.
function image(p, pass) {
  const real = Iso.Cam.zoom, dpr = window.devicePixelRatio || 1;
  const level = Math.round(Math.log(Math.min(real, MAX_ZOOM)) / Math.log(STEP)), z = Math.pow(STEP, level);
  const base = [p.key, p.kind, p.x, p.y, p.w, p.h, Iso.Cam.rot, p.state, !!p.burnt, !!p.boarded, pass, dpr].join("|");
  const key = `${base}|${level}`, found = cache.get(key);
  if (found) return found;
  let near = null;
  for (const m of (byPlace.get(base) || new Map()).values()) if (!near || Math.abs(m.level - level) < Math.abs(near.level - level)) near = m;
  if (near && !mayDraw()) return near;
  Iso.Cam.zoom = z;
  try { return draw(p, pass, base, key, z, dpr, level); } finally { Iso.Cam.zoom = real; }
}
function draw(p, pass, base, key, z, dpr, level) {
  pace.drawn += 1; pace.left -= 1;
  const top = HEIGHT[p.kind] || 75, pts = [];
  for (const [x, y] of [[p.x - 0.6, p.y - 0.6], [p.x + p.w + 0.6, p.y - 0.6], [p.x + p.w + 0.6, p.y + p.h + 0.6], [p.x - 0.6, p.y + p.h + 0.6]]) {
    for (const h of [0, top]) pts.push(Iso.screen(x, y, h));
  }
  const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
  const x0 = Math.floor(Math.min(...xs) - 6 * z), y0 = Math.floor(Math.min(...ys) - 6 * z);
  const w = Math.ceil(Math.max(...xs) + 6 * z - x0), h = Math.ceil(Math.max(...ys) + 6 * z - y0);
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.ceil(w * dpr)); canvas.height = Math.max(1, Math.ceil(h * dpr));
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, -x0 * dpr, -y0 * dpr);
  if (pass === "lights") g.globalCompositeOperation = "destination-out";
  const keep = { ...Eng.state };
  Object.assign(Eng.state, { pass, place: p, win: 0 });
  try { Eng.scene(MAKE[p.kind](p), g); } finally { Object.assign(Eng.state, keep); }
  const [ax, ay] = Iso.screen(p.x, p.y, 0), made = { canvas, dx: x0 - ax, dy: y0 - ay, w, h, z, level, base };
  while (cache.size >= MAX_IMAGES) {
    const [oldKey, old] = cache.entries().next().value;
    cache.delete(oldKey); byPlace.get(old.base)?.delete(old.level);
  }
  cache.set(key, made);
  if (!byPlace.has(base)) byPlace.set(base, new Map());
  const mine = byPlace.get(base);
  mine.set(level, made);
  for (const [lv, old] of mine) {  // only the newest steps of a place are kept
    if (mine.size <= LEVELS) break;
    if (lv !== level) { mine.delete(lv); cache.delete(`${old.base}|${lv}`); }
  }
  return made;
}

function blit(ctx, p, pass) {
  const m = image(p, pass), [ax, ay] = Iso.screen(p.x, p.y, 0), k = Iso.Cam.zoom / m.z;
  ctx.drawImage(m.canvas, ax + m.dx * k, ay + m.dy * k, m.w * k, m.h * k);
}

// Draw place ``p`` with its model. False when it has none (or is a ruin): buildings.js draws it.
function building(ctx, p, night, now) {
  if (!has(p) || Wear.rank(p) >= 4) return false;
  Wear.fade(ctx, p, now, (q) => {
    if (Eng.state.pass === "lights") {  // erase what it hides, then lay its own lights
      blit(ctx, q, "scene");
      if (!q.dark) { ctx.save(); ctx.globalCompositeOperation = "source-over"; blit(ctx, q, "lights"); ctx.restore(); }
    } else blit(ctx, q, "scene");
    live(ctx, q, now);
  });
  return true;
}

// The moving parts over the image: chimney smoke and the flags.
function live(ctx, p, now) {
  if (p.kind === "home") Homes.door(ctx, p, now);  // open and lit as someone goes in or out
  if (Wear.rank(p) < 3) for (const at of chimneys(p)) smoke(ctx, at, now, p.x * 7 + p.y);
  if (p.kind === "town_hall") CivicModels.flag(ctx, p, now, Buildings.world);
  if (p.kind === "watch_house") Town.flag(ctx, p, now, Buildings.world);
}
function chimneys(p) {
  if (p.kind === "tavern") return Town.tavernSmoke(p);
  if (p.kind !== "home") return [];
  const st = homeStyle(p), zt = 6 + st.plinth + st.wallH;
  return st.smoke ? st.smoke({ x0: p.x + 0.18, y0: p.y + 0.2, x1: p.x + p.w - 0.18, y1: p.y + p.h - 0.32, zt, zr: zt + st.roofH }) : [];
}
function smoke(ctx, [x, y, zTop], now, seed) {
  const z = Iso.Cam.zoom, [sx, sy] = Iso.screen(x, y, zTop);
  for (let i = 0; i < 3; i++) {
    const t = ((now / 2600 + i / 3 + seed * 0.13) % 1);
    ctx.fillStyle = `rgba(235,235,235,${0.42 * (1 - t)})`;
    ctx.beginPath(); ctx.arc(sx + t * 7 * z, sy - 2 * z - t * 22 * z, (2 + t * 4) * z, 0, Math.PI * 2); ctx.fill();
  }
}

// Where a place's name label sits, or null for the old table's height.
function labelZ(p) { return has(p) ? LABEL[p.kind] ?? null : null; }

window.Models = { has, building, labelZ, homeStyle, frame, pace, clear: () => { cache.clear(); byPlace.clear(); } };
})();
