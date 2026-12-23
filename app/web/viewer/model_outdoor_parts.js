// Parts of the open places: the notice board, market stalls, the hand cart, crates and barrels.
(() => {
"use strict";
const E = Eng, K = Kit, { S, mark, drum, R2, BASE } = OutdoorKit;

// The notice board on two posts under a little slate roof, papers pinned to its front.
function noticeBoard(bx, by) {
  return mark(K.prop(bx, by, bx + 2.2, by + 0.2, (ctx) => {
    for (const x of [bx + 0.08, bx + 2.04]) E.drawFaces(ctx, E.box(x, by + 0.04, BASE, x + 0.1, by + 0.16, BASE + 22, "#5a3b22"));
    E.drawFaces(ctx, E.box(bx + 0.18, by + 0.06, BASE + 7, bx + 2.02, by + 0.14, BASE + 20, "#7a5230", {
      s: (g, f, w) => {
        E.rect(g, f, 0.06, 0.6, w - 0.06, 12.4, "#b08a5a");
        const notes = [[0.1, 7, 0.45, 12, "#f4ecd4"], [0.6, 6.4, 1.0, 11.6, "#e8dfc2"], [1.1, 7.6, 1.5, 12, "#f4ecd4"], [1.55, 5.8, 1.78, 11, "#f2e4a8"], [0.2, 1.4, 0.7, 6, "#e8dfc2"], [0.85, 1, 1.25, 5.6, "#f4ecd4"], [1.35, 1.6, 1.75, 5, "#dfe8f0"]];
        for (const [u0, v0, u1, v1, c] of notes) {
          E.rect(g, f, u0, v0, u1, v1, c); E.oval(g, f, (u0 + u1) / 2, v1 - 0.5, 0.025, 0.3, "#b03a3a", 6);
          for (let v = v1 - 1.4; v > v0 + 0.6; v -= 0.9) E.line(g, f, u0 + 0.05, v, u1 - 0.05 - E.hash(u0, v) * 0.1, v, "#6a6458", 0.35);
        }
      },
    }));
    const g = E.gable(bx, by - 0.1, bx + 2.2, by + 0.3, BASE + 21, BASE + 25, 0.05, "#55606a", "#7a5230", { slope: K.tiles("slate") }, "x");
    E.underside(ctx, g.slopes); E.drawFaces(ctx, g.ends); E.drawFaces(ctx, g.slopes);
  }), 34);
}

const GOODS = [
  { canvas: ["#c0392b", "#f4efe4"], items: ["#e8892a", "#d9342b", "#f2c230", "#7fb03a"], name: "FRUIT" },
  { canvas: ["#2e7d4f", "#f4efe4"], items: ["#4f8a3a", "#7a3b7a", "#d9342b", "#e8892a"], name: "VEG" },
  { canvas: ["#2a6a9a", "#f4efe4"], items: ["#b8c4cc", "#9aa8b0", "#c8d2d8", "#e07a5a"], name: "FISH", ice: true },
  { canvas: ["#c9962a", "#f4efe4"], items: ["#b8783a", "#d8a058", "#a0522d", "#c46a3a"], name: "BREAD" },
];
// A stall: a counter with its goods in crates, four posts and a striped canvas roof.
function stall(x, y, i, width = 1.65) {
  const G = GOODS[i % GOODS.length], x0 = x + 0.1, x1 = x + width, y0 = y + 0.15, y1 = y + 0.7;
  return mark(K.prop(x0, y0 - 0.2, x1, y1 + 0.35, (ctx) => {
    const zm = Iso.Cam.zoom, n = Math.max(2, Math.floor((x1 - x0 - 0.06) / 0.4));
    for (const px of [x0, x1]) E.drawFaces(ctx, E.box(px - 0.03, y0 - 0.18, BASE, px + 0.03, y0 - 0.12, BASE + 25, "#6b4a2b"));
    E.drawFaces(ctx, E.box(x0, y0, BASE, x1, y1, BASE + 10, "#8a5a32", {
      s: (g, f, w) => { for (let v = 1.6; v < 10; v += 1.6) E.line(g, f, 0, v, w, v, "#6b4426", 0.4); E.rect(g, f, w / 2 - 0.35, 5.6, w / 2 + 0.35, 8.8, "#f4ecd4"); E.label(g, f, w / 2, 6.4, G.name, 1.5, "#3a2a1a", "800", "Segoe UI, sans-serif"); },
      topColour: G.ice ? "#dfeef4" : "#9a6a3e",
    }));
    for (let k = 0; k < n; k++) {   // crates of goods on the counter
      const a = x0 + 0.06 + k * 0.4, c = G.items[k % 4];
      E.drawFaces(ctx, E.box(a, y0 + 0.08, BASE + 10, a + 0.36, y1 - 0.05, BASE + 12, G.ice ? "#c8dde6" : "#b08a5a"));
      for (let m = 0; m < 7; m++) {
        const [sx, sy] = S(a + 0.06 + E.hash(m, k) * 0.24, y0 + 0.12 + E.hash(k, m) * 0.4, BASE + 12.4);
        ctx.fillStyle = E.shade(c, 0.85 + E.hash(m, i) * 0.3); ctx.beginPath();
        if (G.ice && k % 4 < 3) ctx.ellipse(sx, sy, 2.4 * zm, 0.9 * zm, -0.4, 0, 7); else ctx.arc(sx, sy, (G.name === "BREAD" ? 1.6 : 1.1) * zm, 0, 7);
        ctx.fill();
      }
    }
    for (const px of [x0, x1]) E.drawFaces(ctx, E.box(px - 0.03, y1 + 0.27, BASE, px + 0.03, y1 + 0.33, BASE + 21, "#6b4a2b"));
    const q = [[x0 - 0.05, y0 - 0.2, BASE + 26], [x1 + 0.05, y0 - 0.2, BASE + 26], [x1 + 0.05, y1 + 0.35, BASE + 21], [x0 - 0.05, y1 + 0.35, BASE + 21]];
    const f = E.face(q, q[0], [1, 0, 0], [0, y1 - y0 + 0.55, -5], [(x0 + x1) / 2, (y0 + y1) / 2, BASE], G.canvas[0]);
    E.poly(ctx, q.map((p) => S(...p)), E.lit(f, G.canvas[0]));
    const L = x1 - x0 + 0.1;
    for (let u = 0, k = 0; u < L; u += 0.2, k++) if (k % 2) E.rect(ctx, f, u, 0, Math.min(L, u + 0.2), 1, G.canvas[1]);
    window.Snow?.cover(ctx, f);
    for (let u = 0; u < L - 1e-6; u += 0.1) {   // a scalloped valance
      const a = S(x0 - 0.05 + u, y1 + 0.35, BASE + 21), b = S(x0 + 0.05 + u, y1 + 0.35, BASE + 21), m = S(x0 + u, y1 + 0.35, BASE + 19.4);
      E.poly(ctx, [a, b, [m[0] + 0.05 * R2 * zm * 0.5, m[1]]], E.lit(f, G.canvas[Math.floor(u / 0.2 + 1e-6) % 2]));
    }
  }), 34);
}
function cart(x, y) {
  return mark(K.prop(x, y, x + 0.9, y + 0.5, (ctx) => {
    E.drawFaces(ctx, E.box(x + 0.1, y + 0.05, BASE + 4, x + 0.8, y + 0.45, BASE + 8, "#9a6a3e", { topColour: "#7a3b2a" }));
    for (let n = 0; n < 10; n++) { const [sx, sy] = S(x + 0.15 + E.hash(n, 1) * 0.6, y + 0.1 + E.hash(2, n) * 0.3, BASE + 8.6); ctx.fillStyle = n % 2 ? "#d9342b" : "#f2c230"; ctx.beginPath(); ctx.arc(sx, sy, 1.2 * Iso.Cam.zoom, 0, 7); ctx.fill(); }
    E.drawFaces(ctx, E.box(x + 0.8, y + 0.2, BASE + 6, x + 1.2, y + 0.26, BASE + 6.6, "#6b4a2b"));
    drum(ctx, x + 0.45, y + 0.5, BASE, BASE + 0.8, 0.2, "#3a2a1a");
  }), 14);
}
// Three crates, two side by side and one on top, at height z0.
function crates(x, y, colour = "#a88458", z0 = BASE) {
  return mark(K.prop(x, y, x + 0.5, y + 0.3, (ctx) => {
    for (const [dx, dz] of [[0, 0], [0.25, 0], [0.12, 4]]) E.drawFaces(ctx, E.box(x + dx, y, z0 + dz, x + dx + 0.24, y + 0.26, z0 + dz + 4, colour));
  }), 12);
}
function barrel(ctx, x, y, z) {
  drum(ctx, x, y, z, z + 8, 0.15, "#9a6a3e", "#7a5232");
  for (const h of [1.6, 6.4]) drum(ctx, x, y, z + h, z + h + 0.6, 0.155, "#3a3a3a", null);
}

window.OutdoorParts = { noticeBoard, stall, cart, crates, barrel, GOODS };
})();
