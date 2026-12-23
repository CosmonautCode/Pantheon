// The detailed town models (the user's designs of 2026-12-18), part one: shared props, the
// Anchor, the Kettle, the Clinic, the Watch House and the Workshop. Part two: model_town2.js.
// Each returns depth-sorted items for a place P (x, y, w, h, door).
(() => {
"use strict";
const E = Eng, K = Kit, H = Houses, BASE = 6;
const box = (P, l = 0.15, t = 0.25, r = 0.15, b = 0.35) => ({ x0: P.x + l, y0: P.y + t, x1: P.x + P.w - r, y1: P.y + P.h - b });
const doorU = (P, b) => P.door[0] + 0.5 - b.x0;

// Something fixed to a wall that stands out from it: drawn with the wall's own frame.
function onWall(b, side, z0, draw) {
  return (ctx) => {
    const f = side === "front" ? E.box(b.x0, b.y0, z0, b.x1, b.y1, z0 + 1, "#000000")[0] : E.box(b.x0, b.y0, z0, b.x1, b.y1, z0 + 1, "#000000")[2];
    if (E.visible(f)) draw(ctx, f);
  };
}
// A sloping awning out from the front wall between u0 and u1, striped.
function awning(b, u0, u1, z, out, drop, colours) {
  return K.prop(b.x0 + u0, b.y1, b.x0 + u1, b.y1 + out, (ctx) => {
    const p = [[b.x0 + u0, b.y1, z], [b.x0 + u1, b.y1, z], [b.x0 + u1, b.y1 + out, z - drop], [b.x0 + u0, b.y1 + out, z - drop]];
    const f = E.face(p, p[0], [1, 0, 0], [0, out, -drop], [b.x0 + u0, b.y1 - 1, z - 3], colours[0]);
    if (!E.visible(f)) return;
    E.poly(ctx, p.map((q) => E.S(...q)), E.lit(f, colours[0]));
    for (let u = 0, k = 0; u < u1 - u0; u += 0.16, k++) if (k % 2) E.rect(ctx, f, u, 0, Math.min(u1 - u0, u + 0.16), 1, colours[1]);
    window.Snow?.cover(ctx, f);
    for (let u = 0; u < u1 - u0; u += 0.08) {  // a scalloped valance
      const a = E.S(b.x0 + u0 + u, b.y1 + out, z - drop), c = E.S(b.x0 + u0 + u + 0.08, b.y1 + out, z - drop), m = E.S(b.x0 + u0 + u + 0.04, b.y1 + out, z - drop - 1.6);
      E.poly(ctx, [a, c, m], E.lit(f, colours[Math.round(u / 0.16) % 2]));
    }
  });
}
function table(x, y, top, umbrella) {
  return K.prop(x - 0.15, y - 0.15, x + 0.15, y + 0.15, (ctx) => {
    E.cylinder(ctx, x, y, BASE, BASE + 4.5, 0.025, "#3a3a3a");
    E.cylinder(ctx, x, y, BASE + 4.5, BASE + 5, 0.15, top);
    for (const [dx, dy] of [[-0.22, 0], [0.22, 0]]) E.drawFaces(ctx, E.box(x + dx - 0.05, y + dy - 0.05, BASE, x + dx + 0.05, y + dy + 0.05, BASE + 3, "#5a3b22"));
    if (!umbrella) return;
    E.cylinder(ctx, x, y, BASE + 5, BASE + 16, 0.012, "#dddddd");
    const z = Iso.Cam.zoom, [sx, sy] = E.S(x, y, BASE + 16), R = 0.32 * E.KU * z;
    for (let i = 0; i < 8; i++) {
      const a0 = Math.PI + (i / 8) * Math.PI, a1 = Math.PI + ((i + 1) / 8) * Math.PI;
      E.poly(ctx, [[sx, sy - 3 * z], [sx + Math.cos(a0) * R, sy + Math.sin(a0) * R * -0.3 + 2 * z], [sx + Math.cos(a1) * R, sy + Math.sin(a1) * R * -0.3 + 2 * z]], i % 2 ? umbrella : "#f4f0e6");
    }
    const d = window.Snow?.level() || 0;
    if (d) {  // snow lying on the canopy, thicker towards its peak
      const r = R * (0.55 + 0.35 * d), pts = [[sx, sy - 3.6 * z]];
      for (let i = 0; i <= 8; i++) { const a = Math.PI + (i / 8) * Math.PI; pts.push([sx + Math.cos(a) * r, sy + Math.sin(a) * r * -0.3 + (1.2 - 0.6 * (i % 2)) * z]); }
      E.poly(ctx, pts, "#f3f7fc");
    }
  });
}
function barrels(x, y, n = 2) {
  return K.prop(x, y, x + 0.36 * n, y + 0.36, (ctx) => { for (let i = 0; i < n; i++) H.barrel(ctx, x + 0.18 + i * 0.32, y + 0.18); });
}
function crates(x, y, colour = "#9a7650") {
  return K.prop(x, y, x + 0.5, y + 0.3, (ctx) => {
    for (const [dx, z0] of [[0, 0], [0.24, 0], [0.1, 4.5]]) E.drawFaces(ctx, E.box(x + dx, y, BASE + z0, x + dx + 0.24, y + 0.26, BASE + z0 + 4.5, colour, {
      s: (g, f, w) => { E.line(g, f, 0, 0, w, 4.5, "#6e5236", 0.4); E.line(g, f, 0, 2.2, w, 2.2, "#6e5236", 0.4); },
      e: (g, f, w) => E.line(g, f, 0, 2.2, w, 2.2, "#6e5236", 0.4),
    }));
  });
}

// ---- The Anchor: a two-storey tavern, stone below and timber above, with a hanging sign.
function tavern(P) {
  const b = box(P), u = doorU(P, b);
  return [K.body({ ...b, h: 26, wall: "#e6dcc6",
    walls(c, f, len, h, side) {
      K.rubble(c, f, len, 11, "#b0a48e");
      K.band(c, f, len, 11, 11.8, "#4a3324");
      for (let x = 0; x <= len + 0.01; x += len / Math.round(len / 0.6)) E.line(c, f, x, 11.8, x, h, "#4a3324", 1.2);
      E.line(c, f, 0, h - 0.4, len, h - 0.4, "#4a3324", 1.4);
      const n = Math.max(1, Math.round(len / 0.9));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        K.window(c, f, uu, 15.5, 22, 0.2, { frame: "#2e4a3a", bars: "grid", sill: "#4a3324" });
        if (side === "front" && Math.abs(uu - u) < 0.5) continue;
        K.window(c, f, uu, 3.5, 9, 0.24, { frame: "#2e4a3a", bars: "grid", sill: "#8a7e6a" });
      }
      if (side === "front") { K.door(c, f, u, 0.24, 9.4, { colour: "#2e4a3a", frame: "#4a3324", transom: true }); K.sign(c, f, u, 12.6, "THE ANCHOR", 1.8, "#2e4a3a", "#e8c86a", 0.85, "#4a3324"); }
    },
    roof: { type: "gable", axis: "x", rise: 13, o: 0.2, colour: "#55606a", kind: "slate" },
    after(ctx, r) {
      E.drawFaces(ctx, E.box(r.x1 - 0.7, (r.y0 + r.y1) / 2 - 0.18, r.zr - 6, r.x1 - 0.36, (r.y0 + r.y1) / 2 + 0.18, r.zr + 6, "#8a7e6a"));
      E.drawFaces(ctx, E.box(r.x1 - 0.74, (r.y0 + r.y1) / 2 - 0.22, r.zr + 6, r.x1 - 0.32, (r.y0 + r.y1) / 2 + 0.22, r.zr + 7.2, "#6a5e4a"));
      onWall(b, "front", BASE, (g, f) => {   // the hanging sign on its bracket
        const at = (dx, dz) => E.S(b.x0 + u + 0.75, b.y1 + dx, BASE + dz);
        g.strokeStyle = "#1e1e1e"; g.lineWidth = Math.max(0.6, 0.6 * Iso.Cam.zoom);
        g.beginPath(); g.moveTo(...at(0, 15)); g.lineTo(...at(0.5, 15)); g.stroke();
        const q = [at(0.12, 14.4), at(0.48, 14.4), at(0.48, 8.6), at(0.12, 8.6)];
        E.poly(g, q, "#2e4a3a"); E.stroke(g, [...q, q[0]], "#c9a24a", 0.5);
        const [mx, my] = E.S(b.x0 + u + 0.75, b.y1 + 0.3, BASE + 11.5), z = Iso.Cam.zoom;
        g.strokeStyle = "#e8c86a"; g.lineWidth = Math.max(0.6, 0.7 * z);
        g.beginPath(); g.moveTo(mx, my - 2.4 * z); g.lineTo(mx, my + 2 * z); g.moveTo(mx - 1.2 * z, my - 1.4 * z); g.lineTo(mx + 1.2 * z, my - 1.4 * z);
        g.moveTo(mx - 1.8 * z, my + 0.6 * z); g.quadraticCurveTo(mx, my + 3.4 * z, mx + 1.8 * z, my + 0.6 * z); g.stroke();
      })(ctx);
    },
  }), barrels(b.x0 + 0.1, b.y1 + 0.05, 2), K.bench(b.x1 - 1.3, b.y1 + 0.1, "#5a3b22"), K.lampPost(b.x1 - 0.1, b.y1 + 0.2, 18)];
}
// The tavern's chimney top, where its smoke rises (models.js).
function tavernSmoke(P) {
  const b = box(P);
  return [[b.x1 - 0.53, (b.y0 + b.y1) / 2, BASE + 26 + 13 + 7.2]];
}

// ---- The Kettle: a cafe with big windows, a striped awning, tables and a chalkboard.
function cafe(P) {
  const b = box(P, 0.15, 0.2, 0.15, 0.7), u = doorU(P, b);
  const items = [K.body({ ...b, h: 18, wall: "#f2e6cc",
    walls(c, f, len, h, side) {
      K.band(c, f, len, 0, 2.2, "#6b3a2a"); K.boards(c, f, len, h, "#f2e6cc", 1.6);
      if (side === "front") {
        for (const [a, z] of [[0.25, u - 0.4], [u + 0.4, len - 0.25]]) {
          E.rect(c, f, a, 2.2, z, 12.2, "#6b3a2a");
          H.pane(c, f, a + 0.06, 2.6, z - 0.06, 11.8, "#6b3a2a", "none");
          for (let x = a + (z - a) / 3; x < z - 0.05; x += (z - a) / 3) E.line(c, f, x, 2.6, x, 11.8, "#6b3a2a", 0.6);
        }
        K.door(c, f, u, 0.22, 10.5, { colour: "#6b3a2a", frame: "#6b3a2a", transom: true });
        K.sign(c, f, len / 2, 14.9, "THE KETTLE", 1.8, "#6b3a2a", "#f7e6b8", 1.1, "#3a2016");
      } else {
        const n = Math.max(1, Math.round(len / 1.0));
        for (let i = 0; i < n; i++) K.window(c, f, (len * (i + 0.5)) / n, 6, 13, 0.2, { frame: "#6b3a2a", shutter: "#c0503a" });
      }
    },
    roof: { type: "gable", axis: "x", rise: 11, o: 0.18, colour: "#c3603e", kind: "tile" },
  })];
  items.push(awning(b, 0.2, u - 0.35, BASE + 14, 0.32, 2.4, ["#c0392b", "#f4efe4"]), awning(b, u + 0.35, b.x1 - b.x0 - 0.2, BASE + 14, 0.32, 2.4, ["#c0392b", "#f4efe4"]));
  items.push(table(b.x0 + 0.7, b.y1 + 0.75, "#e8e2d4", "#2e8a6a"), table(b.x1 - 0.8, b.y1 + 0.75, "#e8e2d4", "#c0392b"));
  items.push(K.prop(b.x0 + u + 0.45, b.y1 + 0.45, b.x0 + u + 0.6, b.y1 + 0.55, (ctx) => {
    const x = b.x0 + u + 0.5, y = b.y1 + 0.5, f = E.face([[x - 0.15, y, BASE], [x + 0.15, y, BASE], [x + 0.15, y - 0.08, BASE + 7], [x - 0.15, y - 0.08, BASE + 7]], [x - 0.15, y, BASE], [1, 0, 0], [0, -0.08 / 7, 1], [x, y - 1, BASE], "#2a2a2a");
    E.drawFaces(ctx, [f]); E.rect(ctx, f, 0.02, 0.6, 0.28, 6.4, "#2f3a33");
    if (E.visible(f)) { E.label(ctx, f, 0.15, 4.4, "TEA", 1.3, "#f4f0e6", "700", "Segoe UI, sans-serif"); E.label(ctx, f, 0.15, 2.2, "CAKE", 1.1, "#f2c94c", "700", "Segoe UI, sans-serif"); }
  }));
  return items;
}

// ---- The Clinic: white render, a teal band, a lit green cross, a canopy and a ramp.
function clinic(P) {
  const b = box(P, 0.2, 0.25, 0.2, 0.55), u = doorU(P, b);
  const items = [K.body({ ...b, h: 20, wall: "#f6f6f2", plinth: { h: 1.5, colour: "#b8c0c4" },
    walls(c, f, len, h, side) {
      K.band(c, f, len, h - 4, h - 2.6, "#2f9a92");
      const n = Math.max(1, Math.round(len / 0.85));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        if (side === "front" && Math.abs(uu - u) < 0.55) continue;
        K.window(c, f, uu, 5, 13, 0.22, { frame: "#dfe6ea", bars: "sash", sill: "#c9d1d5" });
      }
      if (side === "front") {
        E.rect(c, f, u - 0.42, 0, u + 0.42, 12.5, "#c9d1d5");
        H.pane(c, f, u - 0.38, 0.2, u + 0.38, 12, "#9aa6ac", "none");
        E.line(c, f, u, 0.2, u, 12, "#9aa6ac", 0.7);
        K.sign(c, f, u, h - 2.2, "CLINIC", 1.7, "#ffffff", "#2f9a92", 0.7, "#2f9a92");
        for (const [a, bb, cc, d] of [[-0.06, 14.6, 0.06, 18.4], [-0.2, 15.9, 0.2, 17.1]]) E.glass(c, f, [[len - 0.5 + a, bb], [len - 0.5 + cc, bb], [len - 0.5 + cc, d], [len - 0.5 + a, d]], "#2fae5a", "#5cff8a");
      }
    },
    roof: { type: "flat", colour: "#a8b0b4", par: "#f6f6f2", parH: 1.8 },
    after(ctx, r) { E.drawFaces(ctx, E.box(r.x0 + 0.5, r.y0 + 0.3, r.zt, r.x0 + 1.1, r.y0 + 0.8, r.zt + 2.6, "#c9cfd3")); },
  })];
  items.push(K.prop(b.x0 + u - 0.6, b.y1, b.x0 + u + 0.6, b.y1 + 0.45, (ctx) => {   // the canopy on two posts
    for (const dx of [-0.52, 0.52]) E.cylinder(ctx, b.x0 + u + dx, b.y1 + 0.4, BASE, BASE + 14, 0.03, "#9aa6ac");
    E.drawFaces(ctx, E.box(b.x0 + u - 0.62, b.y1, BASE + 14, b.x0 + u + 0.62, b.y1 + 0.46, BASE + 15.2, "#2f9a92"));
  }));
  items.push(K.prop(b.x1 - 1.4, b.y1, b.x1 - 0.7, b.y1 + 0.3, (ctx) => {   // a ramp
    const p = [[b.x1 - 1.4, b.y1 + 0.3, BASE], [b.x1 - 0.7, b.y1 + 0.3, BASE + 1.5], [b.x1 - 0.7, b.y1, BASE + 1.5], [b.x1 - 1.4, b.y1, BASE]];
    E.poly(ctx, p.map((q) => E.S(...q)), "#c9d1d5");
    E.stroke(ctx, [E.S(b.x1 - 1.4, b.y1 + 0.3, BASE + 5), E.S(b.x1 - 0.7, b.y1 + 0.3, BASE + 6.5)], "#7a868c", 0.5);
  }));
  items.push(K.bench(b.x0 + 0.3, b.y1 + 0.15), K.shrub(b.x1 - 0.3, b.y1 + 0.3));
  return items;
}

// ---- The Watch House: grey stone, barred windows, a blue lamp and a flagpole.
function watch(P) {
  const b = box(P), u = doorU(P, b);
  return [K.body({ ...b, h: 20, wall: "#a9a8a2", plinth: { h: 1.8, colour: "#7e7d78" },
    walls(c, f, len, h, side) {
      K.ashlar(c, f, len, h, "#a9a8a2", 2.2, 0.36); H.quoins(c, f, len, h, "#c9c8c2", 0.16);
      const n = Math.max(1, Math.round(len / 1.0));
      for (let i = 0; i < n; i++) {
        const uu = (len * (i + 0.5)) / n;
        if (side === "front" && Math.abs(uu - u) < 0.5) continue;
        K.window(c, f, uu, 6, 14, 0.2, { frame: "#e6e4de", bars: "none", iron: true, lintel: "#c9c8c2" });
      }
      if (side === "front") {
        K.door(c, f, u, 0.26, 11, { colour: "#1f3a6a", frame: "#c9c8c2", double: true });
        K.sign(c, f, u, 13.6, "WATCH HOUSE", 1.5, "#1f3a6a", "#f2f2f2", 0.8, "#c9c8c2");
        E.rect(c, f, u - 0.08, 16.4, u + 0.08, 16.8, "#2a2a2a");
        E.glass(c, f, [[u - 0.1, 16.8], [u + 0.1, 16.8], [u + 0.1, 18.6], [u - 0.1, 18.6]], "#3a62c8", "#6fa0ff");
      }
    },
    roof: { type: "gable", axis: "x", rise: 10, o: 0.15, colour: "#4f5a66", kind: "slate" },
  }), K.prop(b.x1 + 0.05, b.y1 - 0.1, b.x1 + 0.15, b.y1, (ctx) => {
    const [bx, by] = E.S(b.x1 + 0.1, b.y1 - 0.05, BASE), z = Iso.Cam.zoom;
    ctx.strokeStyle = "#cfd2d6"; ctx.lineWidth = Math.max(0.6, 0.8 * z); ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(bx, by - 46 * z); ctx.stroke();
  }), K.lampPost(b.x0 + 0.2, b.y1 + 0.25, 18)];
}

// The Watch House flag, the island's own colours, waving live on its pole (models.js).
function flag(ctx, P, now, world) {
  const b = box(P), [bx, by] = E.S(b.x1 + 0.1, b.y1 - 0.05, BASE), z = Iso.Cam.zoom;
  Banners.flag(ctx, bx, by - 46 * z, z, now, world);
}

// ---- The Workshop: a corrugated shed, a sliding door, a vent and pallets.
function workshop(P) {
  const b = box(P, 0.15, 0.25, 0.15, 0.45), u = doorU(P, b);
  return [K.body({ ...b, h: 18, wall: "#6f8596", plinth: { h: 1.6, colour: "#8d8a84" },
    walls(c, f, len, h, side) {
      K.ribs(c, f, len, h, "#6f8596");
      if (side === "front") {
        E.rect(c, f, u - 0.75, 0, u + 0.75, 14, "#4a5a66");
        for (let v = 1; v < 14; v += 1.2) E.line(c, f, u - 0.72, v, u + 0.72, v, "#3a4852", 0.5);
        E.rect(c, f, u - 0.75, 14, u + 0.75, 14.6, "#f2c230");
        K.window(c, f, 0.55, 7, 13, 0.3, { frame: "#3a4852", bars: "grid", sill: false });
        K.window(c, f, len - 0.55, 7, 13, 0.3, { frame: "#3a4852", bars: "grid", sill: false });
        E.oval(c, f, u + 1.25, 15.5, 0.2, 2.2, "#f2c230", 16); E.oval(c, f, u + 1.25, 15.5, 0.09, 1, "#6f8596", 12);
        for (let k = 0; k < 8; k++) { const a = (k / 8) * Math.PI * 2; E.oval(c, f, u + 1.25 + Math.cos(a) * 0.22, 15.5 + Math.sin(a) * 2.4, 0.04, 0.45, "#f2c230", 6); }
        K.sign(c, f, u, 15.4, "WORKSHOP", 1.6, "#2a3440", "#f2c230", 0.65, "#f2c230");
      } else for (let i = 0; i < Math.round(len / 1.2); i++) K.window(c, f, (len * (i + 0.5)) / Math.round(len / 1.2), 8, 14, 0.24, { frame: "#3a4852", bars: "grid", sill: false });
    },
    roof: { type: "gable", axis: "x", rise: 8, o: 0.12, colour: "#8e9aa2", kind: "metal" },
    after(ctx, r) {
      const ym = (r.y0 + r.y1) / 2;
      E.cylinder(ctx, r.x1 - 0.8, ym - 0.3, r.zr - 3, r.zr + 9, 0.1, "#a8b0b6");
      E.cylinder(ctx, r.x1 - 0.8, ym - 0.3, r.zr + 9, r.zr + 10.5, 0.16, "#7a8288");
    },
  }), crates(b.x0 + 0.15, b.y1 + 0.08), K.prop(b.x1 - 0.9, b.y1 + 0.08, b.x1 - 0.3, b.y1 + 0.38, (ctx) => {
    for (let k = 0; k < 3; k++) E.drawFaces(ctx, E.box(b.x1 - 0.9, b.y1 + 0.08, BASE + k * 1.2, b.x1 - 0.3, b.y1 + 0.38, BASE + k * 1.2 + 0.9, "#b08a5a", { s: (g, f, w) => { for (let uu = 0.05; uu < w; uu += 0.12) E.line(g, f, uu, 0, uu, 0.9, "#7a5a36", 0.3); } }));
  })];
}

window.Town = { box, doorU, onWall, awning, table, barrels, crates, tavern, tavernSmoke, cafe, clinic, watch,
  flag, workshop };
})();
