// The detailed town models (the user's designs of 2026-12-18), part two: the Bank, the
// Library, the Press, the Fire Station and the Black Market. Shared props: Town (model_town.js).
(() => {
"use strict";
const E = Eng, K = Kit, H = Houses, T = Town, BASE = 6;

// ---- The Bank: sandstone, a balustrade, two columns at a heavy door, barred arched windows.
function bank(P) {
  const b = T.box(P, 0.2, 0.25, 0.2, 0.5), u = T.doorU(P, b);
  return [K.body({ ...b, h: 22, wall: "#dcc9a0", plinth: { h: 2.4, colour: "#b8a47c" },
    walls(c, f, len, h, side) {
      K.ashlar(c, f, len, h, "#dcc9a0", 2.2, 0.48); K.band(c, f, len, h - 2.2, h, "#cdb88c");
      const n = Math.max(1, Math.round(len / 0.95));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        if (side === "front" && Math.abs(uu - u) < 0.6) continue;
        K.window(c, f, uu, 5, 16, 0.2, { arch: true, frame: "#efe4c8", sill: "#b8a47c" });
        for (let k = 1; k < 4; k++) E.line(c, f, uu - 0.2 + k * 0.1, 5.3, uu - 0.2 + k * 0.1, 13, "#2c2c30", 0.4);
      }
      if (side === "front") { K.door(c, f, u, 0.3, 13, { colour: "#3a2a1a", frame: "#b8a47c", double: true, transom: true }); E.label(c, f, u, h - 1.6, "BANK", 2.4, "#c9a23a"); }
    },
    roof: { type: "flat", colour: "#9a9080", par: "#efe4c8", parH: 3 },
  }), K.prop(b.x0 + u - 0.7, b.y1, b.x0 + u + 0.7, b.y1 + 0.42, (ctx) => {   // steps, columns, porch
    for (let i = 0; i < 2; i++) E.drawFaces(ctx, E.box(b.x0 + u - 0.7 + i * 0.08, b.y1 + 0.42 - (2 - i) * 0.2, BASE + i * 1.2, b.x0 + u + 0.7 - i * 0.08, b.y1 + 0.42, BASE + (i + 1) * 1.2, "#b8a47c"));
    for (const dx of [-0.48, 0.48]) E.column(ctx, b.x0 + u + dx, b.y1 + 0.2, BASE + 2.4, BASE + 2.4 + 17, 0.1, "#efe4c8");
    E.drawFaces(ctx, E.box(b.x0 + u - 0.62, b.y1, BASE + 19.4, b.x0 + u + 0.62, b.y1 + 0.34, BASE + 21.6, "#efe4c8"));
  }), K.lampPost(b.x0 + 0.1, b.y1 + 0.3, 18), K.lampPost(b.x1 - 0.1, b.y1 + 0.3, 18)];
}

// ---- The Library: red brick, stone trim, tall arched windows, a gabled entrance with a clock.
function library(P) {
  const b = T.box(P, 0.2, 0.2, 0.2, 0.7), u = T.doorU(P, b), zt = BASE + 1.8 + 22;
  const gx0 = b.x0 + u - 0.62, gx1 = b.x0 + u + 0.62, gy0 = b.y1, gy1 = b.y1 + 0.42;
  return [K.body({ ...b, h: 22, wall: "#a8553e", plinth: { h: 1.8, colour: "#b8ae9a" },
    walls(c, f, len, h, side) {
      K.brick(c, f, len, h, "#d8c2ac"); K.band(c, f, len, h - 1.6, h, "#e6dcc8"); H.quoins(c, f, len, h, "#e6dcc8", 0.14);
      const n = Math.max(1, Math.round(len / 1.0));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        if (side === "front" && Math.abs(uu - u) < 0.75) continue;
        K.window(c, f, uu, 4.5, 17.5, 0.2, { arch: true, frame: "#e6dcc8", sill: "#e6dcc8" });
      }
    },
    roof: { type: "gable", axis: "x", rise: 12, o: 0.15, colour: "#3f4f5a", kind: "slate" },
  }), K.prop(gx0, gy0, gx1, gy1, (ctx) => {
    const walls = E.box(gx0, gy0, BASE, gx1, gy1, zt, "#a8553e", {
      s: (c, f, w) => {
        K.brick(c, f, w, zt - BASE, "#d8c2ac"); H.quoins(c, f, w, zt - BASE, "#e6dcc8", 0.12);
        E.rect(c, f, 0, 0, w, 1.8, "#b8ae9a");
        K.door(c, f, w / 2, 0.26, 11, { colour: "#4a2a1a", frame: "#e6dcc8", arch: true, double: true });
        E.label(c, f, w / 2, 16, "LIBRARY", 1.8, "#f2ead8");
      },
      e: (c, f, w) => K.brick(c, f, w, zt - BASE, "#d8c2ac"), w: (c, f, w) => K.brick(c, f, w, zt - BASE, "#d8c2ac"),
    }).slice(0, 4);
    const g = E.gable(gx0, gy0 - 0.25, gx1, gy1, zt, zt + 9, 0.08, "#3f4f5a", "#e6dcc8", { slope: K.tiles("slate"), end: (c, f, w, hh) => {
      E.oval(c, f, w / 2, hh * 0.38, 0.26, 2.4, "#f4efe2", 16); E.oval(c, f, w / 2, hh * 0.38, 0.22, 2, "#fffaf0", 16);
      E.line(c, f, w / 2, hh * 0.38, w / 2, hh * 0.38 + 1.6, "#2a2a2a", 0.45); E.line(c, f, w / 2, hh * 0.38, w / 2 + 0.12, hh * 0.38, "#2a2a2a", 0.45);
    } }, "y");
    E.underside(ctx, g.slopes); E.drawFaces(ctx, walls); E.drawFaces(ctx, g.ends); E.drawFaces(ctx, g.slopes); H.roofEdges(ctx, g, "#e6dcc8", "#2f3a44", "#e6dcc8");
  }), K.prop(b.x1 - 0.8, gy0 + 0.1, b.x1 - 0.4, gy0 + 0.35, (ctx) => {
    E.drawFaces(ctx, E.box(b.x1 - 0.8, gy0 + 0.1, BASE + 1.5, b.x1 - 0.4, gy0 + 0.35, BASE + 5, "#6b4a2b", { s: (g, f, w) => { for (let i = 0; i < 8; i++) E.rect(g, f, 0.02 + i * 0.045, 1.5, 0.06 + i * 0.045, 3.4, ["#8e4585", "#2a7ab0", "#c0392b", "#e0b12f"][i % 4]); } }));
    for (const dx of [0.05, 0.35]) E.cylinder(ctx, b.x1 - 0.8 + dx, gy0 + 0.32, BASE, BASE + 1.4, 0.05, "#2a2a2a");
  }), K.shrub(b.x0 + 0.25, gy0 + 0.25), K.bench(b.x0 + 0.6, gy0 + 0.15)];
}

// ---- The Press: two storeys of brick, factory windows, a rooftop sign, papers and a stand.
function press(P) {
  const b = T.box(P, 0.15, 0.25, 0.15, 0.45), u = T.doorU(P, b);
  return [K.body({ ...b, h: 28, wall: "#8f4a3a",
    walls(c, f, len, h, side) {
      K.brick(c, f, len, h, "#c9a898"); K.band(c, f, len, 13, 14, "#d8cbb8"); K.band(c, f, len, h - 1.4, h, "#d8cbb8");
      const n = Math.max(1, Math.round(len / 1.1));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        K.window(c, f, uu, 16.5, 25, 0.32, { frame: "#2f3a40", bars: "grid", sill: "#d8cbb8" });
        if (side === "front" && Math.abs(uu - u) < 0.6) continue;
        K.window(c, f, uu, 3.5, 11, 0.32, { frame: "#2f3a40", bars: "grid", sill: "#d8cbb8" });
      }
      if (side === "front") K.door(c, f, u, 0.26, 10, { colour: "#2f3a40", frame: "#d8cbb8", transom: true });
    },
    roof: { type: "flat", colour: "#6a6660", par: "#d8cbb8", parH: 1.4 },
    after(ctx, r) {
      const y = (r.y0 + r.y1) / 2;
      for (const x of [r.x0 + 0.7, r.x1 - 0.7]) E.drawFaces(ctx, E.box(x - 0.04, y - 0.04, r.zt, x + 0.04, y + 0.04, r.zt + 7, "#3a3a3a"));
      const q = [[r.x0 + 0.5, y + 0.05, r.zt + 6.5], [r.x1 - 0.5, y + 0.05, r.zt + 6.5], [r.x1 - 0.5, y + 0.05, r.zt + 12.5], [r.x0 + 0.5, y + 0.05, r.zt + 12.5]];
      for (const ff of [E.face(q, q[0], [1, 0, 0], [0, 0, 1], [r.x0 + 1, y - 1, r.zt + 9], "#f4efe2"), E.face([q[1], q[0], q[3], q[2]], q[1], [-1, 0, 0], [0, 0, 1], [r.x0 + 1, y + 1, r.zt + 9], "#f4efe2")]) {
        if (!E.visible(ff)) continue;
        E.drawFaces(ctx, [ff]); E.rect(ctx, ff, 0.05, 0.4, r.x1 - r.x0 - 1.05, 5.6, "#1e1e22");
        E.label(ctx, ff, (r.x1 - r.x0 - 1) / 2, 1.6, "THE PRESS", 3.2, "#f4efe2", "800", "Georgia, serif");
      }
    },
  }), K.prop(b.x0 + 0.15, b.y1 + 0.1, b.x0 + 0.65, b.y1 + 0.4, (ctx) => {
    E.drawFaces(ctx, E.box(b.x0 + 0.15, b.y1 + 0.1, BASE, b.x0 + 0.55, b.y1 + 0.35, BASE + 7, "#2a6a8a", { s: (g, f, w) => { E.rect(g, f, 0.04, 3.5, w - 0.04, 6.4, "#e8e4d8"); E.label(g, f, w / 2, 4.4, "NEWS", 1.2, "#1e1e22", "800", "Segoe UI, sans-serif"); } }));
  }), K.prop(b.x1 - 0.7, b.y1 + 0.08, b.x1 - 0.2, b.y1 + 0.35, (ctx) => {
    for (const [dx, z0] of [[0, 0], [0.24, 0], [0.12, 2.2]]) E.drawFaces(ctx, E.box(b.x1 - 0.7 + dx, b.y1 + 0.1, BASE + z0, b.x1 - 0.48 + dx, b.y1 + 0.32, BASE + z0 + 2.2, "#ece8dc", { s: (g, f, w) => E.line(g, f, w / 2, 0, w / 2, 2.2, "#8a6a3a", 0.5), top: (g, f) => E.line(g, f, 0, 0.11, 0.22, 0.11, "#8a6a3a", 0.5) }));
  })];
}

// ---- The Fire Station: red brick, two engine bays, the station sign and a hydrant.
function fire(P) {
  const b = T.box(P, 0.15, 0.2, 0.15, 0.45), u0 = 0.9, u1 = b.x1 - b.x0 - 0.9;
  return [K.body({ ...b, h: 24, wall: "#a8432f",
    walls(c, f, len, h, side) {
      K.brick(c, f, len, h, "#d8b4a4"); K.band(c, f, len, h - 1.6, h, "#e8e0d0");
      if (side === "front") {
        for (const uu of [u0, u1]) {
          E.rect(c, f, uu - 0.56, 0, uu + 0.56, 15.4, "#e8e0d0");
          E.rect(c, f, uu - 0.5, 0, uu + 0.5, 15, "#c0392b");
          for (let v = 1.5; v < 15; v += 1.6) E.line(c, f, uu - 0.48, v, uu + 0.48, v, "#8e2a1e", 0.45);
          for (let k = 0; k < 4; k++) E.glass(c, f, [[uu - 0.44 + k * 0.23, 10.4], [uu - 0.26 + k * 0.23, 10.4], [uu - 0.26 + k * 0.23, 12.8], [uu - 0.44 + k * 0.23, 12.8]], "#9cc6e0", "#ffd98a");
        }
        K.sign(c, f, len / 2, 17.6, "FIRE STATION", 2, "#e8e0d0", "#a8432f", 1.3, "#e8e0d0");
      } else for (let i = 0; i < Math.round(len / 1.1); i++) K.window(c, f, (len * (i + 0.5)) / Math.round(len / 1.1), 8, 16, 0.2, { frame: "#e8e0d0", sill: "#e8e0d0" });
    },
    roof: { type: "flat", colour: "#6a6660", par: "#e8e0d0", parH: 2 },
  }), K.prop(b.x0 + 2.25, b.y1 + 0.3, b.x0 + 2.45, b.y1 + 0.5, (ctx) => {
    const x = b.x0 + 2.35, y = b.y1 + 0.4;
    E.cylinder(ctx, x, y, BASE, BASE + 4.5, 0.08, "#d63a2a"); E.cylinder(ctx, x, y, BASE + 4.5, BASE + 5.6, 0.06, "#b02a1e");
    E.cylinder(ctx, x, y, BASE + 2.4, BASE + 3.2, 0.11, "#d63a2a");
  }), K.lampPost(b.x0 + 0.05, b.y1 + 0.35, 18)];
}

// ---- The Black Market: a rusty shack, a lean-to roof, a tarp, crates and a lantern.
function black(P) {
  const b = T.box(P, 0.2, 0.25, 0.25, 0.45), u = T.doorU(P, b);
  const len = b.x1 - b.x0;
  return [K.body({ ...b, h: 15, wall: "#7a5a48",
    walls(c, f, l, h, side) {
      K.ribs(c, f, l, h, "#7a5a48");
      for (let i = 0; i < 9; i++) E.oval(c, f, E.hash(i, l) * l, E.hash(l, i) * h, 0.08, 1.2, "#9a5a2a", 10);   // rust
      if (side === "front") {
        E.rect(c, f, u - 0.24, 0, u + 0.24, 11, "#2a2220"); E.rect(c, f, u - 0.2, 0, u + 0.2, 10.6, "#3a302a");
        E.rect(c, f, 0.3, 5, 0.8, 10, "#2a2220");
        for (const v of [5.8, 7.4, 9]) E.line(c, f, 0.25, v - 0.4, 0.85, v + 0.3, "#8a6a48", 1.1);
        E.paint(c, f, l - 0.5, 9, (g) => { g.strokeStyle = "rgba(200,60,140,0.8)"; g.lineWidth = 0.9; g.beginPath(); g.moveTo(-5, 0); g.bezierCurveTo(-2, -4, 2, 3, 5, -2); g.moveTo(-4, 3); g.lineTo(4, 3); g.stroke(); });
      }
    },
    roof: { type: "flat", colour: "#5a4a40", par: "#6a5040", parH: 0.8 },
    after(ctx, r) {
      const q = [[r.x0 - 0.1, r.y0 - 0.1, r.zt + 5], [r.x1 + 0.1, r.y0 - 0.1, r.zt + 5], [r.x1 + 0.1, r.y1 + 0.25, r.zt - 1], [r.x0 - 0.1, r.y1 + 0.25, r.zt - 1]];
      const f = E.face(q, q[3], [1, 0, 0], [0, -1, 6 / (r.y1 - r.y0 + 0.35)], [(r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2, r.zt - 5], "#7d6a5a", (c, ff) => { for (let uu = 0.03; uu < len + 0.2; uu += 0.09) { E.line(c, ff, uu, 0, uu, 1.2, "#9a8070", 0.45); } for (let i = 0; i < 6; i++) E.oval(c, ff, E.hash(i, 3) * len, E.hash(3, i) * 0.9, 0.12, 0.08, "#9a5a2a", 10); });
      E.drawFaces(ctx, [f]);
      E.lamp(ctx, r.x0 + u + 0.45, r.y1 + 0.2, r.zp + 11, 1.2, "#d8a040", "#ffb54a");
    },
  }), K.prop(b.x0 + 0.95, b.y1 + 0.02, b.x0 + 1.95, b.y1 + 0.5, (ctx) => {   // the tarp on two poles
    for (const dx of [1.0, 1.9]) E.cylinder(ctx, b.x0 + dx, b.y1 + 0.45, BASE, BASE + 11, 0.02, "#5a4030");
    const q = [[b.x0 + 0.95, b.y1, BASE + 13], [b.x0 + 1.95, b.y1, BASE + 13], [b.x0 + 1.95, b.y1 + 0.5, BASE + 11], [b.x0 + 0.95, b.y1 + 0.5, BASE + 11]];
    E.poly(ctx, q.map((p) => E.S(...p)), "#3f6a5a");
  }), T.crates(b.x0 + 0.95, b.y1 + 0.12, "#7a5a3a")];
}

Object.assign(Town, { bank, library, press, fire, black });
})();
