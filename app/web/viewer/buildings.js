// 2.5D buildings: walls, hip roofs, doors, windows that light up at night, and details.
(() => {
"use strict";
const { poly, shade } = Ground;
const STYLE = {
  home: { wall: "#f1ece0", roof: "#b5553c", h: 16, r: 10, chimney: true },
  library: { wall: "#d9cbb0", roof: "#6d4c8c", h: 24, r: 12 },
  press: { wall: "#e6ddd0", roof: "#8c3b3b", h: 20, r: 10, chimney: true },
  cafe: { wall: "#f4e3c3", roof: "#c9742e", h: 18, r: 10, chimney: true },
  town_hall: { wall: "#e8e1d2", roof: "#a9483a", h: 26, r: 8, grand: true }, // the Government Hall (doc 25)
  watch_house: { wall: "#c9c3b8", roof: "#34507a", h: 20, r: 10 },
  clinic: { wall: "#fbfbf7", roof: "#8fb0c4", h: 20, r: 9, cross: true },
  workshop: { wall: "#b8a48a", roof: "#4f6f6f", h: 18, r: 9, chimney: true },
  tavern: { wall: "#c8a27a", roof: "#5b3a24", h: 18, r: 10, chimney: true },
  bank: { wall: "#e2ddd2", roof: "#3c4a5a", h: 24, r: 10, flag: true },
  graveyard: { wall: "#9a9a92", roof: "#5f6b5f", h: 4, r: 2 },
  black_market: { wall: "#4a4038", roof: "#2a2320", h: 14, r: 6 },
  terminal: { wall: "#d9d3c4", roof: "#f1ede4", h: 32, r: 0, statue: true }, // the Statue of Themis (doc 23); h places the label
  radio_station: { wall: "#d8d2c4", roof: "#5a6b7a", h: 12, r: 6, mast: true }, // doc 35
  fire_station: { wall: "#a8432f", roof: "#3e3e46", h: 18, r: 8, bell: true }, // doc 35
};

const S = (x, y, z) => Iso.screen(x, y, z);
function frontWalls(corners) {
  const pts = corners.map(([x, y]) => Iso.screen(x, y, 0));
  let low = 0;
  for (let i = 1; i < 4; i++) if (pts[i][1] > pts[low][1]) low = i;
  return [[low, (low + 3) % 4], [low, (low + 1) % 4]];
}

function wallQuad(a, b, t0, t1, z0, z1) {
  const lerp = (t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const [p, q] = [lerp(t0), lerp(t1)];
  return [S(p[0], p[1], z0), S(q[0], q[1], z0), S(q[0], q[1], z1), S(p[0], p[1], z1)];
}

function roof(ctx, x0, y0, x1, y1, zh, zr, colour) {
  const w = x1 - x0, h = y1 - y0, planes = [];
  if (w >= h) {
    const ym = (y0 + y1) / 2, r1 = [x0 + h / 2, ym], r2 = [x1 - h / 2, ym];
    planes.push([[x0, y0, zh], [x1, y0, zh], [...r2, zr], [...r1, zr]], [[x0, y1, zh], [x1, y1, zh], [...r2, zr], [...r1, zr]],
      [[x0, y0, zh], [x0, y1, zh], [...r1, zr]], [[x1, y0, zh], [x1, y1, zh], [...r2, zr]]);
  } else {
    const xm = (x0 + x1) / 2, r1 = [xm, y0 + w / 2], r2 = [xm, y1 - w / 2];
    planes.push([[x0, y0, zh], [x0, y1, zh], [...r2, zr], [...r1, zr]], [[x1, y0, zh], [x1, y1, zh], [...r2, zr], [...r1, zr]],
      [[x0, y0, zh], [x1, y0, zh], [...r1, zr]], [[x0, y1, zh], [x1, y1, zh], [...r2, zr]]);
  }
  const centre = Iso.depth((x0 + x1) / 2, (y0 + y1) / 2);
  planes
    .map((pl) => ({ pl, d: Iso.depth(pl.reduce((s, p) => s + p[0], 0) / pl.length, pl.reduce((s, p) => s + p[1], 0) / pl.length) }))
    .sort((a, b) => a.d - b.d)
    .forEach(({ pl, d }) => poly(ctx, pl.map(([x, y, z]) => S(x, y, z)), shade(colour, d > centre ? 1.05 : 0.8)));
}

// A building in its state (doc 35): a change of state fades in over 2 seconds. A kind with a
// detailed model (models.js, the user's designs of 2026-12-18) is drawn by it; a ruin, and a kind
// without one, the old way.
function building(ctx, p, night, now) {
  if (Models.building(ctx, p, night, now)) return;
  Wear.fade(ctx, p, now, (q) => drawBuilding(ctx, q, night, now));
}

function drawBuilding(ctx, p, night, now) {
  const st = STYLE[p.kind] || STYLE.home;
  if (st.statue) return statue(ctx, p, st, night);
  if (st.grand) return grand(ctx, p, st, night, now);
  if (Wear.rank(p) >= 4) return Wear.shell(ctx, p, st, st.wall);  // a ruin, or destroyed
  let [x0, y0, x1, y1] = [p.x + 0.08, p.y + 0.08, p.x + p.w - 0.08, p.y + p.h - 0.08];
  if (st.tower) [x0, y0, x1, y1] = [p.x + 0.9, p.y + 0.6, p.x + p.w - 0.9, p.y + p.h - 0.4];
  const base = 6, top = base + st.h, wall = Wear.hex(Wear.tint(st.wall, p));
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  let win = 0;
  frontWalls(corners).forEach(([i, j], side) => {
    const a = corners[i], b = corners[j];
    const left = S(b[0], b[1], 0)[0] < S(a[0], a[1], 0)[0];
    poly(ctx, wallQuad(a, b, 0, 1, base, top), shade(wall, left ? 0.92 : 0.76));
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const doorWall = Math.abs(a[1] - y1) < 0.01 && Math.abs(b[1] - y1) < 0.01;
    const doorT = doorWall ? (p.door[0] + 0.5 - a[0]) / (b[0] - a[0]) : -1;
    for (let t = 0.7 / len; t < 1 - 0.4 / len; t += 1.3 / len) {
      if (doorWall && Math.abs(t - doorT) < 0.9 / len) continue;
      const pane = wallQuad(a, b, t, t + 0.35 / len, base + st.h * 0.45, base + st.h * 0.75);
      if (p.boarded) Wear.nailed(ctx, pane);  // doc 35: boarded up from inside
      else if (Wear.boarded(p, win++)) Wear.planks(ctx, pane);
      else poly(ctx, pane, night ? "#ffd36b" : st.tower ? "#7cc8ff" : "#9cc8e8");
    }
    if (doorWall && doorT >= 0) {
      const door = wallQuad(a, b, doorT - 0.28 / len, doorT + 0.28 / len, base, base + 11);
      poly(ctx, door, "#5a3b22");
      if (p.boarded) Wear.nailed(ctx, door);
    }
    Wear.cracks(ctx, a, b, base, top, p, side);
  });
  if (st.tower) return tower(ctx, x0, y0, x1, y1, top, night, now);
  roof(ctx, x0 - 0.12, y0 - 0.12, x1 + 0.12, y1 + 0.12, top, top + st.r, Wear.hex(Wear.tint(st.roof, p)));
  Wear.roofGaps(ctx, x0 + 0.3, y0 + 0.3, x1 - 0.6, y1 - 0.6, top + st.r * 0.5, p);
  if (st.chimney && Wear.rank(p) < 3) chimney(ctx, x0 + 0.5, y0 + 0.4, top, st.r, now);
  if (st.flag) flag(ctx, (x0 + x1) / 2, (y0 + y1) / 2, top + st.r, now);
  if (st.cross) cross(ctx, (x0 + x1) / 2, (y0 + y1) / 2, top + st.r + 4);
  if (st.mast) mast(ctx, x1 - 0.6, y0 + 0.6, top, night, now);
  if (st.bell) bell(ctx, (x0 + x1) / 2, y1, top);
  if (Wear.rank(p) >= 3) Wear.rubble(ctx, p, 3);  // unsafe: stone already falling
}

// A solid block: its two front walls and its top.
function block(ctx, x0, y0, x1, y1, z0, z1, colour) {
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  for (const [i, j] of frontWalls(corners)) {
    const a = corners[i], b = corners[j];
    const left = S(b[0], b[1], 0)[0] < S(a[0], a[1], 0)[0];
    poly(ctx, wallQuad(a, b, 0, 1, z0, z1), shade(colour, left ? 0.92 : 0.76));
  }
  poly(ctx, corners.map(([x, y]) => S(x, y, z1)), shade(colour, 1.04));
}

// The Statue of Themis: a two-step stone plinth, and on it a marble figure, robed and
// blindfolded, with scales held out in one hand and a sword down in the other.
function statue(ctx, p, st, night) {
  const cx = p.x + p.w / 2, cy = p.y + p.h / 2;
  const half = Math.min(p.w, p.h) / 2;
  block(ctx, cx - half + 0.2, cy - half + 0.2, cx + half - 0.2, cy + half - 0.2, 0, 4, Wear.hex(Wear.tint("#a8a293", p)));
  block(ctx, cx - half + 0.6, cy - half + 0.6, cx + half - 0.6, cy + half - 0.6, 4, 9, Wear.hex(Wear.tint("#bdb7a8", p)));
  if (Wear.rank(p) >= 4) return Wear.rubble(ctx, p, 8);  // the figure has fallen and broken
  const z = Iso.Cam.zoom, [sx, sy] = S(cx, cy, 9);
  const marble = Wear.tint(night ? "#c9cfd8" : st.roof, p), shadow = Wear.tint(night ? "#9aa3b0" : st.wall, p);
  const at = (dx, dy) => [sx + dx * z, sy - dy * z];
  poly(ctx, [at(-7, 0), at(7, 0), at(4, 22), at(-4, 22)], marble); // the robe
  poly(ctx, [at(1, 0), at(7, 0), at(4, 22), at(2, 22)], shadow); // its shaded side
  poly(ctx, [at(-4, 22), at(4, 22), at(3, 27), at(-3, 27)], marble); // the shoulders
  ctx.fillStyle = marble;
  ctx.beginPath(); ctx.arc(sx, sy - 31 * z, 4 * z, 0, Math.PI * 2); ctx.fill(); // the head
  ctx.fillStyle = "#6f6a60";
  ctx.fillRect(sx - 4 * z, sy - 32.5 * z, 8 * z, 1.6 * z); // the blindfold
  ctx.strokeStyle = shadow; ctx.lineWidth = Math.max(1, 1.4 * z);
  ctx.beginPath(); ctx.moveTo(...at(-3, 24)); ctx.lineTo(...at(-9, 27)); ctx.lineTo(...at(-9, 31)); ctx.stroke(); // the raised arm
  ctx.strokeStyle = "#b8962e"; ctx.lineWidth = Math.max(1, z);
  ctx.beginPath(); ctx.moveTo(...at(-15, 31)); ctx.lineTo(...at(-3, 31)); ctx.stroke(); // the beam of the scales
  for (const dx of [-15, -3]) {
    ctx.beginPath(); ctx.moveTo(...at(dx, 31)); ctx.lineTo(...at(dx, 26)); ctx.stroke();
    poly(ctx, [at(dx - 2.5, 26), at(dx + 2.5, 26), at(dx, 24.5)], "#d4b24a"); // a pan
  }
  ctx.strokeStyle = shadow; ctx.lineWidth = Math.max(1, 1.4 * z);
  ctx.beginPath(); ctx.moveTo(...at(4, 22)); ctx.lineTo(...at(8, 12)); ctx.stroke(); // the lowered arm
  ctx.strokeStyle = "#8d949c"; ctx.lineWidth = Math.max(1, 1.2 * z);
  ctx.beginPath(); ctx.moveTo(...at(8, 14)); ctx.lineTo(...at(8, -2)); ctx.stroke(); // the sword
  ctx.beginPath(); ctx.moveTo(...at(5.5, 12)); ctx.lineTo(...at(10.5, 12)); ctx.stroke(); // its guard
}

// The Government Hall: a two-step marble podium, a lit hall behind a colonnade of white columns
// under a marble band, a low tiled roof, and a gold dome with the flag on top.
function grand(ctx, p, st, night, now) {
  const [x0, y0, x1, y1] = [p.x + 0.05, p.y + 0.05, p.x + p.w - 0.05, p.y + p.h - 0.05];
  const t = (c) => Wear.hex(Wear.tint(c, p));
  block(ctx, x0 - 0.25, y0 - 0.25, x1 + 0.25, y1 + 0.25, 0, 3, t("#b9b2a2"));
  block(ctx, x0, y0, x1, y1, 3, 6, t("#cfc8b8"));
  const base = 6, top = base + st.h, inset = 0.45;
  if (Wear.rank(p) >= 4) return grandRuin(ctx, p, x0, y0, x1, y1, base, top);
  const core = [[x0 + inset, y0 + inset], [x1 - inset, y0 + inset], [x1 - inset, y1 - inset], [x0 + inset, y1 - inset]];
  for (const [i, j] of frontWalls(core)) {
    const a = core[i], b = core[j], left = S(b[0], b[1], 0)[0] < S(a[0], a[1], 0)[0];
    poly(ctx, wallQuad(a, b, 0, 1, base, top - 4), shade(t(night ? "#6d5a3a" : "#8f8676"), left ? 0.95 : 0.8)); // the shaded hall
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    let win = 0;
    for (let u = 0.6 / len; u < 1 - 0.3 / len; u += 1.2 / len) { // tall windows, warm at night
      const pane = wallQuad(a, b, u, u + 0.3 / len, base + 4, top - 8);
      if (Wear.boarded(p, win++)) Wear.planks(ctx, pane); else poly(ctx, pane, night ? "#ffd36b" : "#5d6f80");
    }
  }
  const outer = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  frontWalls(outer).forEach(([i, j], side) => {
    const a = outer[i], b = outer[j], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const count = Math.max(3, Math.round(len / 0.9)), w = 0.2 / len;
    for (let k = 0; k <= count; k++) { // the columns, evenly along the edge
      const u = Math.min(1 - w, Math.max(0, k / count - w / 2));
      poly(ctx, wallQuad(a, b, u, u + w, base, top - 3), shade(t("#f6f2e8"), 0.98));
      poly(ctx, wallQuad(a, b, u + w * 0.6, u + w, base, top - 3), shade(t("#f6f2e8"), 0.8));
    }
    poly(ctx, wallQuad(a, b, 0, 1, top - 3, top), shade(t(st.wall), 0.95)); // the marble band
    Wear.cracks(ctx, a, b, base, top, p, side);
  });
  roof(ctx, x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1, top, top + st.r, t(st.roof));
  Wear.roofGaps(ctx, x0 + 0.5, y0 + 0.5, x1 - 0.8, y1 - 0.8, top + st.r * 0.5, p);
  const z = Iso.Cam.zoom, [sx, sy] = S((x0 + x1) / 2, (y0 + y1) / 2, top + st.r);
  ctx.fillStyle = "#e8e1d2"; ctx.fillRect(sx - 9 * z, sy - 5 * z, 18 * z, 5 * z); // the drum
  ctx.fillStyle = night ? "#b89a4e" : "#d4ad4a";
  ctx.beginPath(); ctx.ellipse(sx, sy - 5 * z, 9 * z, 9 * z, 0, Math.PI, 0); ctx.fill(); // the dome
  ctx.strokeStyle = "#444"; ctx.lineWidth = z; // the flag, from the top of the dome
  ctx.beginPath(); ctx.moveTo(sx, sy - 14 * z); ctx.lineTo(sx, sy - 30 * z); ctx.stroke();
  Banners.flag(ctx, sx, sy - 30 * z, z, now, Buildings.world, 1.2);
}

// The Hall as a ruin: the podium, broken columns of uneven height, no roof, no dome.
function grandRuin(ctx, p, x0, y0, x1, y1, base, top) {
  const outer = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  for (const [i, j] of frontWalls(outer)) {
    const a = outer[i], b = outer[j], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const count = Math.max(3, Math.round(len / 0.9)), w = 0.2 / len;
    for (let k = 0; k <= count; k++) {
      const u = Math.min(1 - w, Math.max(0, k / count - w / 2));
      const h = base + (top - 3 - base) * (Wear.rank(p) >= 5 ? 0.15 : 0.35) * (0.4 + Ground.hash(p.x + k, p.y + i));
      poly(ctx, wallQuad(a, b, u, u + w, base, h), shade(Wear.hex(Wear.tint("#f6f2e8", p)), 0.9));
    }
  }
  Wear.rubble(ctx, p, 14);
}

// Doc 35: the Radio Station's lattice mast, with a red light that blinks at night.
function mast(ctx, x, y, top, night, now) {
  const z = Iso.Cam.zoom, [bx, by] = S(x, y, top), h = 46 * z;
  ctx.strokeStyle = "#6f7780"; ctx.lineWidth = Math.max(1, z);
  ctx.beginPath(); ctx.moveTo(bx - 4 * z, by); ctx.lineTo(bx, by - h); ctx.lineTo(bx + 4 * z, by); ctx.stroke();
  for (let k = 1; k < 6; k++) {
    const yy = by - (h * k) / 6, w = 4 * z * (1 - k / 6);
    ctx.beginPath(); ctx.moveTo(bx - w, yy); ctx.lineTo(bx + w, yy - h / 12); ctx.stroke();
  }
  if (night && Math.floor(now / 700) % 2 === 0) { ctx.fillStyle = "#ff3b30"; ctx.fillRect(bx - 1.5 * z, by - h - 2 * z, 3 * z, 3 * z); }
}

// Doc 35: the Fire Station's bell over the door.
function bell(ctx, x, y, top) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, top - 2);
  ctx.fillStyle = "#c9a23a";
  ctx.beginPath(); ctx.moveTo(sx - 3 * z, sy); ctx.quadraticCurveTo(sx, sy - 8 * z, sx + 3 * z, sy); ctx.closePath(); ctx.fill();
}

function chimney(ctx, x, y, top, r, now) {
  const z = Iso.Cam.zoom;
  const [sx, sy] = S(x, y, top + r * 0.6);
  ctx.fillStyle = "#7a5a48";
  ctx.fillRect(sx - 2.5 * z, sy - 8 * z, 5 * z, 8 * z);
  for (let i = 0; i < 3; i++) {
    const t = ((now / 2600 + i / 3) % 1);
    ctx.fillStyle = `rgba(235,235,235,${0.45 * (1 - t)})`;
    ctx.beginPath();
    ctx.arc(sx + t * 7 * z, sy - 9 * z - t * 22 * z, (2 + t * 4) * z, 0, Math.PI * 2);
    ctx.fill();
  }
}

function flag(ctx, x, y, zTop, now) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, zTop);
  ctx.strokeStyle = "#444"; ctx.lineWidth = z;
  ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(sx, sy - 18 * z); ctx.stroke();
  Banners.flag(ctx, sx, sy - 18 * z, z, now, Buildings.world);
}

function cross(ctx, x, y, zTop) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, zTop);
  ctx.fillStyle = "#e23b3b";
  ctx.fillRect(sx - 1.5 * z, sy - 6 * z, 3 * z, 9 * z);
  ctx.fillRect(sx - 4.5 * z, sy - 3 * z, 9 * z, 3 * z);
}

function tower(ctx, x0, y0, x1, y1, top, night, now) {
  const z = Iso.Cam.zoom, [sx, sy] = S((x0 + x1) / 2, (y0 + y1) / 2, top);
  ctx.fillStyle = night ? "#b6e1ff" : "#7cc8ff";
  ctx.fillRect(sx - 6 * z, sy - 10 * z, 12 * z, 10 * z);
  poly(ctx, [[sx - 8 * z, sy - 10 * z], [sx + 8 * z, sy - 10 * z], [sx, sy - 20 * z]], "#1d2b3d");
  if (!night) return;
  const angle = (now / 1800) % (Math.PI * 2);
  const reach = 260 * z;
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  const g = ctx.createRadialGradient(sx, sy - 5 * z, 0, sx, sy - 5 * z, reach);
  g.addColorStop(0, "rgba(150,215,255,0.45)");
  g.addColorStop(1, "rgba(150,215,255,0)");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.moveTo(sx, sy - 5 * z);
  ctx.arc(sx, sy - 5 * z, reach, angle - 0.12, angle + 0.12);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

function label(ctx, p) {
  p.labelBox = null;
  if (p.kind === "home" || Iso.Cam.zoom < 0.55) return;
  const st = STYLE[p.kind];
  const zTop = Models.labelZ(p) ?? (st ? 6 + st.h + st.r + (st.grand ? 30 : 10) : 16);
  const [sx, sy] = S(p.x + p.w / 2, p.y + p.h / 2, zTop);
  const text = p.name.replace(/^the /, "").replace(/ \(the cafe\)/, "");
  ctx.font = `${Math.round(10 + Iso.Cam.zoom * 2)}px Segoe UI, sans-serif`;
  const w = ctx.measureText(text).width + 10;
  ctx.fillStyle = p.open ? "rgba(255,255,255,0.9)" : "rgba(255,236,222,0.95)";
  ctx.fillRect(sx - w / 2, sy - 14, w, 17);
  p.labelBox = [sx - w / 2, sy - 14, w, 17]; // clickable: opens the building's popup
  ctx.fillStyle = p.open ? "#16324a" : "#c25e12";
  ctx.fillText(text, sx - w / 2 + 5, sy - 1);
}

window.Buildings = { STYLE, building, frontWalls, label, world: null };  // world: whose flags fly (viewer.js)
})();
