// Things that stand on the island and things that move: trees, stalls, lamps (the boat: boat.js),
// villagers, speech bubbles, light and weather.
(() => {
"use strict";
const { poly, shade, hash } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);

function tree(ctx, x, y, now) {
  const z = Iso.Cam.zoom, r = hash(x, y), base = 6;
  const [sx, sy] = S(x + 0.5, y + 0.5, base);
  const sway = Math.sin(now / 900 + r * 9) * 0.8 * z;
  ctx.fillStyle = "rgba(0,0,0,0.18)";
  ctx.beginPath(); ctx.ellipse(sx, sy, 8 * z, 3.5 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#6b4a2b";
  ctx.fillRect(sx - 1.5 * z, sy - 10 * z, 3 * z, 10 * z);
  if (r > 0.55) {
    for (let i = 0; i < 3; i++) {
      const w = (9 - i * 2.5) * z, top = sy - (12 + i * 7) * z;
      poly(ctx, [[sx - w + sway, top + 8 * z], [sx + w + sway, top + 8 * z], [sx + sway, top - 6 * z]], shade("#2f6b3a", 0.9 + i * 0.1));
    }
    return;
  }
  ctx.fillStyle = "#3f7d35";
  ctx.beginPath(); ctx.arc(sx + sway, sy - 17 * z, 9 * z, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#5a9c44";
  ctx.beginPath(); ctx.arc(sx - 2.5 * z + sway, sy - 20 * z, 5.5 * z, 0, Math.PI * 2); ctx.fill();
}

function box(ctx, x0, y0, x1, y1, z0, z1, colour) {
  const c = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  const up = c.map(([x, y]) => S(x, y, z1)), dn = c.map(([x, y]) => S(x, y, z0));
  let low = 0;
  for (let i = 1; i < 4; i++) if (up[i][1] > up[low][1]) low = i;
  for (const o of [(low + 3) % 4, (low + 1) % 4]) {
    poly(ctx, [up[low], up[o], dn[o], dn[low]], shade(colour, up[o][0] < up[low][0] ? 0.82 : 0.66));
  }
  poly(ctx, up, colour);
}

function stall(ctx, x, y, i) {
  box(ctx, x + 0.15, y + 0.2, x + 0.85, y + 0.8, 6, 12, "#8a5a32");
  const colours = ["#d9483b", "#3b7dd9", "#e0b12f", "#3fae6a"];
  box(ctx, x, y + 0.05, x + 1, y + 0.95, 19, 20, colours[i % colours.length]);
  for (const [u, v] of [[0.05, 0.1], [0.95, 0.1], [0.05, 0.9], [0.95, 0.9]]) {
    const [a, b] = [S(x + u, y + v, 6), S(x + u, y + v, 19)];
    ctx.strokeStyle = "#5a3b22"; ctx.lineWidth = Iso.Cam.zoom;
    ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
  }
}

function lamp(ctx, x, y, night) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x + 0.2, y + 0.2, 6);
  ctx.fillStyle = "#333";
  ctx.fillRect(sx - 0.8 * z, sy - 16 * z, 1.6 * z, 16 * z);
  ctx.fillStyle = night ? "#ffe08a" : "#777";
  ctx.fillRect(sx - 2 * z, sy - 19 * z, 4 * z, 3.5 * z);
}

function glow(ctx, x, y, zTop, radius) {
  const z = Iso.Cam.zoom, [sx, sy] = S(x, y, zTop);
  const g = ctx.createRadialGradient(sx, sy, 0, sx, sy, radius * z);
  g.addColorStop(0, "rgba(255,214,120,0.45)");
  g.addColorStop(1, "rgba(255,214,120,0)");
  ctx.fillStyle = g;
  ctx.fillRect(sx - radius * z, sy - radius * z, radius * 2 * z, radius * 2 * z);
}

// A villager with their detailed figure (model_people.js, the user's designs of 2026-12-18): their
// own look (model_cast.js, made up for a new agent), facing the way they walk, legs and arms
// swinging, lying down asleep or dead, arms out as a zombie.
function lookOf(a) {
  const b = a.body;
  return Cast.look(b.slug, a.colour, b.role || "");
}
// The way a villager faces: the way they last walked on the map (not their place on screen, which
// the camera and the idle sway move), seen from the camera's present turn.
function faceOf(a) {
  if (a.moving && a._gx !== undefined) {
    const dx = a.gx - a._gx, dy = a.gy - a._gy;
    if (Math.hypot(dx, dy) > 0.01) a.heading = [dx, dy];
  }
  a._gx = a.gx; a._gy = a.gy;
  if (!a.heading) return "se";
  const [rx, ry] = Iso.rot(a.heading[0], a.heading[1]), [ox, oy] = Iso.rot(0, 0);
  const sx = (rx - ox) - (ry - oy), sy = (rx - ox) + (ry - oy);  // the walk's direction on screen
  return (sy >= 0 ? "s" : "n") + (sx >= 0 ? "e" : "w");
}
// Lying on the ground: the figure turned on its side (``grey``: a body, not yet buried).
function lying(ctx, L, sx, sy, z, grey) {
  ctx.save(); ctx.translate(sx, sy - 2 * z); ctx.rotate(-Math.PI / 2);
  if (grey) ctx.globalAlpha = 0.85;
  People.draw(ctx, grey ? { ...L, top: "#4f4f58", legs: "#3a3a40", skin: "#b8b4ac", coat: null, jacket: "#4f4f58" } : L, 0, 0, z, { noShadow: true });
  ctx.restore();
}

const SIZE = 0.8;  // villagers at 80% of their designed size (the user's choice of 2026-12-18)

function villager(ctx, a, now) {
  const zoom = Iso.Cam.zoom, z = zoom * SIZE, b = a.body;
  if (b.status === "dead" && b.buried_round != null) return null; // buried: a headstone shows it
  let [sx, sy] = S(a.gx, a.gy, Ground.height(a.gx, a.gy));
  if (a.shutIn && !a.moving && b.status !== "dead") return [sx, sy - 24 * z];  // doc 35: behind the boards, out of sight
  if (Homes.inside(a)) return [sx, sy - 24 * z];  // asleep inside the house (homes.js)
  const L = lookOf(a);
  ctx.fillStyle = "rgba(0,0,0,0.25)";
  ctx.beginPath(); ctx.ellipse(sx, sy, 5 * z, 2.2 * z, 0, 0, Math.PI * 2); ctx.fill();
  if (a.acting || a.selected) {
    ctx.strokeStyle = a.selected ? "#ffffff" : "#2b8fd6"; ctx.lineWidth = 1.5 * z;
    ctx.beginPath(); ctx.ellipse(sx, sy, 8 * z, 3.5 * z, 0, 0, Math.PI * 2); ctx.stroke();
  }
  if (b.status === "dead") { lying(ctx, L, sx, sy, z, true); return [sx, sy - 6 * z]; }  // where they fell, until buried
  // Lie down only on arrival: the status changes when the walk home starts, not when it ends.
  if ((b.status === "asleep" || b.status === "unconscious") && !a.moving) {
    lying(ctx, L, sx, sy, z, false);
    ctx.fillStyle = "#16324a"; ctx.font = `${Math.round(10 * zoom)}px Segoe UI, sans-serif`;
    ctx.fillText(b.status === "asleep" ? "z" : "x", sx + 4 * z, sy - 8 * z - ((now / 400) % 4) * z);
    return [sx, sy - 6 * z];
  }
  const pose = Poses.idle(a, now);  // doc 34: breathing, a head turn, a short wander
  if (!a.moving) { sx += pose.dx * 14 * z; sy += pose.dz * 7 * z - pose.dy * z; }
  const facing = faceOf(a), walk = a.moving ? (now / 420) % 1 : null;
  const zombie = b.status === "zombie", infected = !!a.infected;
  const look = zombie ? { ...L, skin: "#8fa88a", blush: false } : infected ? { ...L, skin: "#d8c9a0", blush: false } : L;  // doc 35
  const flip = facing[1] === "w", busy = zombie ? { near: true, far: true } : Poses.uses(a, now);
  People.draw(ctx, look, sx, sy, z, { facing, walk, free: busy });
  ctx.save();
  if (flip) { ctx.translate(sx, 0); ctx.scale(-1, 1); ctx.translate(-sx, 0); }  // the poses face the same way
  if (zombie) {  // arms out in front, and a bite mark
    People.reach(ctx, look, sx, sy, z, 10, -14); People.reach(ctx, look, sx, sy, z, -6, -12.5);
    ctx.fillStyle = "#9b2b2b"; ctx.fillRect(sx - 3 * z, sy - 13 * z, 2 * z, 2 * z);
    ctx.restore();
    return [sx, sy - 27 * z];
  }
  Poses.draw(ctx, a, sx, sy, z, now, look);
  ctx.restore();
  if (a.working) {  // doc 34: at work in a block, with the hours left
    ctx.fillStyle = "#f3d98b"; ctx.font = `${Math.round(9 * zoom)}px Segoe UI, sans-serif`;
    ctx.fillText(`\u2692 ${a.working}h`, sx + 5 * z, sy - 26 * z);
  }
  if (a.panic) {  // doc 35: a zombie is here
    ctx.fillStyle = "#e03b2f"; const up = Math.abs(Math.sin(now / 140)) * 2;
    ctx.fillRect(sx - 0.9 * z, sy - (34 + up) * z, 1.8 * z, 5 * z); ctx.fillRect(sx - 0.9 * z, sy - (28 + up) * z, 1.8 * z, 1.8 * z);
  }
  if (b.status === "detained") {
    ctx.fillStyle = "#888";
    for (let i = -6; i <= 6; i += 3) ctx.fillRect(sx + i * z, sy - 26 * z, z, 26 * z);
  }
  return [sx, sy - 27 * z];
}

function overseer(ctx, o, now) {
  const z = Iso.Cam.zoom, [sx, sy] = S(o.gx, o.gy, 6);
  const pulse = 0.5 + Math.sin(now / 300) * 0.25;
  ctx.fillStyle = `rgba(124,200,255,${pulse * 0.35})`;
  ctx.beginPath(); ctx.ellipse(sx, sy - 12 * z, 11 * z, 18 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#16324a"; ctx.fillRect(sx - 4 * z, sy - 16 * z, 8 * z, 16 * z);
  ctx.fillStyle = "#7cc8ff"; ctx.fillRect(sx - 3 * z, sy - 22 * z, 6 * z, 6 * z);
  return [sx, sy - 26 * z];
}

function bubble(ctx, anchor, text) {
  ctx.font = "12px Segoe UI, sans-serif";
  const words = String(text).split(" "), lines = [];
  let line = "";
  for (const w of words) {
    if ((line + " " + w).length > 30) { lines.push(line); line = w; } else line = line ? `${line} ${w}` : w;
  }
  lines.push(line);
  const shown = lines.slice(0, 4), width = Math.max(...shown.map((l) => ctx.measureText(l).width)) + 12;
  const h = shown.length * 14 + 8, x = anchor[0] - width / 2, y = anchor[1] - h - 8;
  ctx.fillStyle = "rgba(252,250,240,0.96)";
  ctx.beginPath(); ctx.roundRect(x, y, width, h, 6); ctx.fill();
  poly(ctx, [[anchor[0] - 4, y + h], [anchor[0] + 4, y + h], [anchor[0], y + h + 7]], "rgba(252,250,240,0.96)");
  ctx.fillStyle = "#1d2b22";
  shown.forEach((l, i) => ctx.fillText(l, x + 6, y + 16 + i * 14));
}

function nameTag(ctx, anchor, text, colour) {
  ctx.font = "11px Segoe UI, sans-serif";
  const w = ctx.measureText(text).width + 8;
  ctx.fillStyle = "rgba(255,255,255,0.92)";
  ctx.fillRect(anchor[0] - w / 2, anchor[1] - 16, w, 14);
  ctx.fillStyle = colour;
  ctx.fillRect(anchor[0] - w / 2, anchor[1] - 16, 3, 14);
  ctx.fillStyle = "#16324a";
  ctx.fillText(text, anchor[0] - w / 2 + 6, anchor[1] - 5);
}

function sky(ctx, world, vw, vh, now) {
  const hour = world.hour ?? 12;
  let tint = null;
  if (world.night) tint = "rgba(8,18,40,0.55)";
  else if (hour <= 7) tint = "rgba(255,170,90,0.14)";
  else if (hour >= 19) tint = "rgba(255,120,70,0.16)";
  if (world.weather === "storm") tint = world.night ? "rgba(5,10,25,0.65)" : "rgba(30,40,60,0.35)";
  if (world.weather === "cloudy") ctx.fillStyle = "rgba(120,130,140,0.12)", ctx.fillRect(0, 0, vw, vh);
  if (tint) { ctx.fillStyle = tint; ctx.fillRect(0, 0, vw, vh); }
  if (world.weather === "rain" || world.weather === "storm") {
    ctx.strokeStyle = "rgba(200,215,255,0.35)"; ctx.lineWidth = 1;
    for (let i = 0; i < 220; i++) {
      const x = (hash(i, 1) * vw + now / 6) % vw, y = (hash(i, 2) * vh + now / 2.5) % vh;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 3, y + 9); ctx.stroke();
    }
    if (world.weather === "storm" && (now / 100) % 97 < 1.2) {
      ctx.fillStyle = "rgba(255,255,255,0.35)"; ctx.fillRect(0, 0, vw, vh);
    }
  }
  if (world.weather === "fog") { ctx.fillStyle = "rgba(225,232,238,0.45)"; ctx.fillRect(0, 0, vw, vh); }
  if (world.weather === "heatwave") { ctx.fillStyle = "rgba(255,180,60,0.1)"; ctx.fillRect(0, 0, vw, vh); }
}

window.Life = { SIZE, tree, stall, box, lamp, glow, villager, overseer, bubble, nameTag, sky, faceOf };
})();
