// The Mainland's people (doc 35, section 2c): four to a helicopter. They step out of it when it
// has landed, walk the paths to where the server says they are needed, work there, and walk back
// to board. How they look: model_responders.js.
(() => {
"use strict";
const S = (x, y, z) => Iso.screen(x, y, z);
const walkers = new Map();  // visitor id: {gx, gy, place, role, ...} (a walker for Paths)

// Where number ``n`` of four stands: by the helicopter, in an arc at a job, or on guard.
function spot(v, n, flight, places) {
  const p = places[v.place];
  if (!p) return null;
  if (flight && v.place === flight.place) return [p.x + p.w / 2 - 1.8 + Heli.offset(flight.id) + n * 1.2, p.y + p.h - 0.4];
  if (v.role === "soldier" && !p.indoor) return [p.x + p.w / 2 + (n - 1.5) * 1.1, p.y + p.h - 0.5];
  return [p.door[0] + 0.5 + (n - 1.5) * 1.3, p.door[1] + (v.role === "firefighter" ? 2.4 : 1.5) + (n % 2) * 0.35];
}

// Bring the walkers in line with the server's list. ``now``: the frame's time.
function update(world, places, now) {
  const alive = new Set();
  for (const v of world.visitors || []) {
    const flight = (world.flights || []).find((f) => f.id === v.flight), n = (v.id - 1) % 4;
    const to = spot(v, n, flight, places);
    if (!to) continue;
    alive.add(v.id);
    let w = walkers.get(v.id);
    if (!w) {
      const pad = flight && spot({ ...v, place: flight.place }, n, flight, places);
      const [gx, gy] = pad || to;
      w = { gx, gy, tx: gx, ty: gy, id: v.id, role: v.role, flight: v.flight };
      walkers.set(v.id, w);
    }
    w.place = v.place; w.home = !!flight && v.place === flight.place;
    if (!Heli.landed(v.flight, now)) continue;  // still in the air: nobody is out yet
    w.out = true;
    if (w.tx !== to[0] || w.ty !== to[1]) Paths.start(w, to[0], to[1], now);
  }
  for (const id of walkers.keys()) if (!alive.has(id)) walkers.delete(id);  // aboard
}

// Where a responder at work looks: at the middle of the place they came for.
function faceJob(w, p) {
  if (p && !w.moving && !w.home && w.role !== "soldier") w.heading = [p.x + p.w / 2 - w.gx, p.y + p.h / 2 - w.gy];
}
// One responder at screen point (sx, sy), at the villagers' size.
function person(ctx, w, sx, sy, now, p) {
  const z = Iso.Cam.zoom * Life.SIZE, busy = !w.moving && !w.home, facing = Life.faceOf(w);
  const work = busy && (w.role === "medic" || (w.role === "firefighter" && !!p?.fire));
  Responders.draw(ctx, w.role, sx, sy, z, { facing, walk: w.moving ? (now / 420) % 1 : null, work, firing: now < (w.fireUntil || 0), id: w.id, now });
  if (!work) return;
  if (w.role === "firefighter") {  // the water, from the nozzle to the burning wall nearest them
    const tx = Math.max(p.x + 0.4, Math.min(p.x + p.w - 0.4, w.gx)), ty = Math.max(p.y + 0.4, Math.min(p.y + p.h - 0.4, w.gy));
    return Responders.stream(ctx, sx + (facing[1] === "w" ? -10.8 : 10.8) * z, sy - 13.2 * z, ...S(tx, ty, 18), z, now + w.id * 90);
  }
  const t = (now / 1400 + w.id / 4) % 1;  // a small cross rises: care given
  ctx.fillStyle = `rgba(90,190,120,${1 - t})`;
  ctx.fillRect(sx - 0.7 * z, sy - (28 + t * 12) * z, 1.4 * z, 4 * z); ctx.fillRect(sx - 2 * z, sy - (26.7 + t * 12) * z, 4 * z, 1.4 * z);
}

// Every responder who is out of the helicopter, as [depth, draw] for the map's list. ``target``:
// the context, or a function giving it when drawn (the viewer's lights pass swaps it).
function items(target, places, now) {
  const found = [];
  for (const w of walkers.values()) {
    if (!w.out) continue;
    Paths.step(w, now);
    faceJob(w, places[w.place]);
    found.push([Iso.depth(w.gx, w.gy) + 0.3, () => {
      const [sx, sy] = S(w.gx, w.gy, Ground.height(w.gx, w.gy));
      person(typeof target === "function" ? target() : target, w, sx, sy, now, places[w.place]);
    }]);
  }
  return found;
}

// Soldiers at ``place`` open fire for a moment (a shot event).
function fire(place, now) {
  for (const w of walkers.values()) if (w.role === "soldier" && w.place === place) w.fireUntil = now + 1400;
}

window.Crew = { update, items, fire, walkers };
})();
