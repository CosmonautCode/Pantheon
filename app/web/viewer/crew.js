// The Mainland's people (doc 35, section 2c): four to a helicopter. They step out of it when it
// has landed, walk the paths to where the server says they are needed, work there, and walk back
// to board. Medics wear white with a red cross and carry a kit; firefighters wear yellow helmets
// and train a hose on the fire; soldiers wear helmets and webbing and carry M16s.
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
      w = { gx, gy, tx: gx, ty: gy, id: v.id, role: v.role, flight: v.flight, side: 1 };
      walkers.set(v.id, w);
    }
    w.place = v.place; w.home = !!flight && v.place === flight.place;
    if (!Heli.landed(v.flight, now)) continue;  // still in the air: nobody is out yet
    w.out = true;
    if (w.tx !== to[0] || w.ty !== to[1]) Paths.start(w, to[0], to[1], now);
  }
  for (const id of walkers.keys()) if (!alive.has(id)) walkers.delete(id);  // aboard
}

function body(ctx, sx, sy, z, step, trousers, jacket, boots) {
  ctx.fillStyle = trousers; ctx.fillRect(sx - 3 * z, sy - 7 * z + step, 2.4 * z, 6 * z); ctx.fillRect(sx + 0.8 * z, sy - 7 * z - step, 2.4 * z, 6 * z);
  ctx.fillStyle = boots; ctx.fillRect(sx - 3.3 * z, sy - 1.6 * z + step, 3 * z, 1.6 * z); ctx.fillRect(sx + 0.6 * z, sy - 1.6 * z - step, 3 * z, 1.6 * z);
  ctx.fillStyle = jacket; ctx.fillRect(sx - 4 * z, sy - 15.5 * z, 8 * z, 9 * z);
  ctx.fillStyle = "#e8b98a"; ctx.fillRect(sx - 2.6 * z, sy - 20.5 * z, 5.2 * z, 5.2 * z);
}

function soldier(ctx, w, sx, sy, z, step, now) {
  body(ctx, sx, sy, z, step, "#59634a", "#5f6b4c", "#2a251f");
  ctx.fillStyle = "#4a5539";  // camouflage: darker and lighter blotches
  for (const [x, y, l] of [[-3.4, -14.6, 2], [0.6, -12, 2.4], [-2.6, -9.2, 2], [-2.8, -5, 1.4], [1.2, -3.8, 1.6]]) ctx.fillRect(sx + x * z, sy + y * z, l * z, 1.3 * z);
  ctx.fillStyle = "#788463"; ctx.fillRect(sx - 1 * z, sy - 13.6 * z, 1.8 * z, 1.1 * z); ctx.fillRect(sx + 1.8 * z, sy - 8.6 * z, 1.6 * z, 1.1 * z);
  ctx.fillStyle = "#3c452f"; ctx.fillRect(sx - 3 * z, sy - 14.8 * z, 6 * z, 5.6 * z);  // the vest, with pouches
  ctx.fillStyle = "#525d40"; for (const x of [-2.6, -0.8, 1]) ctx.fillRect(sx + x * z, sy - 11.4 * z, 1.5 * z, 2 * z);
  ctx.fillStyle = "#2f3626"; ctx.fillRect(sx - 4 * z, sy - 7.6 * z, 8 * z, 1.1 * z);  // the belt
  ctx.fillStyle = "#4a5539";  // the helmet: a dome with a brim over the ears, and its chin strap
  ctx.beginPath(); ctx.arc(sx, sy - 19.6 * z, 3.9 * z, Math.PI, 0); ctx.closePath(); ctx.fill();
  ctx.fillRect(sx - 4.2 * z, sy - 19.9 * z, 8.4 * z, 1.5 * z);
  ctx.fillStyle = "#3a432d"; ctx.fillRect(sx - 4.2 * z, sy - 18.8 * z, 8.4 * z, 0.5 * z); ctx.fillRect(sx - 1.4 * z, sy - 23 * z, 1.8 * z, 1 * z);
  ctx.strokeStyle = "#2f3626"; ctx.lineWidth = Math.max(0.6, 0.45 * z);
  ctx.beginPath(); ctx.moveTo(sx - 2.5 * z, sy - 18.4 * z); ctx.lineTo(sx - 1.2 * z, sy - 15.4 * z); ctx.lineTo(sx + 1.2 * z, sy - 15.4 * z); ctx.lineTo(sx + 2.5 * z, sy - 18.4 * z); ctx.stroke();
  const firing = now < (w.fireUntil || 0), side = w.side;
  const angle = firing ? 0 : w.moving ? -0.75 : 0.42, hx = sx + side * (firing ? 1.5 : 0.5) * z, hy = sy - (firing ? 14.4 : 10.8) * z;
  Props.draw(ctx, "rifle", hx, hy, z, { angle, facing: side });
  ctx.fillStyle = "#5f6b4c";  // the arms that hold it
  ctx.save(); ctx.translate(hx, hy); ctx.scale(side, 1); ctx.rotate(angle);
  ctx.fillRect(-2.6 * z, -0.6 * z, 2.6 * z, 1.8 * z); ctx.fillRect(1.6 * z, -0.3 * z, 2.8 * z, 1.6 * z);
  ctx.fillStyle = "#e8b98a"; ctx.fillRect(-0.4 * z, -0.4 * z, 1.4 * z, 1.5 * z); ctx.fillRect(4.2 * z, -0.3 * z, 1.4 * z, 1.4 * z);
  ctx.restore();
  if (firing && Math.floor(now / 70) % 3 === 0) Props.flash(ctx, hx, hy, z, angle, side, 14);
}

function firefighter(ctx, w, sx, sy, z, step, now, p) {
  body(ctx, sx, sy, z, step, "#3a3226", "#b98b2f", "#1f1f1f");
  ctx.fillStyle = "#e6e94f"; ctx.fillRect(sx - 4 * z, sy - 12 * z, 8 * z, 1.1 * z); ctx.fillRect(sx - 4 * z, sy - 8.4 * z, 8 * z, 1.1 * z);  // bright bands
  ctx.fillStyle = "#9aa3ab"; ctx.fillRect(sx - w.side * 4.8 * z - 1.2 * z, sy - 15 * z, 2.4 * z, 7 * z);  // the air tank
  ctx.fillStyle = "#c8352a"; ctx.beginPath(); ctx.arc(sx, sy - 19.8 * z, 3.6 * z, Math.PI, 0); ctx.closePath(); ctx.fill();
  ctx.fillRect(sx - 4.8 * z, sy - 20.1 * z, 9.6 * z, 1.2 * z); ctx.fillStyle = "#e8c547"; ctx.fillRect(sx - 0.8 * z, sy - 22.6 * z, 1.6 * z, 2 * z);
  if (w.moving || w.home || !p?.fire) return;
  const [tx, ty] = S(p.x + p.w / 2, p.y + p.h * 0.6, 20), side = tx >= sx ? 1 : -1;  // the hose, on the fire
  w.side = side;
  const hx = sx + side * 4 * z, hy = sy - 11 * z;
  Props.draw(ctx, "nozzle", hx, hy, z, { angle: -0.5, facing: side });
  ctx.strokeStyle = "#8a2f25"; ctx.lineWidth = 1.5 * z;
  ctx.beginPath(); ctx.moveTo(hx - side * 4 * z, hy + 2 * z); ctx.quadraticCurveTo(sx - side * 7 * z, sy + 1 * z, sx - side * 13 * z, sy + 2 * z); ctx.stroke();
  const x0 = hx + side * 5 * z, y0 = hy - 3 * z, mx = (x0 + tx) / 2, my = Math.min(y0, ty) - 14 * z;
  for (let i = 0; i < 16; i++) {  // the water, in an arc of drops
    const t = (now / 520 + i / 16) % 1, u = 1 - t, jitter = Math.sin(i * 7 + now / 60) * 1.6 * z * t;
    ctx.fillStyle = `rgba(170,215,245,${0.85 - t * 0.35})`;
    ctx.beginPath(); ctx.arc(u * u * x0 + 2 * u * t * mx + t * t * tx + jitter, u * u * y0 + 2 * u * t * my + t * t * ty, (0.8 + t * 1.5) * z, 0, Math.PI * 2); ctx.fill();
  }
}

function medic(ctx, w, sx, sy, z, step, now) {
  const kneel = !w.moving && !w.home, y = sy + (kneel ? 2.5 * z : 0);
  body(ctx, sx, y, z, step, "#e9e9e4", "#f6f6f3", "#4a4a4a");
  ctx.fillStyle = "#d63a3a"; ctx.fillRect(sx - 0.8 * z, y - 14 * z, 1.6 * z, 5 * z); ctx.fillRect(sx - 2.5 * z, y - 12.3 * z, 5 * z, 1.6 * z);
  ctx.fillStyle = "#f6f6f3"; ctx.fillRect(sx - 3 * z, y - 22 * z, 6 * z, 2.4 * z); ctx.fillStyle = "#d63a3a"; ctx.fillRect(sx - 0.6 * z, y - 21.8 * z, 1.2 * z, 1.8 * z);
  Props.draw(ctx, "medkit", sx + w.side * 6 * z, kneel ? sy - 4 * z : y - 8 * z, z, { facing: w.side });
  if (!kneel) return;
  ctx.fillStyle = "#f6f6f3"; ctx.fillRect(sx + w.side * 3 * z, y - (11 - Math.sin(now / 220) * 1.5) * z, 2.4 * z * w.side, 5 * z);  // hands at work
  const t = (now / 1400 + w.id / 4) % 1;  // a small cross rises: care given
  ctx.fillStyle = `rgba(90,190,120,${1 - t})`;
  ctx.fillRect(sx - 0.7 * z, sy - (26 + t * 12) * z, 1.4 * z, 4 * z); ctx.fillRect(sx - 2 * z, sy - (24.7 + t * 12) * z, 4 * z, 1.4 * z);
}

const MODELS = { soldier, firefighter, medic };

// Every responder who is out of the helicopter, as [depth, draw] for the map's list. ``target``:
// the context, or a function giving it when drawn (the viewer's lights pass swaps it).
function items(target, places, now) {
  const found = [];
  for (const w of walkers.values()) {
    if (!w.out) continue;
    const [bx] = S(w.gx, w.gy, 0);
    Paths.step(w, now);
    const [ax] = S(w.gx, w.gy, 0);
    if (Math.abs(ax - bx) > 0.05) w.side = ax > bx ? 1 : -1;
    found.push([Iso.depth(w.gx, w.gy) + 0.3, () => {
      const ctx = typeof target === "function" ? target() : target;
      const z = Iso.Cam.zoom, [sx, sy] = S(w.gx, w.gy, Ground.height(w.gx, w.gy));
      ctx.fillStyle = "rgba(0,0,0,0.25)"; ctx.beginPath(); ctx.ellipse(sx, sy, 5 * z, 2.2 * z, 0, 0, Math.PI * 2); ctx.fill();
      MODELS[w.role]?.(ctx, w, sx, sy, z, w.moving ? Math.sin(now / 90) * 1.5 * z : 0, now, places[w.place]);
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
