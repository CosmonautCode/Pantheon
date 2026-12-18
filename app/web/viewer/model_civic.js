// The detailed civic models (the user's designs of 2026-12-18): the Government Hall, the Statue
// of Themis and the Radio Station. The Hall's flag waves live over its cached image (flag).
(() => {
"use strict";
const E = Eng, K = Kit, BASE = 6;
const MARBLE = "#efe9dc", STONE = "#d6cdb9";

// ---- the Government Hall (7 x 3): a stepped podium, a marble hall with a portico of six
// columns and a pediment, banners, bronze doors, and a gilded dome with a lantern and flag.
function hall(P) {
  const x0 = P.x + 0.1, y0 = P.y + 0.1, x1 = P.x + P.w - 0.1, y1 = P.y + P.h - 0.05;
  const steps = [0, 1, 2].map((i) => [x0 + i * 0.12, y0 + i * 0.08, x1 - i * 0.12, y1 - i * 0.12, BASE + i * 1.3, BASE + (i + 1) * 1.3]);
  const top = BASE + 3.9, cy1 = y1 - 1.05, px0 = x0 + 2.0, px1 = x1 - 2.0;
  const podium = [-1e9, (ctx) => steps.forEach(([a, b, c, d, z0, z1]) => E.drawFaces(ctx, E.box(a, b, z0, c, d, z1, STONE, {
    s: (g, f, w) => E.line(g, f, 0, 1.2, w, 1.2, E.shade(STONE, 0.8), 0.3),
    top: (g, f) => { for (let u = 0.25; u < c - a; u += 0.35) E.line(g, f, u, 0, u, d - b, E.shade(STONE, 0.9), 0.25); },
  })))];
  const wallH = 22;
  const cella = K.body({
    x0: x0 + 0.45, y0: y0 + 0.35, x1: x1 - 0.45, y1: cy1, z0: top, h: wallH, wall: MARBLE,
    walls(c, f, len, h, side) {
      K.ashlar(c, f, len, h, MARBLE, 2.6, 0.55);
      K.band(c, f, len, 0, 1.4, E.shade(MARBLE, 0.88));
      K.band(c, f, len, h - 2.4, h, E.shade(MARBLE, 0.93));
      K.pilasters(c, f, len, h - 2.4, E.shade(MARBLE, 1.03), 1.0, 0.1);
      const n = Math.max(1, Math.round(len / 1.0));
      for (let i = 0; i < n; i++) {
        const u = (len * (i + 0.5)) / n;
        if (side === "front" && Math.abs(u - len / 2) < 1.4) continue;
        K.window(c, f, u, 5, 16, 0.17, { arch: true, frame: "#f7f4ec", sill: E.shade(MARBLE, 0.85) });
      }
      if (side === "front") {
        K.door(c, f, len / 2, 0.36, 13, { colour: "#7a5a2a", frame: "#c9b98f", double: true, transom: true });
        for (const s of [-1, 1]) {  // two long banners beside the portico
          const u = len / 2 + s * 1.15;
          E.rect(c, f, u - 0.16, 6.5, u + 0.16, h - 3.2, "#9c2b2b");
          E.shape(c, f, [[u - 0.16, 6.5], [u, 5.2], [u + 0.16, 6.5]], "#9c2b2b");
          E.oval(c, f, u, h - 7.5, 0.09, 1.6, "#e2b84a", 12);
          E.line(c, f, u - 0.2, h - 3.2, u + 0.2, h - 3.2, "#5b4a2a", 0.7);
        }
      }
    },
    roof: { type: "gable", axis: "x", rise: 7, o: 0.1, colour: "#7d8a8c", kind: "slate", verge: MARBLE, eave: MARBLE },
    after(ctx, r) { dome(ctx, (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2, r.zr - 2); },
  });
  const ztop = top + wallH;
  const portico = K.prop(px0, cy1, px1, y1 - 0.2, (ctx) => {
    const cols = 6, yy = y1 - 0.45;
    for (let i = 0; i < cols; i++) E.column(ctx, px0 + 0.18 + ((px1 - px0 - 0.36) * i) / (cols - 1), yy, top, ztop, 0.11, MARBLE);
    E.drawFaces(ctx, E.box(px0 - 0.05, cy1, ztop, px1 + 0.05, y1 - 0.25, ztop + 3.2, MARBLE, {
      s: (g, f, w) => { E.rect(g, f, 0, 0, w, 0.7, E.shade(MARBLE, 0.85)); E.label(g, f, w / 2, 0.9, "HALL OF THE REPUBLIC", 1.9, "#5a4a2a"); },
      e: (g, f, w) => E.rect(g, f, 0, 0, w, 0.7, E.shade(MARBLE, 0.85)),
      w: (g, f, w) => E.rect(g, f, 0, 0, w, 0.7, E.shade(MARBLE, 0.85)),
    }));
    const p = E.gable(px0 - 0.05, cy1 - 0.3, px1 + 0.05, y1 - 0.25, ztop + 3.2, ztop + 10, 0.08, "#7d8a8c", MARBLE, {
      slope: K.tiles("slate"),
      end: (g, f, w, h) => {
        E.shape(g, f, [[0.12, 0.5], [w - 0.12, 0.5], [w / 2, h - 0.8]], E.shade(MARBLE, 0.9));
        E.oval(g, f, w / 2, h * 0.36, 0.34, 2.2, "#e2c46a", 16);          // the scales of justice
        E.line(g, f, w / 2 - 0.26, h * 0.42, w / 2 + 0.26, h * 0.42, "#8a6a2a", 0.5);
        E.line(g, f, w / 2, h * 0.2, w / 2, h * 0.52, "#8a6a2a", 0.5);
      },
    }, "y");
    E.drawFaces(ctx, p.ends); E.drawFaces(ctx, p.slopes); Houses.roofEdges(ctx, p, MARBLE, "#5f6a6c", MARBLE);
  });
  return [podium, cella, portico, K.lampPost(x0 + 0.25, y1 + 0.1, 22), K.lampPost(x1 - 0.25, y1 + 0.1, 22),
    urn(px0 - 0.3, y1 - 0.1), urn(px1 + 0.3, y1 - 0.1)];
}
// The Hall's flag on its pole above the dome's lantern, the island's own colours (Banners).
function flag(ctx, P, now, world) {
  const x = P.x + P.w / 2, y = (P.y + 0.45 + P.y + P.h - 1.1) / 2, zm = Iso.Cam.zoom;  // the dome's centre
  const DH = 0.8 * E.KU * 0.9 * 1.05, [fx, fy] = E.S(x, y, BASE + 3.9 + 22 + 7 - 2 + 10.2 + DH + 4);
  ctx.strokeStyle = "#3a3a3a"; ctx.lineWidth = Math.max(0.6, 0.5 * zm);
  ctx.beginPath(); ctx.moveTo(fx, fy - 2 * zm); ctx.lineTo(fx, fy - 20 * zm); ctx.stroke();
  Banners.flag(ctx, fx, fy - 20 * zm, zm, now, world, 1.2);
}
function urn(x, y) {
  return K.prop(x - 0.12, y - 0.12, x + 0.12, y + 0.12, (ctx) => {
    E.cylinder(ctx, x, y, BASE + 3.9, BASE + 6.5, 0.12, STONE);
    E.cylinder(ctx, x, y, BASE + 6.5, BASE + 8.5, 0.16, "#c9bfa8");
    const z = Iso.Cam.zoom, [sx, sy] = E.S(x, y, BASE + 9);
    for (let i = 0; i < 6; i++) { ctx.fillStyle = i % 2 ? "#4f8a3a" : "#c8327f"; ctx.beginPath(); ctx.ellipse(sx + (i - 2.5) * 1.1 * z, sy - Math.abs(i - 2.5) * -0.4 * z - 1.5 * z, 1.4 * z, 1.2 * z, 0, 0, 7); ctx.fill(); }
  });
}
function dome(ctx, x, y, z0) {
  const zm = Iso.Cam.zoom;
  E.cylinder(ctx, x, y, z0, z0 + 9, 0.78, MARBLE);
  const [bx, by] = E.S(x, y, z0 + 4.5), rx = 0.78 * E.KU * zm * 0.9;
  for (let k = -3; k <= 3; k++) {  // the drum's windows, on its near half
    const t = k / 4, wx = bx + Math.sin(t * Math.PI / 2) * rx * 0.92, ww = 1.6 * zm * Math.cos(t * Math.PI / 2);
    const pts = [[wx - ww / 2, by + 3 * zm], [wx + ww / 2, by + 3 * zm], [wx + ww / 2, by - 3 * zm], [wx - ww / 2, by - 3 * zm]];
    E.emit(ctx, pts, "#4a5a6a", "#ffd27a");
  }
  E.cylinder(ctx, x, y, z0 + 9, z0 + 10.2, 0.86, E.shade(MARBLE, 0.92));
  const [cx, cy] = E.S(x, y, z0 + 10.2), R = 0.8 * E.KU * zm * 0.9;
  const g = ctx.createLinearGradient(cx - R, 0, cx + R, 0);
  g.addColorStop(0, "#f2d27a"); g.addColorStop(0.35, "#e3b748"); g.addColorStop(1, "#9c7424");
  ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(cx, cy, R, R * 1.05, 0, Math.PI, 0); ctx.ellipse(cx, cy, R, R * 0.5, 0, 0, Math.PI); ctx.fill();
  ctx.strokeStyle = "rgba(120,86,24,0.75)"; ctx.lineWidth = Math.max(0.5, 0.4 * zm);
  for (const k of [-0.66, -0.33, 0, 0.33, 0.66]) { ctx.beginPath(); ctx.moveTo(cx + k * R, cy + Math.sqrt(1 - k * k) * R * 0.5); ctx.quadraticCurveTo(cx + k * R, cy - R * 0.85, cx, cy - R * 1.05); ctx.stroke(); }
  const DH = 0.8 * E.KU * 0.9 * 1.05;
  E.cylinder(ctx, x, y, z0 + 10.2 + DH - 1, z0 + 10.2 + DH + 4, 0.16, MARBLE, "#e3b748");
  const [fx, fy] = E.S(x, y, z0 + 10.2 + DH + 4);
  ctx.fillStyle = "#e3b748"; ctx.beginPath(); ctx.arc(fx, fy - 1 * zm, 1.2 * zm, 0, 7); ctx.fill();
}

// ---- the Statue of Themis (3 x 2): a paved plaza with flower beds, a two-tier plinth with her
// name, and the marble figure: robed, blindfolded, scales raised, sword lowered.
function statue(P) {
  const cx = P.x + P.w / 2, cy = P.y + P.h / 2, x0 = P.x + 0.05, y0 = P.y + 0.05, x1 = P.x + P.w - 0.05, y1 = P.y + P.h - 0.05;
  const plaza = [-1e9, (ctx) => E.drawFaces(ctx, E.box(x0, y0, BASE, x1, y1, BASE + 0.8, "#cfc6b2", {
    top: (g, f) => { for (let u = 0.2; u < x1 - x0; u += 0.2) E.line(g, f, u, 0, u, y1 - y0, "#b3a88f", 0.25); for (let v = 0.2; v < y1 - y0; v += 0.2) E.line(g, f, 0, v, x1 - x0, v, "#b3a88f", 0.25); },
  }))];
  const z1 = BASE + 0.8, z2 = z1 + 4, z3 = z2 + 7;
  const plinth = K.prop(cx - 0.75, cy - 0.55, cx + 0.75, cy + 0.55, (ctx) => {
    E.drawFaces(ctx, E.box(cx - 0.75, cy - 0.55, z1, cx + 0.75, cy + 0.55, z2, "#b3ab98", {
      s: (g, f, w) => { E.rect(g, f, 0, z2 - z1 - 0.8, w, z2 - z1, "#c9c1ad"); E.label(g, f, w / 2, 1.1, "THEMIS", 2.2, "#4a4030"); },
    }));
    E.drawFaces(ctx, E.box(cx - 0.5, cy - 0.38, z2, cx + 0.5, cy + 0.38, z3, "#e9e3d5", {
      s: (g, f, w) => { E.rect(g, f, 0.12, 1, w - 0.12, z3 - z2 - 1, "#ddd5c4"); E.label(g, f, w / 2, 2.6, "JUSTICE FOR ALL", 1.3, "#6a5a3a"); },
      e: (g, f, w) => { E.rect(g, f, 0.1, 1, w - 0.1, z3 - z2 - 1, "#ddd5c4"); wreath(g, f, w / 2, 3.5); },
      w: (g, f, w) => { E.rect(g, f, 0.1, 1, w - 0.1, z3 - z2 - 1, "#ddd5c4"); wreath(g, f, w / 2, 3.5); },
      n: (g, f, w) => E.rect(g, f, 0.12, 1, w - 0.12, z3 - z2 - 1, "#ddd5c4"),
    }));
    E.drawFaces(ctx, E.box(cx - 0.56, cy - 0.44, z3, cx + 0.56, cy + 0.44, z3 + 1, "#f1ece0"));
    const [sx, sy] = E.S(cx, cy, z3 + 1);
    themis(ctx, sx, sy, Iso.Cam.zoom);
  });
  const beds = [[x0 + 0.05, y0 + 0.05], [x1 - 0.45, y0 + 0.05], [x0 + 0.05, y1 - 0.35], [x1 - 0.45, y1 - 0.35]].map(([x, y]) =>
    K.prop(x, y, x + 0.4, y + 0.3, (ctx) => {
      E.drawFaces(ctx, E.box(x, y, BASE + 0.8, x + 0.4, y + 0.3, BASE + 2.2, "#a59c88", { top: (g, f) => { for (let i = 0; i < 12; i++) E.oval(g, f, 0.04 + E.hash(i, x) * 0.32, 0.04 + E.hash(y, i) * 0.22, 0.03, 0.03, ["#c8327f", "#f2c94c", "#f4f0f0", "#4f8a3a"][i % 4], 6); } }));
    }));
  const lights = [[x0 + 0.5, y1 - 0.12], [x1 - 0.5, y1 - 0.12]].map(([x, y]) => K.prop(x - 0.06, y - 0.06, x + 0.06, y + 0.06, (ctx) => {
    E.drawFaces(ctx, E.box(x - 0.05, y - 0.05, BASE + 0.8, x + 0.05, y + 0.05, BASE + 3.4, "#3a3a40"));
    E.lamp(ctx, x, y, BASE + 3.8, 0.9, "#e8dfb8", "#ffe39a");
  }));
  return [plaza, plinth, ...beds, ...lights];
}
function wreath(g, f, u, v) {
  for (let i = 0; i < 12; i++) { const a = Math.PI * (0.15 + (i / 11) * 0.7) + Math.PI; E.oval(g, f, u + Math.cos(a) * 0.16, v + 1.6 + Math.sin(a) * 1.8, 0.03, 0.4, "#9a9a80", 6); }
}
// The figure, in screen space at her feet (sx, sy); about 38 px tall at zoom 1.
function themis(ctx, sx, sy, z) {
  const M = (x, y) => [sx + x * z, sy + y * z];
  const fill = (pts, c) => { ctx.beginPath(); ctx.moveTo(...M(...pts[0])); for (const p of pts.slice(1)) ctx.lineTo(...M(...p)); ctx.closePath(); ctx.fillStyle = c; ctx.fill(); ctx.strokeStyle = "rgba(110,100,85,0.55)"; ctx.lineWidth = Math.max(0.5, 0.35 * z); ctx.stroke(); };
  const g = ctx.createLinearGradient(sx - 7 * z, 0, sx + 7 * z, 0);
  g.addColorStop(0, "#fbf8f1"); g.addColorStop(0.45, "#ece6d8"); g.addColorStop(1, "#b9b1a0");
  // the sword, down at her right side
  fill([[5.6, -19.6], [6.4, -19.6], [6.2, -3], [6, -1.6], [5.8, -3]], "#d8d6d0");
  fill([[4.2, -20.2], [7.8, -20.2], [7.8, -19.4], [4.2, -19.4]], "#c9a24a");
  // the robe: wide at the hem, folds falling from the waist
  fill([[-3.4, -21], [3.4, -21], [5.2, -6], [6.2, -0.4], [3, 0], [0, -0.6], [-3, 0], [-6.4, -0.4], [-5.4, -6]], g);
  ctx.strokeStyle = "rgba(140,130,110,0.6)"; ctx.lineWidth = Math.max(0.5, 0.4 * z);
  for (const [a, b] of [[-2.2, -4.6], [-0.6, -1.4], [1, 1.6], [2.4, 4.2]]) { ctx.beginPath(); ctx.moveTo(...M(a, -20)); ctx.quadraticCurveTo(...M((a + b) / 2 - 0.6, -10), ...M(b, -0.6)); ctx.stroke(); }
  fill([[-3.6, -28.5], [3.6, -28.5], [3.4, -21], [-3.4, -21]], g);                 // the bodice
  fill([[-3.6, -28.5], [1, -21.5], [3.4, -21], [-1.2, -28.5]], "rgba(225,218,202,0.9)");  // a sash
  fill([[-0.9, -29.8], [0.9, -29.8], [0.8, -28.2], [-0.8, -28.2]], "#efe9dc");      // the neck
  ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(...M(0, -32), 2.6 * z, 2.8 * z, 0, 0, 7); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#e4ddcc"; ctx.beginPath(); ctx.ellipse(...M(-0.4, -34.2), 2.7 * z, 1.4 * z, -0.2, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.ellipse(...M(-2.2, -33.6), 1.3 * z, 1.3 * z, 0, 0, 7); ctx.fill();                       // the bun
  fill([[-2.7, -32.8], [2.7, -32.8], [2.7, -31.6], [-2.7, -31.6]], "#d2cab8");      // the blindfold
  fill([[-2.7, -32.6], [-4.4, -31.2], [-4, -30.6], [-2.7, -31.8]], "#d2cab8");
  // the right arm down to the sword's grip; the left arm raised with the scales
  fill([[3, -28.2], [4.4, -27.6], [6.4, -20.4], [5.2, -20]], g);
  fill([[-3, -28.2], [-4.4, -28.4], [-7.4, -33.6], [-6.2, -34.4]], g);
  ctx.strokeStyle = "#b8923a"; ctx.lineWidth = Math.max(0.6, 0.55 * z);
  ctx.beginPath(); ctx.moveTo(...M(-6.8, -34.4)); ctx.lineTo(...M(-6.8, -37.6)); ctx.moveTo(...M(-11.8, -37.2)); ctx.lineTo(...M(-1.8, -37.2)); ctx.stroke();
  ctx.lineWidth = Math.max(0.4, 0.3 * z);
  for (const x of [-11.8, -1.8]) {
    ctx.beginPath(); ctx.moveTo(...M(x, -37.2)); ctx.lineTo(...M(x - 1.4, -32.4)); ctx.moveTo(...M(x, -37.2)); ctx.lineTo(...M(x + 1.4, -32.4)); ctx.stroke();
    ctx.fillStyle = "#d8b04a"; ctx.beginPath(); ctx.ellipse(...M(x, -32.4), 1.7 * z, 0.8 * z, 0, 0, Math.PI); ctx.fill();
  }
}

// ---- the Radio Station (4 x 3): a brick studio with a flat roof, a dish and an ON AIR light,
// and a red and white lattice mast with guy wires and aviation lights, inside a fence.
function radio(P) {
  const x0 = P.x + 0.15, y0 = P.y + 0.3, x1 = P.x + 2.55, y1 = P.y + P.h - 0.3, mx = P.x + P.w - 0.75, my = P.y + 0.95;
  const studio = K.body({
    x0, y0, x1, y1, h: 17, wall: "#a85a44",
    walls(c, f, len, h, side) {
      K.brick(c, f, len, h, "#d9c2b0");
      K.band(c, f, len, h - 3, h, "#e9e4da"); K.band(c, f, len, 0, 1.1, "#7a6a5a");
      const wins = side === "front" ? [0.45, len - 0.45] : [len / 2];
      for (const u of wins) {
        K.window(c, f, u, 5, 11.5, 0.24, { bars: "none", frame: "#e9e4da", sill: "#e9e4da" });
        for (let v = 6; v < 11; v += 0.7) E.line(c, f, u - 0.19, v, u + 0.19, v, "#d8d4c8", 0.3);   // blinds
      }
      if (side === "front") {
        K.door(c, f, len / 2, 0.22, 10.5, { colour: "#2f4a62", frame: "#e9e4da", transom: true });
        E.rect(c, f, len / 2 - 0.42, h - 2.6, len / 2 + 0.42, h - 0.4, "#24303c");
        E.label(c, f, len / 2, h - 2.1, "RADIO 101.7", 1.6, "#f4f0e6", "800", "Segoe UI, sans-serif");
        E.rect(c, f, len / 2 + 0.3, 12.2, len / 2 + 0.62, 13.8, "#3a1414");
        E.glass(c, f, [[len / 2 + 0.33, 12.4], [len / 2 + 0.59, 12.4], [len / 2 + 0.59, 13.6], [len / 2 + 0.33, 13.6]], "#d9443a", "#ff5a4a");
        E.label(c, f, len / 2 + 0.46, 12.65, "ON AIR", 0.75, "#fff3ec", "800", "Segoe UI, sans-serif");
      }
    },
    roof: { type: "flat", colour: "#7c7a76", par: "#e9e4da", parH: 1.6 },
    after(ctx, r) {
      E.drawFaces(ctx, E.box(r.x0 + 0.3, r.y0 + 0.3, r.zt, r.x0 + 0.75, r.y0 + 0.7, r.zt + 3, "#b9bcc0", { s: (g, f, w) => { for (let u = 0.05; u < w; u += 0.07) E.line(g, f, u, 0.4, u, 2.6, "#8a8e94", 0.3); } }));
    },
  });
  const anchors = [[mx - 0.65, my + 1.35], [mx + 0.6, my + 1.3], [mx + 0.55, my - 0.75]];
  const mastItem = K.prop(mx - 0.25, my - 0.25, mx + 0.25, my + 0.25, (ctx) => {
    E.drawFaces(ctx, E.box(mx - 0.3, my - 0.3, BASE, mx + 0.3, my + 0.3, BASE + 1.5, "#a8a49a"));
    const H = 74, segs = 6;
    for (let k = 0; k < segs; k++) {
      const t0 = k / segs, t1 = (k + 1) / segs, w = (t) => 0.22 - 0.16 * t;
      E.mast(ctx, mx, my, BASE + 1.5 + H * t0, BASE + 1.5 + H * t1, w(t0), w(t1), k % 2 ? "#f2f2ee" : "#c8382c", 2);
    }
    const top = BASE + 1.5 + H;
    const [tx, ty] = E.S(mx, my, top), z = Iso.Cam.zoom;
    ctx.strokeStyle = "#555555"; ctx.lineWidth = Math.max(0.5, 0.4 * z); ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx, ty - 12 * z); ctx.stroke();
    ctx.strokeStyle = "rgba(60,60,60,0.55)";
    for (const [ax, ay] of anchors) { const [gx, gy] = E.S(ax, ay, BASE), [hx, hy] = E.S(mx, my, BASE + 1.5 + H * 0.62); ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(gx, gy); ctx.stroke(); }
    E.lamp(ctx, mx, my, top + 12, 1.3, "#c8382c", "#ff4a3a");
    E.lamp(ctx, mx, my, BASE + 1.5 + H * 0.5, 1.1, "#c8382c", "#ff4a3a");
  });
  const hut = K.body({ x0: mx - 0.55, y0: my + 0.45, x1: mx + 0.1, y1: my + 0.95, h: 7, wall: "#c9c6bd",
    walls(c, f, len, h, side) { if (side === "front") { E.rect(c, f, len / 2 - 0.14, 0, len / 2 + 0.14, 5.4, "#6b7480"); E.oval(c, f, len / 2 + 0.08, 2.8, 0.02, 0.3, "#dddddd", 6); } E.rect(c, f, 0.05, h - 2.2, 0.3, h - 0.8, "#f2c230"); },
    roof: { type: "flat", colour: "#8d8a84", par: "#b9b6ad", parH: 0.6 } });
  const fence = [];
  for (let i = 0; i <= 6; i++) { const x = mx - 0.8 + i * 0.27, y = P.y + P.h - 0.08; fence.push(K.prop(x - 0.02, y - 0.02, x + 0.02, y + 0.02, (ctx) => post(ctx, x, y))); }
  for (let i = 0; i <= 8; i++) { const x = mx + 0.62, y = P.y + 0.15 + i * 0.32; fence.push(K.prop(x - 0.02, y - 0.02, x + 0.02, y + 0.02, (ctx) => post(ctx, x, y))); }
  return [studio, mastItem, hut, ...fence, K.bench(P.x + 0.5, P.y + P.h - 0.2), K.shrub(P.x + 2.2, P.y + P.h - 0.12, 0.16)];
}
function post(ctx, x, y) {
  const [bx, by] = E.S(x, y, BASE), [, ty] = E.S(x, y, BASE + 6), z = Iso.Cam.zoom;
  ctx.strokeStyle = "#6c7078"; ctx.lineWidth = Math.max(0.6, 0.6 * z); ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(bx, ty); ctx.stroke();
  ctx.strokeStyle = "rgba(110,115,122,0.6)"; ctx.lineWidth = Math.max(0.4, 0.25 * z);
  for (const k of [0.3, 0.6, 0.9]) { ctx.beginPath(); ctx.moveTo(bx - 3 * z, by - (by - ty) * k + 1.5 * z); ctx.lineTo(bx + 3 * z, by - (by - ty) * k - 1.5 * z); ctx.stroke(); }
}

window.CivicModels = { hall, statue, radio, flag };
})();
