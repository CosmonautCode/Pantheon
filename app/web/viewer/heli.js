// The Helipad and the Mainland's helicopters (doc 35, section 2c). The server lists the flights
// on the island (world.flights). A new one flies in from the sea and lands; it waits, rotor still,
// while its crew works (crew.js); when the server takes it off the list its crew is aboard, and
// it spins up and flies away.
(() => {
"use strict";
const { poly } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const IN = 7, SPIN = 1.5, OUT = 7;  // seconds: the flight in, spinning up, the flight out
let fleet = null;  // flight id: {flight, came, left, n, facing}; null until the first snapshot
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

// The helicopter (an Airbus H125-style light helicopter) at screen point (sx, sy), from
// ``where``: it faces the way it flies.
function body(ctx, sx, sy, now, sky) {
  // The H125 seen from the side, in its own frame: nose to the right (+x), facing turns it.
  const z = Iso.Cam.zoom, k = KIND_LOOK[sky.kind] || KIND_LOOK.food, rotor = sky.rotor ?? 1;
  const [gx, gy, height, dx, dy] = sky, moving = Math.hypot(dx, dy) > 0.001;
  const [ax] = S(gx, gy, height), [bx] = S(gx + dx, gy + dy, height);
  const facing = !moving ? sky.facing || 1 : bx >= ax ? 1 : -1;
  if (sky.craft) sky.craft.facing = facing;  // kept while it sits on the pad
  const [shx, shy] = S(gx, gy, 6);  // its shadow on the ground, smaller the higher it flies
  const shade = Math.max(0.15, 1 - (height - 8) / 90);
  ctx.fillStyle = `rgba(0,0,0,${0.22 * shade})`;
  ctx.beginPath(); ctx.ellipse(shx, shy, 22 * z * shade, 6 * z * shade, 0, 0, Math.PI * 2); ctx.fill();
  ctx.save();
  ctx.translate(sx, sy);
  ctx.scale(facing * z, z);
  ctx.rotate(moving ? 0.12 : 0);  // the nose dips in forward flight
  const fill = (c, draw) => { ctx.fillStyle = c; ctx.beginPath(); draw(); ctx.fill(); };
  ctx.strokeStyle = "#3a3f45"; ctx.lineWidth = 1.2;  // the skids and their cross tubes
  ctx.beginPath(); ctx.moveTo(-12, 9); ctx.lineTo(12, 9); ctx.quadraticCurveTo(15, 9, 15, 7);
  ctx.moveTo(-7, 9); ctx.lineTo(-6, 4); ctx.moveTo(6, 9); ctx.lineTo(5, 4); ctx.stroke();
  fill(k.body, () => {  // the tail boom, tapering to the fin
    ctx.moveTo(-8, -1); ctx.lineTo(-34, -3); ctx.lineTo(-34, 0); ctx.lineTo(-8, 3); ctx.closePath();
  });
  fill(k.trim, () => { ctx.moveTo(-31, -3); ctx.lineTo(-36, -12); ctx.lineTo(-39, -12); ctx.lineTo(-36, 0); ctx.closePath(); });  // the fin
  fill(k.trim, () => ctx.rect(-27, -1, 6, 1.6));  // the small horizontal stabiliser
  fill("rgba(60,60,60,0.35)", () => ctx.ellipse(-36, -4, 1.2, 5, 0, 0, Math.PI * 2));  // tail rotor blur
  fill(k.body, () => {  // the cabin: deep, rounded, high at the back
    ctx.moveTo(-10, -6); ctx.quadraticCurveTo(-4, -10, 6, -9); ctx.quadraticCurveTo(15, -8, 16, 0);
    ctx.quadraticCurveTo(15, 5, 8, 5); ctx.lineTo(-8, 5); ctx.quadraticCurveTo(-12, 2, -10, -6); ctx.closePath();
  });
  fill(k.trim, () => ctx.rect(-9, 1, 22, 2));  // the livery stripe
  fill("#9fd0ee", () => {  // the big glass nose and the side windows
    ctx.moveTo(4, -8.5); ctx.quadraticCurveTo(14, -8, 15.5, -1); ctx.lineTo(8, -1); ctx.lineTo(5, -8); ctx.closePath();
  });
  fill("#86b8d6", () => ctx.rect(-5, -7, 8, 5));
  fill(k.body, () => { ctx.moveTo(-8, -9); ctx.quadraticCurveTo(-3, -13, 4, -11); ctx.lineTo(4, -9); ctx.lineTo(-8, -8); ctx.closePath(); });  // the engine cowling
  ctx.strokeStyle = "#3a3f45"; ctx.lineWidth = 1.4;  // the rotor mast
  ctx.beginPath(); ctx.moveTo(-1, -12); ctx.lineTo(-1, -15); ctx.stroke();
  ctx.restore();
  // The main rotor, drawn flat (not mirrored or tilted): a disc blur and two sweeping blades.
  const [mx, my] = [sx - facing * z, sy - 15 * z];
  ctx.fillStyle = `rgba(70,70,70,${0.16 * rotor})`;
  ctx.beginPath(); ctx.ellipse(mx, my, 30 * z, 5 * z, 0, 0, Math.PI * 2); ctx.fill();
  const spin = rotor > 0 ? (now / 35) % (Math.PI * 2) : 0.4;  // still while it waits on the ground
  ctx.strokeStyle = "rgba(40,40,40,0.8)"; ctx.lineWidth = Math.max(1, 1.3 * z);
  for (const a of [spin, spin + Math.PI * (2 / 3), spin + Math.PI * (4 / 3)]) {
    ctx.beginPath(); ctx.moveTo(mx, my); ctx.lineTo(mx + Math.cos(a) * 30 * z, my + Math.sin(a) * 5 * z); ctx.stroke();
  }
}
// Liveries by what it carries.
const KIND_LOOK = {
  firefighters: { body: "#c8352a", trim: "#f2f2ee" },
  medics: { body: "#f2f2ee", trim: "#d63a3a" },
  soldiers: { body: "#56613f", trim: "#3a4230" },
  food: { body: "#2f6fb3", trim: "#f2f2ee" },
};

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
    fleet.set(f.id, { flight: f, came: first ? -1e9 : now, left: null, n, facing: -1 });  // there before this page opened: on the ground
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
    one.kind = c.flight.kind; one.craft = c; one.facing = c.facing;
    one.rotor = c.left !== null || since < IN ? 1 : Math.max(0, 1 - (since - IN) / 3);
    one.flying = c.left !== null || since < IN;
    found.push(one);
  }
  return found;
}
function crate(ctx, c, places) {
  const p = c && c.left > 0 ? places[c.place] : null;
  if (!p) return;
  const [sx, sy] = S(p.x + p.w / 2, p.y + p.h / 2, 6), z = Iso.Cam.zoom;
  ctx.fillStyle = "#8a6a3a"; ctx.fillRect(sx - 8 * z, sy - 9 * z, 16 * z, 9 * z);
  ctx.fillStyle = "#e8e2d0"; ctx.fillRect(sx - 6 * z, sy - 7 * z, 12 * z, 2 * z);
}

// The banner in the top right of the map: aid on its way (a governor's call: its ETA, or
// grounded by a storm), and what each helicopter and its crew are doing now.
const NAMES = { medics: "Medics", firefighters: "Firefighters", food: "Food aid", soldiers: "Soldiers" };
function banner(el, world, places, now) {
  if (!el) return;
  const lines = (world.aid_inbound || []).map((c) => {
    const eta = Math.max(0, c.due - world.round);
    return `${NAMES[c.kind] || c.kind} inbound by helicopter: ${c.grounded ? "grounded by the storm, waiting" : `ETA ${eta ? `${eta} h` : "this hour"}`}`;
  });
  for (const c of fleet?.values() || []) {
    const f = c.flight, who = NAMES[f.kind] || "Aid", eta = Math.ceil(IN - (now - c.came) / 1000);
    const at = [...new Set((world.visitors || []).filter((v) => v.flight === f.id && v.place !== f.place).map((v) => places[v.place]?.name.replace(/^the /, "") || v.place))];
    if (c.left !== null) lines.push(`${who}: the helicopter is flying home`);
    else if (eta > 0) lines.push(`${who} inbound: landing in ${eta} s`);
    else if (f.phase === "boarding") lines.push(`${who}: returning to the helicopter`);
    else lines.push(`${who}: ${at.length ? `at ${at.join(", ")}` : "landed"}`);
  }
  const html = lines.map((l) => `<div>${l}</div>`).join("");
  if (el.innerHTML !== html) el.innerHTML = html;
  el.classList.toggle("hidden", !lines.length);
}

window.Heli = { pad, body, update, offset, landed, craft, crate, banner };
})();
