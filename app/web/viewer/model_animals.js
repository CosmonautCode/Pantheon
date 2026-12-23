// The animals and the fishing boat (plan 39, feature 11, from the concept the user approved on
// 2026-12-23), in the villagers' outlined cartoon style and at their scale. Each piece is
// [depth, draw(ctx)]; creatures.js says where they are.
(() => {
"use strict";
const E = Eng, S = (x, y, z = 6) => Iso.screen(x, y, z), Z = () => Iso.Cam.zoom * 0.8;
const item = (x, y, draw) => [Iso.depth(x, y), draw];
const dark = (c) => E.shade(c, 0.45);
let G, K;  // the context and the scale of the animal being drawn
const at = (ctx, x, y, z, flip, draw, grow = 1) => { G = ctx; K = Z() * grow; const [sx, sy] = S(x, y, z); ctx.save(); ctx.translate(sx, sy); if (flip) ctx.scale(-1, 1); draw(); ctx.restore(); };
function ell(x, y, rx, ry, c, rot = 0, line = true) {
  G.beginPath(); G.ellipse(x * K, y * K, rx * K, ry * K, rot, 0, 7); G.fillStyle = c; G.fill();
  if (line) { G.strokeStyle = dark(c); G.lineWidth = Math.max(0.6, 0.45 * K); G.stroke(); }
}
function poly(pts, c, line = true) {
  G.beginPath(); pts.forEach(([x, y], i) => (i ? G.lineTo(x * K, y * K) : G.moveTo(x * K, y * K))); G.closePath(); G.fillStyle = c; G.fill();
  if (line) { G.strokeStyle = dark(c); G.lineWidth = Math.max(0.6, 0.45 * K); G.lineJoin = "round"; G.stroke(); }
}
function leg(x0, y0, x1, y1, c, w = 0.9) {
  G.lineCap = "round"; G.strokeStyle = dark(c); G.lineWidth = (w + 0.5) * K; G.beginPath(); G.moveTo(x0 * K, y0 * K); G.lineTo(x1 * K, y1 * K); G.stroke();
  G.strokeStyle = c; G.lineWidth = w * K; G.stroke();
}
const eye = (x, y, r = 0.45) => { ell(x, y, r, r, "#1c1c22", 0, false); ell(x - r * 0.3, y - r * 0.3, r * 0.3, r * 0.3, "#ffffff", 0, false); };
const shadow = (rx = 5) => { G.fillStyle = "rgba(0,0,0,0.2)"; G.beginPath(); G.ellipse(0, 0, rx * K, rx * 0.35 * K, 0, 0, 7); G.fill(); };

// A goat: white or brown, horns, a beard, ears out sideways. ``eat``: head down to the grass.
function goat(x, y, { coat = "#f1ece2", flip = false, eat = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    shadow(5.5); const hoof = "#3b3430";
    for (const [lx, d] of [[-3.2, 0.4], [-1.9, -0.3], [2.2, 0.4], [3.4, -0.3]]) leg(lx, -5, lx + d, 0, E.shade(coat, 0.88), 1.1), ell(lx + d, 0, 0.6, 0.3, hoof, 0, false);
    ell(0, -6.6, 5, 2.9, coat);
    ell(-4.7, -7.4, 0.9, 0.6, coat, -0.6);  // the tail
    const hx = eat ? 5.6 : 5.2, hy = eat ? -3.2 : -9.6;
    poly([[3.6, -7.6], [hx - 0.6, hy + 0.9], [hx + 0.8, hy + 1.6], [4.6, -5.6]], coat);  // the neck
    ell(hx + 1, hy, 1.9, 1.35, coat, eat ? 0.9 : 0.25);
    poly([[hx - 0.2, hy - 1.1], [hx - 1.8, hy - 2.9], [hx - 1.6, hy - 1.2]], "#c9bba0");
    poly([[hx + 0.4, hy - 1.2], [hx - 0.6, hy - 3.1], [hx + 0.1, hy - 1.1]], "#c9bba0");
    ell(hx - 0.9, hy - 0.2, 1.2, 0.45, E.shade(coat, 0.85), -0.4);
    poly([[hx + 1.9, hy + 1], [hx + 1.4, hy + 2.8], [hx + 2.4, hy + 1.2]], "#cfc4b2");
    eye(hx + 1.1, hy - 0.3, 0.38);
  }));
}
// A hen: brown, white or speckled, a red comb; pecking or not.
function hen(x, y, { coat = "#b5652e", flip = false, peck = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    shadow(2.4);
    leg(-0.4, -1.6, -0.5, 0, "#e3a33a", 0.45); leg(0.6, -1.6, 0.7, 0, "#e3a33a", 0.45);
    ell(0, -3, 2.5, 1.9, coat);
    poly([[-2.2, -3.8], [-3.6, -5.6], [-3.2, -3.2], [-2.2, -2.4]], E.shade(coat, 0.8));
    const hx = peck ? 2.6 : 1.9, hy = peck ? -1.6 : -5.2;
    ell(hx, hy, 1.15, 1.1, coat);
    poly([[hx - 0.5, hy - 0.9], [hx - 0.1, hy - 1.8], [hx + 0.3, hy - 1.1], [hx + 0.7, hy - 1.7], [hx + 0.8, hy - 0.8]], "#d63b2f");
    poly([[hx + 1, hy - 0.1], [hx + 2, hy + 0.2], [hx + 1, hy + 0.5]], "#e8a53a");
    ell(hx + 0.8, hy + 0.9, 0.3, 0.45, "#d63b2f", 0, false);
    eye(hx + 0.35, hy - 0.2, 0.25);
    if (coat === "#f2efe8") for (let i = 0; i < 6; i++) ell(-1.4 + i * 0.5, -3.4 + (i % 2) * 0.6, 0.25, 0.25, "#3a3a3a", 0, false);
  }, 1.3));
}
// A cat sitting, tail round its feet, or walking with the tail up.
function cat(x, y, { coat = "#5b5048", flip = false, walk = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    shadow(2.4);
    if (walk) {
      for (const lx of [-1.8, -1, 1.2, 2]) leg(lx, -2.6, lx, 0, coat, 0.6);
      ell(0, -3.2, 2.6, 1.2, coat);
      G.strokeStyle = dark(coat); G.lineWidth = 1.1 * K; G.lineCap = "round"; G.beginPath(); G.moveTo(-2.4 * K, -3.4 * K); G.quadraticCurveTo(-3.8 * K, -6 * K, -2.6 * K, -7 * K); G.stroke();
      G.strokeStyle = coat; G.lineWidth = 0.7 * K; G.stroke();
      ell(2.9, -4.4, 1.3, 1.15, coat);
      poly([[2.2, -5.2], [2.4, -6.6], [3, -5.4]], coat); poly([[3.2, -5.4], [3.8, -6.6], [3.9, -5]], coat);
      eye(3.4, -4.6, 0.25);
      return;
    }
    ell(0, -2, 1.9, 2.2, coat);
    G.strokeStyle = dark(coat); G.lineWidth = 1.1 * K; G.lineCap = "round"; G.beginPath(); G.moveTo(-1.5 * K, -0.3 * K); G.quadraticCurveTo(0.5 * K, 0.6 * K, 2.4 * K, -0.2 * K); G.stroke();
    G.strokeStyle = coat; G.lineWidth = 0.7 * K; G.stroke();
    ell(0.5, -5, 1.45, 1.3, coat);
    poly([[-0.4, -5.8], [-0.4, -7.4], [0.5, -6.2]], coat); poly([[0.9, -6.2], [1.7, -7.4], [1.7, -5.7]], coat);
    poly([[-0.1, -6.2], [-0.1, -7], [0.3, -6.3]], "#e8a7a0", false);
    eye(0.1, -5.1, 0.3); eye(1.2, -5.1, 0.3); ell(0.7, -4.5, 0.25, 0.18, "#e8a7a0", 0, false);
  }));
}
// A dog: a sandy mongrel with one dark ear, wagging.
function dog(x, y, { coat = "#c99a5b", flip = false, sit = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    shadow(3.6);
    if (sit) {
      leg(0.9, -2.6, 1.1, 0, coat, 1); leg(1.9, -2.6, 2.1, 0, coat, 1); ell(-0.6, -1.6, 2.2, 1.7, coat); ell(0.8, -3.6, 1.9, 2.4, coat, 0.3);
    } else {
      for (const lx of [-2.6, -1.6, 1.6, 2.6]) leg(lx, -3.4, lx + 0.1, 0, coat, 1);
      ell(0, -4, 3.4, 1.8, coat);
    }
    const hx = sit ? 1.9 : 3.4, hy = sit ? -6.6 : -6;
    G.strokeStyle = dark(coat); G.lineWidth = 1.2 * K; G.lineCap = "round"; G.beginPath(); G.moveTo((sit ? -2.4 : -3.2) * K, (sit ? -1.8 : -4.4) * K); G.lineTo((sit ? -3.6 : -4.6) * K, (sit ? -3.6 : -6.6) * K); G.stroke();
    G.strokeStyle = coat; G.lineWidth = 0.8 * K; G.stroke();
    ell(hx, hy, 1.8, 1.6, coat);
    ell(hx + 1.6, hy + 0.5, 1.1, 0.8, E.shade(coat, 1.12));
    ell(hx + 2.5, hy + 0.2, 0.45, 0.35, "#2a2420", 0, false);
    poly([[hx - 1.2, hy - 1], [hx - 2, hy + 1.6], [hx - 0.6, hy + 0.4]], "#5a3f2a");
    poly([[hx + 0.2, hy - 1.3], [hx + 0.4, hy + 0.8], [hx + 1, hy - 0.6]], coat);
    eye(hx + 0.6, hy - 0.4, 0.33);
    poly([[hx + 1.4, hy + 1.2], [hx + 1.9, hy + 2.4], [hx + 2.3, hy + 1.2]], "#d8636a");
  }));
}
// A rabbit, ears up, by the woods.
function rabbit(x, y, { coat = "#9b8670", flip = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    shadow(1.8); ell(0, -1.4, 1.8, 1.3, coat); ell(-1.7, -1.4, 0.55, 0.55, "#f4f1ea");
    ell(1.5, -2.6, 0.95, 0.85, coat);
    ell(1.2, -4.4, 0.35, 1.3, coat, -0.2); ell(1.8, -4.3, 0.35, 1.25, coat, 0.15);
    eye(1.8, -2.8, 0.22);
  }, 1.5));
}
// A fox: russet, a white chest and tail tip, dark legs, ears up; trotting or sitting, alert.
function fox(x, y, { flip = false, sit = false } = {}) {
  return item(x, y, (ctx) => at(ctx, x, y, 6, flip, () => {
    const coat = "#c8642a", sock = "#2e2420";
    shadow(3.4);
    if (sit) {
      leg(1, -2.6, 1.1, 0, sock, 0.8); leg(1.9, -2.6, 2, 0, sock, 0.8);
      ell(-0.6, -1.6, 2, 1.6, coat); ell(0.9, -3.6, 1.6, 2.4, coat, 0.3); ell(1.4, -3.2, 0.8, 1.5, "#f4ede2", 0.3, false);
      poly([[-2.2, -0.8], [-5, -0.6], [-5.8, 0.2], [-2, 0.4]], coat); ell(-5.4, -0.2, 0.9, 0.55, "#f4ede2");
    } else {
      for (const [lx, d] of [[-2.4, 0.3], [-1.5, -0.3], [1.7, 0.3], [2.6, -0.3]]) leg(lx, -2.8, lx + d, 0, sock, 0.75);
      ell(0, -3.4, 3.2, 1.4, coat); ell(1.9, -3, 1.2, 0.8, "#f4ede2", 0, false);
      poly([[-2.8, -3.8], [-6.2, -4.6], [-7, -3.6], [-6, -2.8], [-2.8, -2.6]], coat); ell(-6.6, -3.7, 1, 0.65, "#f4ede2");
    }
    const hx = sit ? 1.8 : 3.4, hy = sit ? -6.6 : -4.8;
    ell(hx, hy, 1.5, 1.3, coat);
    poly([[hx + 0.9, hy - 0.3], [hx + 3, hy + 0.3], [hx + 1, hy + 0.9]], coat); ell(hx + 2.9, hy + 0.3, 0.3, 0.25, "#1c1c22", 0, false);
    ell(hx + 1.2, hy + 0.6, 0.9, 0.45, "#f4ede2", 0, false);
    poly([[hx - 1, hy - 0.8], [hx - 0.8, hy - 2.9], [hx + 0.1, hy - 1.1]], coat); poly([[hx + 0.2, hy - 1.1], [hx + 0.9, hy - 3], [hx + 1, hy - 0.8]], coat);
    poly([[hx - 0.8, hy - 1], [hx - 0.75, hy - 2.3], [hx - 0.2, hy - 1.2]], "#2e2420", false);
    eye(hx + 0.6, hy - 0.3, 0.3);
  }, 1.1));
}
// A gull, standing on a post or flying (``z`` above the ground).
function gull(x, y, { z = 6, fly = false, flip = false, beat = 0 } = {}) {
  return item(x, y + (fly ? 3 : 0), (ctx) => at(ctx, x, y, z, flip, () => {
    if (fly) {
      const up = Math.sin(beat) * 1.8;
      for (const s of [-1, 1]) poly([[0, -0.5], [s * 2.2, -1.6 - up], [s * 4.6, -0.6 - up * 1.4], [s * 2.4, -0.2]], "#f6f6f2");
      ell(0, -0.4, 1.7, 0.75, "#ffffff"); ell(1.6, -0.8, 0.7, 0.6, "#ffffff");
      poly([[2.2, -0.8], [3, -0.6], [2.2, -0.5]], "#e8b13a", false);
      for (const s of [-1, 1]) poly([[s * 3.8, -0.8 - up * 1.3], [s * 4.6, -0.6 - up * 1.4], [s * 4, -0.4 - up * 1.2]], "#3a3a40", false);
      return;
    }
    leg(-0.2, -1.4, -0.3, 0, "#e8b13a", 0.35); leg(0.5, -1.4, 0.6, 0, "#e8b13a", 0.35);
    ell(0, -2.4, 2, 1.3, "#ffffff"); poly([[-1.6, -3], [-3.2, -2.8], [-1.4, -2]], "#9aa3ab");
    poly([[-0.8, -3.1], [1.2, -3.2], [0.8, -2.2], [-1.2, -2.2]], "#a9b2ba");
    ell(1.6, -3.8, 0.9, 0.85, "#ffffff"); poly([[2.3, -3.9], [3.4, -3.7], [2.3, -3.4]], "#e8b13a", false); eye(1.9, -4, 0.2);
  }));
}
// A dolphin out of the water in an arc, with a splash; ``t`` 0..1 along the leap.
function dolphin(x, y, t = 0.5) {
  return item(x, y, (ctx) => at(ctx, x, y, 0, false, () => {
    const lift = Math.sin(t * Math.PI) * 9, rot = (t - 0.5) * 1.6;
    G.save(); G.translate(0, -lift * K); G.rotate(rot);
    poly([[-4.6, 0.2], [-6.2, -1.4], [-5.8, 0.4], [-6.4, 1.6], [-4.4, 0.8]], "#5d7f99");
    ell(0, 0, 5, 1.6, "#6f93ae"); ell(0.6, 0.6, 3.6, 0.8, "#dfe9ee", 0, false);
    poly([[-0.6, -1.4], [-1.8, -3.4], [0.8, -1.5]], "#5d7f99");
    poly([[4.4, -0.3], [6.4, 0.2], [4.4, 0.7]], "#6f93ae"); eye(3.6, -0.4, 0.28);
    G.restore();
    G.strokeStyle = "rgba(255,255,255,0.85)"; G.lineWidth = 0.6 * K;
    for (const [a, r] of [[-1, 3], [1, 4.2]]) { G.beginPath(); G.ellipse(a * 4 * K, 0, r * K, r * 0.3 * K, 0, 0, 7); G.stroke(); }
  }));
}
// A fishing boat: a small open cutter with a wheelhouse, a net boom, nets, crates of fish and a crew.
function fishingBoat(x, y, crew = [], { night = false } = {}) {
  return item(x + 1.3, y + 0.6, (ctx) => {
    const hull = "#2f6c8f", w = 2.6, d = 1.05, z0 = 1, z1 = 7;
    E.drawFaces(ctx, E.box(x, y, z0, x + w, y + d, z1, hull, { s: (g, f, u) => E.rect(g, f, 0, 4.6, u, 5.6, "#f2efe6"), e: (g, f, u) => E.rect(g, f, 0, 4.6, u, 5.6, "#f2efe6") }));
    E.poly(ctx, [S(x + w, y, z1), S(x + w + 0.7, y + d / 2, z1 + 1), S(x + w, y + d, z1), S(x + w, y + d, z0 + 1), S(x + w + 0.7, y + d / 2, z0 + 3), S(x + w, y, z0 + 1)], E.shade(hull, 0.9));
    E.poly(ctx, [S(x + 0.1, y + 0.1, z1), S(x + w - 0.05, y + 0.1, z1), S(x + w - 0.05, y + d - 0.1, z1), S(x + 0.1, y + d - 0.1, z1)], "#b98a56");
    E.drawFaces(ctx, E.box(x + 0.2, y + 0.2, z1, x + 0.9, y + 0.85, z1 + 9, "#f2efe6", { s: (g, f) => E.rect(g, f, 0.12, 4.5, 0.58, 7.5, night ? "#ffd27a" : "#7fb3d1"), e: (g, f) => E.rect(g, f, 0.12, 4.5, 0.5, 7.5, night ? "#ffd27a" : "#7fb3d1") }));
    E.drawFaces(ctx, E.box(x + 0.15, y + 0.15, z1 + 9, x + 0.95, y + 0.9, z1 + 10, "#c64a3b"));
    E.drawFaces(ctx, E.box(x + 1.45, y + 0.48, z1, x + 1.55, y + 0.58, z1 + 22, "#5a4a3a"));
    E.stroke(ctx, [S(x + 1.5, y + 0.53, z1 + 20), S(x + w + 0.5, y + 0.53, z1 + 8)], "#5a4a3a", 0.9 * Iso.Cam.zoom);
    for (let i = 0; i < 9; i++) { const t = i / 8, a = S(x + 1.5 + t * (w - 0.9), y + 0.53, z1 + 20 - t * 12); E.stroke(ctx, [a, [a[0], a[1] + 4 * Iso.Cam.zoom]], "rgba(60,70,60,0.55)", 0.35 * Iso.Cam.zoom); }
    for (const [bx, n] of [[x + 1.95, 3], [x + 2.3, 2]]) { E.drawFaces(ctx, E.box(bx, y + 0.6, z1, bx + 0.3, y + 0.9, z1 + 2.4, "#8a6a44")); for (let k = 0; k < n; k++) { const p = S(bx + 0.08 + k * 0.08, y + 0.75, z1 + 2.6); G = ctx; K = Z(); ctx.save(); ctx.translate(p[0], p[1]); ell(0, 0, 1.1, 0.4, "#9fb7c6", 0.2); ctx.restore(); } }
    crew.forEach(([look, cx, cy, facing]) => { const p = S(x + cx, y + cy, z1); People.draw(ctx, look, p[0], p[1], Iso.Cam.zoom * 0.8, { facing, noShadow: true }); });
    if (night) { const p = S(x + 1.5, y + 0.53, z1 + 23); ctx.fillStyle = "#ffe8a8"; ctx.beginPath(); ctx.arc(p[0], p[1], 1.2 * Iso.Cam.zoom, 0, 7); ctx.fill(); }
  });
}
window.AnimalModels = { fox, goat, hen, cat, dog, rabbit, gull, dolphin, fishingBoat };
})();
