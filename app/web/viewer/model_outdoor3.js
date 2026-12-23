// The open places, part 3: the Farm and the Graveyard.
(() => {
"use strict";
const E = Eng, K = Kit, { S, flat, mark, ring, drum, tree, lamp, gap, BASE } = OutdoorKit;

// The four sides of a place, each [x0, y0, x1, y1, side], for a fence or railings round it.
const sides = (P) => [[P.x, P.y, P.x + P.w, P.y, "n"], [P.x, P.y, P.x, P.y + P.h, "w"], [P.x + P.w, P.y, P.x + P.w, P.y + P.h, "e"], [P.x, P.y + P.h, P.x + P.w, P.y + P.h, "s"]];
const along = (x0, y0, x1, y1, t) => [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t];
// A post-and-rail fence from (x0, y0) to (x1, y1), with a gap [g0, g1] along it (0..1).
function fence(x0, y0, x1, y1, g, colour = "#8a6a44") {
  const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0) / 0.5)), open = (t) => g && t > g[0] && t < g[1];
  return mark(K.prop(Math.min(x0, x1) - 0.04, Math.min(y0, y1) - 0.04, Math.max(x0, x1) + 0.04, Math.max(y0, y1) + 0.04, (ctx) => {
    ctx.strokeStyle = E.shade(colour, 0.9); ctx.lineWidth = 1.1 * Iso.Cam.zoom; ctx.beginPath();
    for (const h of [3.4, 6.4]) for (let k = 0; k < n; k++) {
      if (open((k + 0.5) / n)) continue;
      ctx.moveTo(...S(...along(x0, y0, x1, y1, k / n), BASE + h)); ctx.lineTo(...S(...along(x0, y0, x1, y1, (k + 1) / n), BASE + h));
    }
    ctx.stroke();
    for (let k = 0; k <= n; k++) {
      if (g && k / n > g[0] + 0.01 && k / n < g[1] - 0.01) continue;
      const [x, y] = along(x0, y0, x1, y1, k / n);
      E.drawFaces(ctx, E.box(x - 0.035, y - 0.035, BASE, x + 0.035, y + 0.035, BASE + 8, colour));
    }
  }), 10);
}

// ---- The Farm: wheat, cabbages and carrots in rows, a tool shed, hay bales, a scarecrow, a
// trough, and a fence with a gap at the door. A big farm has a fenced paddock with the shed in its
// corner, where the animals graze (creatures.js): on the east side of a wide farm, along the south
// side of a tall one. A small farm keeps the shed in a strip on its east side.
function layout(P) {
  const shed = P.w >= 7 && P.h >= 2;
  if (P.w >= 12 && P.h >= 4) {
    const pen = { x0: P.x + P.w - 4, y0: P.y, x1: P.x + P.w, y1: P.y + P.h, side: "e" };
    return { pen, cropW: pen.x0 - P.x - 0.4, cropH: P.h, shed: { x0: P.x + P.w - 1.3, y0: P.y + 0.3, y1: P.y + 1.5 } };
  }
  if (P.h >= 7 && P.w >= 6) {
    const pen = { x0: P.x, y0: P.y + P.h - 3, x1: P.x + P.w, y1: P.y + P.h, side: "s" };
    return { pen, cropW: P.w - 0.4, cropH: P.h - 3, shed: { x0: P.x + P.w - 1.3, y0: pen.y0 + 0.3, y1: pen.y0 + 1.5 } };
  }
  return { pen: null, cropW: P.w - (shed ? 1.6 : 0) - 0.4, cropH: P.h,
    shed: shed ? { x0: P.x + P.w - 1.3, y0: P.y + 0.3, y1: Math.min(P.y + 1.5, P.y + P.h - 0.3) } : null };
}
// Where the herd may wander: the paddock clear of the shed and the bales, or the shed's strip.
function yard(P) {
  const { pen, shed } = layout(P);
  if (pen && pen.side === "e") return { x0: pen.x0 + 0.4, x1: pen.x1 - 0.4, y0: shed.y1 + 0.8, y1: pen.y1 - 0.4 };
  if (pen) return { x0: pen.x0 + 0.4, x1: shed.x0 - 1.2, y0: pen.y0 + 0.4, y1: pen.y1 - 0.4 };
  if (shed) return { x0: P.x + P.w - 1.45, x1: P.x + P.w - 0.3, y0: P.y + 0.35, y1: P.y + P.h - 0.35 };
  return { x0: P.x + 0.5, x1: P.x + P.w - 0.5, y0: P.y + P.h - 0.6, y1: P.y + P.h - 0.35 };
}
function farm(P) {
  const { pen, cropW, cropH, shed } = layout(P), a = P.x + 0.2;
  const plots = [[a, a + cropW * 0.45, "wheat"], [a + cropW * 0.45 + 0.1, a + cropW * 0.72, "cabbage"], [a + cropW * 0.72 + 0.1, a + cropW, "carrot"]];
  const ground = (ctx) => {
    flat(ctx, P.x, P.y, P.x + P.w, P.y + P.h, BASE, "#7a9a4a");
    const zm = Iso.Cam.zoom;
    for (const [x0, x1, kind] of plots) {
      flat(ctx, x0, P.y + 0.2, x1, P.y + cropH - 0.2, BASE, kind === "wheat" ? "#b89a4a" : "#6e5236");
      for (let v = 0.35; v < cropH - 0.25; v += 0.4) {
        flat(ctx, x0, P.y + v - 0.06, x1, P.y + v + 0.06, BASE, kind === "wheat" ? "#a88a3e" : "#5a4028");
        for (let x = x0 + 0.12; x < x1 - 0.05; x += kind === "wheat" ? 0.1 : 0.3) {
          const [sx, sy] = S(x + E.hash(x, v) * 0.04, P.y + v + 0.12, BASE);
          if (kind === "wheat") {
            ctx.strokeStyle = E.shade("#e0c060", 0.85 + E.hash(x * 3, v) * 0.3); ctx.lineWidth = 0.8 * zm;
            ctx.beginPath(); ctx.moveTo(sx, sy); ctx.lineTo(sx + 0.6 * zm, sy - 5 * zm); ctx.moveTo(sx - 1.6 * zm, sy); ctx.lineTo(sx - 1.4 * zm, sy - 4.5 * zm); ctx.stroke();
            ctx.fillStyle = "#e8cc6a"; ctx.beginPath(); ctx.ellipse(sx + 0.6 * zm, sy - 5.6 * zm, 0.7 * zm, 1.4 * zm, 0.2, 0, 7); ctx.fill();
          } else if (kind === "cabbage") {
            ctx.fillStyle = "#3f7a35"; ctx.beginPath(); ctx.arc(sx, sy - 1.4 * zm, 2.8 * zm, 0, 7); ctx.fill();
            ctx.fillStyle = "#8cc46a"; ctx.beginPath(); ctx.arc(sx - 0.5 * zm, sy - 2 * zm, 1.6 * zm, 0, 7); ctx.fill();
          } else {
            ctx.strokeStyle = "#5fa040"; ctx.lineWidth = 0.7 * zm; ctx.beginPath();
            for (const d of [-1.4, 0, 1.4]) { ctx.moveTo(sx, sy); ctx.lineTo(sx + d * zm, sy - 4 * zm); }
            ctx.stroke(); ctx.fillStyle = "#e8742a"; ctx.fillRect(sx - 0.6 * zm, sy - 0.4 * zm, 1.2 * zm, zm);
          }
        }
      }
    }
    if (pen) flat(ctx, pen.x0 + 0.1, pen.y0 + 0.1, pen.x1 - 0.1, pen.y1 - 0.1, BASE, "#8fae5c");
    else if (shed) flat(ctx, P.x + P.w - 1.5, P.y + 0.2, P.x + P.w - 0.1, P.y + P.h - 0.1, BASE, "#a89470");
  };
  const items = sides(P).flatMap(([x0, y0, x1, y1, s]) => pieces(x0, y0, x1, y1, gap(P, s), fence));
  if (pen) {  // the paddock's own fence, with a gate in the middle
    const [x0, y0, x1, y1] = pen.side === "e" ? [pen.x0, pen.y0, pen.x0, pen.y1] : [pen.x0, pen.y0, pen.x1, pen.y0];
    items.push(...pieces(x0, y0, x1, y1, [0.42, 0.58], fence));
  }
  if (shed) {
    const s0 = shed.x0, s1 = shed.y1;
    items.push(mark(K.body({ x0: s0, y0: shed.y0, x1: s0 + 1.15, y1: s1, h: 14, wall: "#8a5a3a",
      walls(c, f, len, h, side) {
        K.boards(c, f, len, h, "#8a5a3a", 1.4);
        for (let u = 0.15; u < len; u += 0.15) E.line(c, f, u, 0, u, h, "#6e4428", 0.35);
        if (side === "front") { E.rect(c, f, len / 2 - 0.25, 0, len / 2 + 0.25, 10, "#5e3a22"); E.line(c, f, len / 2 - 0.25, 0, len / 2 + 0.25, 10, "#e8dcc0", 0.6); E.line(c, f, len / 2 + 0.25, 0, len / 2 - 0.25, 10, "#e8dcc0", 0.6); }
      },
      roof: { type: "gable", axis: "x", rise: 6, o: 0.12, colour: "#7a3b2a", kind: "metal" },
    }), 30));
    if (P.h >= 3) items.push(OutdoorFarm.bales(s0 - 0.05, s1 + 0.25));
  }
  items.push(OutdoorFarm.scarecrow((plots[0][0] + plots[0][1]) / 2, P.y + cropH / 2));
  const t0 = pen ? pen.x0 + 0.35 : plots[2][1] - 1;  // the trough: in the paddock if there is one
  if (P.h >= 2) items.push(mark(K.prop(t0, P.y + P.h - 0.75, t0 + 0.9, P.y + P.h - 0.4, (ctx) => {
    E.drawFaces(ctx, E.box(t0, P.y + P.h - 0.75, BASE, t0 + 0.9, P.y + P.h - 0.4, BASE + 4, "#8d8a84", { topColour: "#4a7fa6" }));
  }), 8));
  return { ground, items };
}

// A side in pieces a tile long, each sorted at its own middle, with the gate's gap [g0, g1] (0..1
// along the side) handed to the piece it falls in. One long side sorted at its middle drew over
// villagers standing near its ends (the Park's hedge had the same fault). The Farm's fences and
// the Graveyard's railings use it.
function pieces(x0, y0, x1, y1, g, make) {
  const n = Math.max(1, Math.round(Math.hypot(x1 - x0, y1 - y0))), out = [];
  for (let k = 0; k < n; k++) {
    const t0 = k / n, t1 = (k + 1) / n, [ax, ay] = along(x0, y0, x1, y1, t0), [bx, by] = along(x0, y0, x1, y1, t1);
    const lo = g ? Math.max(g[0], t0) : 1, hi = g ? Math.min(g[1], t1) : 0;
    if (lo <= t0 && hi >= t1) continue;  // the whole piece is the gate
    out.push(make(ax, ay, bx, by, hi > lo ? [(lo - t0) * n, (hi - t0) * n] : null));
  }
  return out;
}

// ---- The Graveyard: dark grass, a gravel path, railings on a stone plinth with a gate, a
// headstone for each villager buried here, cypresses.
function graveyard(P, graves = 0) {
  const side = OutdoorKit.doorSide(P), dx = P.door ? P.door[0] : P.x + Math.floor(P.w / 2);
  const ground = (ctx) => {
    for (let y = P.y; y < P.y + P.h; y++) for (let x = P.x; x < P.x + P.w; x++) flat(ctx, x, y, x + 1, y + 1, BASE, E.shade("#6f9e52", 0.94 + E.hash(x, y) * 0.1));
    flat(ctx, P.x + 0.15, P.y + P.h - 0.55, P.x + P.w - 0.15, P.y + P.h - 0.1, BASE, "#cfc4ae");
    if (side === "s") flat(ctx, dx + 0.15, P.y + P.h - 0.1, dx + 0.85, P.y + P.h, BASE, "#cfc4ae");
  };
  const items = sides(P).flatMap(([x0, y0, x1, y1, s]) => pieces(x0, y0, x1, y1, gap(P, s), OutdoorFarm.railing));
  const cols = Math.max(1, Math.floor(P.w - 0.6));
  for (let i = 0; i < graves; i++) items.push(OutdoorFarm.headstone(P.x + 0.4 + (i % cols), P.y + 0.3 + Math.floor(i / cols) * 0.9, i));
  if (side === "s") items.push(OutdoorFarm.pillar(dx + 0.05, P.y + P.h), OutdoorFarm.pillar(dx + 0.95, P.y + P.h), lamp(dx - 0.25, P.y + P.h + 0.25, 16));
  items.push(tree(P.x + P.w - 0.4, P.y + 0.45, "cypress", 0.8));
  if (P.h >= 2) items.push(tree(P.x + 0.35, P.y + P.h - 0.8, "cypress", 0.2));
  return { ground, items };
}

Object.assign(window.OutdoorModels, { farm, graveyard });
window.FarmLayout = { layout, yard };
window.OutdoorFence = { fence, sides };
})();
