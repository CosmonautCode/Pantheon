// The craft (the user's designs of 2026-12-19), part 1: the island supply boat, and the solids
// both craft are built from. They are real solids in the camera frame, so they turn with the
// camera. Each is drawn from a local frame: u along the bow or nose (dir), v to its right, z up.
(() => {
"use strict";
const E = Eng, S = (x, y, z) => Iso.screen(x, y, z);

function frame(cx, cy, z0, dir) {
  const [ux, uy] = dir, [nx, ny] = [-uy, ux];
  return (u, v, z) => [cx + ux * u + nx * v, cy + uy * u + ny * v, z0 + z];
}
// A flat face from four corner points (p0 p1 along u, p3 above p0): u runs 0..edge length, v 0..1.
function quadFace(p, centre, colour, deco) {
  const U = [p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]], len = Math.hypot(U[0], U[1]) || 1;
  const f = E.face(p, p[0], U.map((c) => c / len), [p[3][0] - p[0][0], p[3][1] - p[0][1], p[3][2] - p[0][2]], centre, colour, deco && ((g, ff) => deco(g, ff, len)));
  return f;
}
// A box in the local frame: four sides (front = +u end, back, left = -v, right = +v) and a top.
function obox(L, u0, u1, v0, v1, z0, z1, colour, deco = {}) {
  const c = L((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), q = (a, b, z) => L(a, b, z);
  const side = (a, b, name) => quadFace([q(...a, z0), q(...b, z0), q(...b, z1), q(...a, z1)], c, colour, deco[name]);
  return [side([u1, v1], [u1, v0], "front"), side([u0, v0], [u0, v1], "back"), side([u1, v0], [u0, v0], "left"), side([u0, v1], [u1, v1], "right"),
    E.face([q(u0, v0, z1), q(u1, v0, z1), q(u1, v1, z1), q(u0, v1, z1)], q(u0, v0, z1), [0, 0, 0], [0, 0, 0], c, deco.topColour || colour)];
}
// A footprint in world tiles round local points, for the scene's order.
function foot(L, pts) {
  const w = pts.map(([u, v]) => L(u, v, 0)), xs = w.map((p) => p[0]), ys = w.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
const item = (L, pts, draw) => { const b = foot(L, pts); return [Iso.depth((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), draw, b]; };

// ---- The supply boat: 3.5 tiles long, 1.2 wide. A flared hull, navy below and white above,
// a red waterline, tyre fenders; a deck with low rails, crates and a load under a green tarp;
// the wheelhouse aft with windows all round (lit at night), a mast light and a stern flag.
function boat(cx, cy, dir, { now = 0, moving = false } = {}) {
  const bob = Math.sin(now / 800) * 0.8, L = frame(cx, cy, bob, dir), D = 7;
  const top = [[1.85, 0], [1.25, 0.6], [-1.65, 0.6], [-1.65, -0.6], [1.25, -0.6]];
  const bot = [[1.45, 0], [1.0, 0.42], [-1.5, 0.42], [-1.5, -0.42], [1.0, -0.42]];
  const hull = (ctx) => {
    if (moving) {
      ctx.save(); ctx.globalAlpha = 0.4;
      for (const s of [1, -1]) E.poly(ctx, [S(...L(-1.6, 0.45 * s, -bob)), S(...L(-4.8, 1.9 * s, -bob)), S(...L(-4.8, 1.4 * s, -bob)), S(...L(-1.6, 0.15 * s, -bob))], "#eef6fa");
      ctx.restore();
    }
    const c = L(0, 0, D / 2), faces = [];
    for (let i = 0; i < top.length; i++) {
      const j = (i + 1) % top.length, p = [L(...bot[i], -1), L(...bot[j], -1), L(...top[j], D), L(...top[i], D)];
      faces.push(quadFace(p, c, "#f2f4f5", (g, f, len) => {
        E.rect(g, f, 0, 0, len, 0.2, "#b8352a"); E.rect(g, f, 0, 0.2, len, 0.5, "#1f3f66"); E.rect(g, f, 0, 0.86, len, 1, "#d8dde0");
        if (len > 2) for (const t of [0.25, 0.5, 0.75]) E.oval(g, f, len * t, 0.62, 0.09, 0.1, "#1e1e1e", 12);
        if (i === 1 || i === 4) E.label(g, f, len * 0.55, 0.64, "PANTHEON", 1.6, "#1f3f66", "800", "Segoe UI, sans-serif");
      }));
    }
    E.drawFaces(ctx, faces);
    E.poly(ctx, top.map(([u, v]) => S(...L(u, v, D))), "#a09482");
    ctx.strokeStyle = "rgba(80,64,48,0.45)"; ctx.lineWidth = 0.5 * Iso.Cam.zoom; ctx.beginPath();
    for (let v = -0.45; v <= 0.46; v += 0.15) { ctx.moveTo(...S(...L(-1.6, v, D))); ctx.lineTo(...S(...L(1.2, v, D))); }
    ctx.stroke();
  };
  const rail = (a, b) => item(L, [a, b], (ctx) => {
    const z = Iso.Cam.zoom; ctx.strokeStyle = "#e8ecee"; ctx.lineWidth = 0.9 * z; ctx.beginPath();
    ctx.moveTo(...S(...L(...a, D + 3))); ctx.lineTo(...S(...L(...b, D + 3)));
    for (let t = 0; t <= 1.001; t += 0.25) { const u = a[0] + (b[0] - a[0]) * t, v = a[1] + (b[1] - a[1]) * t; ctx.moveTo(...S(...L(u, v, D))); ctx.lineTo(...S(...L(u, v, D + 3))); }
    ctx.stroke();
  });
  const crate = (u0, u1, v0, v1, h, colour) => item(L, [[u0, v0], [u1, v1]], (ctx) => E.drawFaces(ctx, obox(L, u0, u1, v0, v1, D, D + h, colour, {
    left: (g, f, len) => { E.line(g, f, 0, 0, len, 1, E.shade(colour, 0.7), 0.6); E.rect(g, f, 0, 0, 0.04, 1, E.shade(colour, 0.7)); E.rect(g, f, len - 0.04, 0, len, 1, E.shade(colour, 0.7)); },
    right: (g, f, len) => { E.line(g, f, 0, 0, len, 1, E.shade(colour, 0.7), 0.6); },
  })));
  const tarp = item(L, [[0.1, -0.42], [1.05, 0.42]], (ctx) => {
    E.drawFaces(ctx, obox(L, 0.1, 1.05, -0.42, 0.42, D, D + 5, "#3f6a4a", {
      left: (g, f, len) => { for (const t of [0.3, 0.7]) E.line(g, f, len * t, 0, len * t, 1, "#c9b48a", 0.6); },
      right: (g, f, len) => { for (const t of [0.3, 0.7]) E.line(g, f, len * t, 0, len * t, 1, "#c9b48a", 0.6); },
      front: (g, f, len) => E.line(g, f, len / 2, 0, len / 2, 1, "#c9b48a", 0.6), back: (g, f, len) => E.line(g, f, len / 2, 0, len / 2, 1, "#c9b48a", 0.6),
      topColour: "#46745a",
    }));
  });
  const glass = (g, f, len) => {
    for (let k = 0; k < Math.max(1, Math.round(len / 0.32)); k++) {
      const n = Math.max(1, Math.round(len / 0.32)), a = (len * k) / n + 0.05, b = (len * (k + 1)) / n - 0.05;
      E.glass(g, f, [[a, 0.45], [b, 0.45], [b, 0.85], [a, 0.85]], "#2c3e50", "#ffd27a");
    }
  };
  const house = item(L, [[-1.5, -0.45], [-0.55, 0.45]], (ctx) => {
    E.drawFaces(ctx, obox(L, -1.45, -0.6, -0.42, 0.42, D, D + 9, "#f4f6f7", { front: glass, left: glass, right: glass, back: glass }));
    E.drawFaces(ctx, obox(L, -1.52, -0.52, -0.48, 0.48, D + 9, D + 10.2, "#1f3f66"));
    E.drawFaces(ctx, obox(L, -1.3, -1.05, -0.08, 0.08, D + 10.2, D + 14, "#2a2a2a", { topColour: "#b8352a" }));
    const m0 = S(...L(-0.85, 0, D + 10.2)), m1 = S(...L(-0.85, 0, D + 20)), z = Iso.Cam.zoom;
    ctx.strokeStyle = "#3b4650"; ctx.lineWidth = 0.9 * z; ctx.beginPath(); ctx.moveTo(...m0); ctx.lineTo(...m1);
    ctx.moveTo(...S(...L(-0.85, -0.3, D + 18))); ctx.lineTo(...S(...L(-0.85, 0.3, D + 18))); ctx.stroke();
    E.lamp(ctx, ...L(-0.85, 0, D + 20.8), 1.1, "#f4f0e0", "#fff2c0");
  });
  const flag = item(L, [[-1.7, -0.05], [-1.6, 0.05]], (ctx) => {
    const [px, py] = S(...L(-1.65, 0, D)), [, ty] = S(...L(-1.65, 0, D + 10)), z = Iso.Cam.zoom, wave = Math.sin(now / 300) * z;
    ctx.strokeStyle = "#e8ecee"; ctx.lineWidth = 0.7 * z; ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px, ty); ctx.stroke();
    E.poly(ctx, [[px, ty], [px - 6 * z, ty + 1 + wave], [px - 6 * z, ty + 4 + wave], [px, ty + 4]], "#2e5aa8");
  });
  return [[-1e9, hull, null], rail(top[1], top[2]), rail(top[3], top[4]), rail(top[0], top[1]), rail(top[4], top[0]),
    crate(-0.48, -0.12, -0.38, -0.04, 4.5, "#c0392b"), crate(-0.48, -0.12, 0.04, 0.38, 4.5, "#2e86c1"), tarp, house, flag];
}

window.Vessels = { frame, quadFace, obox, item, boat };
})();
