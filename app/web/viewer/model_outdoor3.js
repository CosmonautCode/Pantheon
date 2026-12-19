// The open places, part 3: the Farm, the Olive Grove and the Graveyard.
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
// trough, and a fence with a gap at the door.
function farm(P) {
  const shed = P.w >= 7 && P.h >= 2, fw = P.w - (shed ? 1.6 : 0) - 0.4, a = P.x + 0.2;
  const plots = [[a, a + fw * 0.45, "wheat"], [a + fw * 0.45 + 0.1, a + fw * 0.72, "cabbage"], [a + fw * 0.72 + 0.1, a + fw, "carrot"]];
  const ground = (ctx) => {
    flat(ctx, P.x, P.y, P.x + P.w, P.y + P.h, BASE, "#7a9a4a");
    const zm = Iso.Cam.zoom;
    for (const [x0, x1, kind] of plots) {
      flat(ctx, x0, P.y + 0.2, x1, P.y + P.h - 0.2, BASE, kind === "wheat" ? "#b89a4a" : "#6e5236");
      for (let v = 0.35; v < P.h - 0.25; v += 0.4) {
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
    if (shed) flat(ctx, P.x + P.w - 1.5, P.y + 0.2, P.x + P.w - 0.1, P.y + P.h - 0.1, BASE, "#a89470");
  };
  const items = sides(P).map(([x0, y0, x1, y1, s]) => fence(x0, y0, x1, y1, gap(P, s)));
  if (shed) {
    const s0 = P.x + P.w - 1.3, s1 = Math.min(P.y + 1.5, P.y + P.h - 0.3);
    items.push(mark(K.body({ x0: s0, y0: P.y + 0.3, x1: s0 + 1.15, y1: s1, h: 14, wall: "#8a5a3a",
      walls(c, f, len, h, side) {
        K.boards(c, f, len, h, "#8a5a3a", 1.4);
        for (let u = 0.15; u < len; u += 0.15) E.line(c, f, u, 0, u, h, "#6e4428", 0.35);
        if (side === "front") { E.rect(c, f, len / 2 - 0.25, 0, len / 2 + 0.25, 10, "#5e3a22"); E.line(c, f, len / 2 - 0.25, 0, len / 2 + 0.25, 10, "#e8dcc0", 0.6); E.line(c, f, len / 2 + 0.25, 0, len / 2 - 0.25, 10, "#e8dcc0", 0.6); }
      },
      roof: { type: "gable", axis: "x", rise: 6, o: 0.12, colour: "#7a3b2a", kind: "metal" },
    }), 30));
    if (P.h >= 3) items.push(OutdoorFarm.bales(s0 - 0.05, s1 + 0.25));
  }
  items.push(OutdoorFarm.scarecrow((plots[0][0] + plots[0][1]) / 2, P.y + P.h / 2));
  if (P.h >= 2) items.push(mark(K.prop(plots[2][1] - 1, P.y + P.h - 0.75, plots[2][1] - 0.1, P.y + P.h - 0.4, (ctx) => {
    E.drawFaces(ctx, E.box(plots[2][1] - 1, P.y + P.h - 0.75, BASE, plots[2][1] - 0.1, P.y + P.h - 0.4, BASE + 4, "#8d8a84", { topColour: "#4a7fa6" }));
  }), 8));
  return { ground, items };
}

// ---- The Olive Grove: olive trees in rows on dry grass, the stone press with its millstone,
// jars and baskets of olives, and a net under a tree.
function grove(P) {
  const ground = (ctx) => {
    flat(ctx, P.x, P.y, P.x + P.w, P.y + P.h, BASE, "#a4b26a");
    const z = Iso.Cam.zoom;
    for (let i = 0; i < P.w * P.h * 5; i++) {
      const [sx, sy] = S(P.x + E.hash(i, 7) * P.w, P.y + E.hash(9, i) * P.h, BASE);
      ctx.fillStyle = i % 5 === 0 ? "#c8c0a8" : i % 2 ? "#8e9c58" : "#bcc47e"; ctx.fillRect(sx - 1.2 * z, sy - 0.5 * z, 2.4 * z, z);
    }
    if (P.w >= 4 && P.h >= 3) E.poly(ctx, ring(P.x + 2.6, P.y + 2.4, 0.75, BASE, 20), "rgba(60,110,70,0.55)");
  };
  const items = [];
  for (let x = P.x + 0.5; x < P.x + P.w - 2; x += 1.6) for (let y = P.y + 0.4; y < P.y + P.h - 0.5; y += 1.5) {
    items.push(mark(K.prop(x + 0.3, y + 0.3, x + 0.7, y + 0.7, (ctx) => { const [sx, sy] = S(x + 0.5, y + 0.5, BASE); TreeShapes.olive(ctx, sx, sy, Iso.Cam.zoom * 0.82, E.hash(x, y), 0); }), 36));
  }
  if (P.w >= 4) items.push(...OutdoorFarm.press(P.x + P.w - 0.95, P.y + Math.min(1, P.h / 2)));
  return { ground, items };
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
  const items = sides(P).map(([x0, y0, x1, y1, s]) => OutdoorFarm.railing(x0, y0, x1, y1, gap(P, s)));
  const cols = Math.max(1, Math.floor(P.w - 0.6));
  for (let i = 0; i < graves; i++) items.push(OutdoorFarm.headstone(P.x + 0.4 + (i % cols), P.y + 0.3 + Math.floor(i / cols) * 0.9, i));
  if (side === "s") items.push(OutdoorFarm.pillar(dx + 0.05, P.y + P.h), OutdoorFarm.pillar(dx + 0.95, P.y + P.h), lamp(dx - 0.25, P.y + P.h + 0.25, 16));
  items.push(tree(P.x + P.w - 0.4, P.y + 0.45, "cypress", 0.8));
  if (P.h >= 2) items.push(tree(P.x + 0.35, P.y + P.h - 0.8, "cypress", 0.2));
  return { ground, items };
}

Object.assign(window.OutdoorModels, { farm, olive_grove: grove, graveyard });
window.OutdoorFence = { fence, sides };
})();
