// The Helipad and the Mainland's helicopters (doc 35, section 2c). The server lists the flights
// on the island (world.flights). A new one flies in from the sea and lands; it waits, rotor still,
// while its crew works (crew.js); when the server takes it off the list its crew is aboard, and
// it spins up and flies away.
(() => {
"use strict";
const { poly } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const IN = 7, SPIN = 1.5, OUT = 7;  // seconds: the flight in, spinning up, the flight out
let fleet = null;  // flight id: {flight, came, left, n, dir}; null until the first snapshot
function pad(ctx, p, night, now) {
  const [x0, y0, x1, y1] = [p.x + 0.3, p.y + 0.3, p.x + p.w - 0.3, p.y + p.h - 0.3];
  poly(ctx, [S(x0, y0, 6.1), S(x1, y0, 6.1), S(x1, y1, 6.1), S(x0, y1, 6.1)], "#9a9a94");
  const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2], w = 0.35, h = 1;
  ctx.fillStyle = "#f2f2ee";
  for (const [a, b, c, d] of [[cx - 0.8, cy - h, cx - 0.8 + w, cy + h], [cx + 0.8 - w, cy - h, cx + 0.8, cy + h], [cx - 0.8, cy - 0.15, cx + 0.8, cy + 0.15]]) {
    poly(ctx, [S(a, b, 6.15), S(c, b, 6.15), S(c, d, 6.15), S(a, d, 6.15)], "#f2f2ee");
  }
  if (night) {
    ctx.fillStyle = Math.floor(now / 600) % 2 ? "#ffd36b" : "#8cd96b";
    for (const [x, y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) { const [sx, sy] = S(x, y, 6.2); ctx.fillRect(sx - 1.5, sy - 1.5, 3, 3); }
  }
  const [wx, wy] = S(x1 + 0.2, y0, 6), wave = Math.sin(now / 300) * 2 * Iso.Cam.zoom;  // the windsock
  ctx.strokeStyle = "#555"; ctx.beginPath(); ctx.moveTo(wx, wy); ctx.lineTo(wx, wy - 16 * Iso.Cam.zoom); ctx.stroke();
  poly(ctx, [[wx, wy - 16 * Iso.Cam.zoom], [wx + 10 * Iso.Cam.zoom, wy - 14 * Iso.Cam.zoom + wave], [wx, wy - 12 * Iso.Cam.zoom]], "#f08a24");
}

// The helicopter (model_heli.js; the user's design of 2026-12-19) where ``sky`` says: it faces
// the way it flies across the ground, and keeps that heading while it stands. (sx, sy) are
// unused: the model places itself in the world.
function body(ctx, sx, sy, now, sky) {
  const [gx, gy, height, dx, dy] = sky, len = Math.hypot(dx, dy);
  const dir = len > 0.001 ? [dx / len, dy / len] : sky.craft?.dir || [1, 0];
  if (sky.craft) sky.craft.dir = dir;
  const h = HeliModel.heli(gx, gy, height + 1.2, dir, sky.kind, { now, rotor: sky.rotor ?? 1 });
  h.first.forEach(([, f]) => f(ctx));
  Eng.scene(h.items, ctx);
  h.last[1](ctx);
}

// Follow the server's list: new flights fly in, flights gone from it fly off.
function update(flights, now) {
  const first = fleet === null;
  fleet ||= new Map();
  for (const f of flights || []) {
    const craft = fleet.get(f.id);
    if (craft) { craft.flight = f; continue; }
    const taken = new Set([...fleet.values()].filter((c) => c.flight.place === f.place).map((c) => c.n));
    let n = 0;
    while (taken.has(n)) n++;
    fleet.set(f.id, { flight: f, came: first ? -1e9 : now, left: null, n, dir: null });  // there before this page opened: on the ground
  }
  for (const [id, craft] of fleet) {
    if (!(flights || []).some((f) => f.id === id) && craft.left === null) craft.left = now;
    if (craft.left !== null && now - craft.left > (SPIN + OUT) * 1000) fleet.delete(id);
  }
}

const offset = (id) => (fleet?.get(id)?.n || 0) * 5;  // a second helicopter stands beside the first
const landed = (id, now) => { const c = fleet?.get(id); return !c || now - c.came > IN * 1000; };

// Every helicopter to draw now, as [gx, gy, height, dx, dy] (dx, dy: its way across the ground
// this moment; 0 when it stands), with .kind, .rotor (0 still, 1 spinning) and .flying.
function craft(places, now) {
  const found = [];
  for (const c of fleet?.values() || []) {
    const p = places[c.flight.place];
    if (!p) continue;
    const px = p.x + p.w / 2 + offset(c.flight.id), py = p.y + p.h / 2 - 0.4;
    const at = (ms) => {
      const s = (ms - c.came) / 1000;
      if (c.left !== null) {
        const k = Math.max(0, (ms - c.left) / 1000 - SPIN) / OUT;
        return [px - 34 * k * k, py - 22 * k * k, 8 + 70 * Math.min(1, k * 1.2)];
      }
      if (s >= IN) return [px, py, 8];
      const k = (1 - s / IN) ** 1.6;
      return [px + 30 * k, py - 30 * k, 70 * k + 8];
    };
    const [x, y, h] = at(now), [x2, y2] = at(now + 50);
    const one = [x, y, h, x2 - x, y2 - y], since = (now - c.came) / 1000;
    one.kind = c.flight.kind; one.craft = c;
    one.rotor = c.left !== null || since < IN ? 1 : Math.max(0, 1 - (since - IN) / 3);
    one.flying = c.left !== null || since < IN;
    found.push(one);
  }
  return found;
}
// The food crate (the user's design of 2026-12-19): slatted, on a pallet, strapped, with a white
// cross, until it is empty.
function crate(ctx, c, places) {
  const p = c && c.left > 0 ? places[c.place] : null, E = Eng;
  if (!p) return;
  const x = p.x + p.w / 2, y = p.y + p.h / 2;
  const x0 = x - 0.5, y0 = y - 0.4, x1 = x + 0.5, y1 = y + 0.4, H = 13;
  const face = (g, f, w) => {
    for (let v = 2.6; v < H; v += 2.6) E.line(g, f, 0, v, w, v, "#6e4e2c", 0.45);
    for (const u of [0, w - 0.08]) E.rect(g, f, u, 0, u + 0.08, H, "#7a5630");
    for (const u of [w * 0.22, w * 0.78]) E.rect(g, f, u - 0.02, 0, u + 0.02, H, "#2f6fb3");
    E.rect(g, f, w / 2 - 0.17, 3.4, w / 2 + 0.17, 9.8, "#2f6fb3"); E.rect(g, f, w / 2 - 0.035, 4.3, w / 2 + 0.035, 8.9, "#f4f4f2"); E.rect(g, f, w / 2 - 0.11, 5.9, w / 2 + 0.11, 7.3, "#f4f4f2");
  };
  E.drawFaces(ctx, E.box(x0 - 0.06, y0 - 0.06, 6, x1 + 0.06, y1 + 0.06, 8, "#8a6a42"));
  E.drawFaces(ctx, E.box(x0, y0, 8, x1, y1, 8 + H, "#a87e4a", { s: face, n: face, e: face, w: face, topColour: "#bb9058", top: (g, f) => { for (const u of [0.22, 0.78]) E.rect(g, f, u - 0.02, 0, u + 0.02, 0.8, "#2f6fb3"); } }));
}

window.Heli = { pad, body, update, offset, landed, craft, crate };
})();
