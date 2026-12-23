// The open places, part 2: the Harbour and the Park. The quay's planks, pilings and the pier
// are terrain (ground.js); the Harbour model is what stands on them.
(() => {
"use strict";
const E = Eng, K = Kit, { S, flat, mark, ring, drum, tree, lamp, bench, BASE } = OutdoorKit;
const Z = 9;  // the height of the planks

// ---- The Harbour: fish crates, lobster pots, cargo crates, bollards and rope, barrels, a life
// ring and a lantern.
function port(P) {
  const X = (u) => P.x + u, Y = (v) => P.y + v, back = P.y + 0.15, front = P.y + P.h;
  const bollard = (x, y) => mark(K.prop(x - 0.12, y - 0.12, x + 0.12, y + 0.12, (ctx) => { drum(ctx, x, y, Z, Z + 4, 0.1, "#2b2e32"); drum(ctx, x, y, Z + 4, Z + 5, 0.14, "#3a3e44"); }), 8);
  const rope = (x, y) => mark(K.prop(x - 0.2, y - 0.2, x + 0.2, y + 0.2, (ctx) => {
    for (let k = 0; k < 3; k++) E.poly(ctx, ring(x, y, 0.2 - k * 0.04, Z + 0.5 + k * 0.6, 18), k % 2 ? "#a8875a" : "#c9a874");
    E.poly(ctx, ring(x, y, 0.07, Z + 2, 12), "#6e5236");
  }), 6);
  const fish = mark(K.prop(X(0.3), back, X(1.3), back + 0.6, (ctx) => {
    for (const [dx, dy, z0] of [[0, 0, 0], [0.5, 0, 0], [0, 0.3, 0], [0.25, 0.1, 3]]) {
      const x0 = X(0.3) + dx, y0 = back + dy;
      E.drawFaces(ctx, E.box(x0, y0, Z + z0, x0 + 0.45, y0 + 0.28, Z + z0 + 3, "#a87a46", { s: (g, f, w) => E.line(g, f, 0, 1.5, w, 1.5, "#6e4a2a", 0.4), topColour: "#c8dde6" }));
      for (let n = 0; n < 5; n++) { const [sx, sy] = S(x0 + 0.08 + n * 0.07, y0 + 0.14, Z + z0 + 3.2); ctx.fillStyle = "#a8b4bc"; ctx.beginPath(); ctx.ellipse(sx, sy, 2.2 * Iso.Cam.zoom, 0.8 * Iso.Cam.zoom, -0.5, 0, 7); ctx.fill(); }
    }
  }), 12);
  const pots = mark(K.prop(X(1.6), back + 0.05, X(2.4), back + 0.45, (ctx) => {
    for (const [dx, z0] of [[0, 0], [0.4, 0], [0.2, 4]]) {
      const x = X(1.8) + dx, y = back + 0.25;
      drum(ctx, x, y, Z + z0, Z + z0 + 4, 0.18, "#7a5a3a", "#5a4030");
      const [sx, sy] = S(x, y, Z + z0 + 2), zm = Iso.Cam.zoom; ctx.strokeStyle = "#3a2a1a"; ctx.lineWidth = 0.4 * zm; ctx.beginPath();
      for (let k = -2; k <= 2; k++) { ctx.moveTo(sx + k * 1.4 * zm, sy - 2 * zm); ctx.lineTo(sx + k * 1.4 * zm, sy + 2.4 * zm); }
      ctx.stroke();
    }
  }), 14);
  // Cargo waiting for the boat: crates with stencilled marks.
  const cx = X(P.w - 2.25), cargo = mark(K.prop(cx, back - 0.05, cx + 1.3, back + 0.6, (ctx) => {
    const one = (x0, y0, z0, s, c, sign) => {
      const edges = (g, f, w) => { E.rect(g, f, 0, 0, 0.04, w * 16, E.shade(c, 0.7)); E.rect(g, f, w - 0.04, 0, w, w * 16, E.shade(c, 0.7)); };
      E.drawFaces(ctx, E.box(x0, y0, Z + z0, x0 + s, y0 + s, Z + z0 + s * 16, c, {
        s: (g, f, w) => { edges(g, f, w); E.line(g, f, 0, 0, w, w * 16, E.shade(c, 0.7), 0.8); if (sign) E.label(g, f, w / 2, w * 6, sign, 2.2, "#2a2a2a", "800", "Segoe UI, sans-serif"); },
        e: (g, f, w) => { edges(g, f, w); E.line(g, f, w, 0, 0, w * 16, E.shade(c, 0.7), 0.8); }, w: edges, n: edges,
        top: (g, f) => { for (let u = 0.1; u < s; u += 0.12) E.line(g, f, u, 0, u, s, E.shade(c, 0.78), 0.4); },
      }));
    };
    one(cx + 0.05, back, 0, 0.55, "#b08a5a", "H"); one(cx + 0.65, back + 0.05, 0, 0.5, "#9a7a4e", ""); one(cx + 0.2, back + 0.1, 8.8, 0.4, "#c09a68", "^");
  }), 26);
  const ringPost = mark(K.prop(X(P.w - 0.45), front - 0.8, X(P.w - 0.25), front - 0.6, (ctx) => {
    E.drawFaces(ctx, E.box(X(P.w - 0.4), front - 0.75, Z, X(P.w - 0.3), front - 0.65, Z + 16, "#e8e2d4"));
    const [sx, sy] = S(X(P.w - 0.35), front - 0.62, Z + 10), zm = Iso.Cam.zoom;
    ctx.lineWidth = 2.2 * zm;
    for (let k = 0; k < 4; k++) { ctx.strokeStyle = k % 2 ? "#f4f0e6" : "#d9342b"; ctx.beginPath(); ctx.arc(sx, sy, 3.6 * zm, (k / 4) * Math.PI * 2, ((k + 1) / 4) * Math.PI * 2); ctx.stroke(); }
  }), 22);
  const lantern = mark(K.prop(X(0.1), front - 0.6, X(0.3), front - 0.4, (ctx) => {
    E.drawFaces(ctx, E.box(X(0.15), front - 0.55, Z, X(0.25), front - 0.45, Z + 20, "#2c2f36"));
    E.lamp(ctx, X(0.2), front - 0.5, Z + 22, 2.2, "#e8dfb8", "#ffcf6e");
  }), 28, true);
  const barrels = mark(K.prop(X(P.w - 1.1), front - 1.1, X(P.w - 0.4), front - 0.8, (ctx) => {
    OutdoorParts.barrel(ctx, X(P.w - 0.95), front - 0.95, Z); OutdoorParts.barrel(ctx, X(P.w - 0.6), front - 0.95, Z);
  }), 12);
  const items = [fish, bollard(X(1.2), front - 0.25), bollard(X(P.w - 1.6), front - 0.25), rope(X(1.6), front - 0.5), lantern];
  if (P.w >= 4) items.push(pots, ringPost, barrels);
  if (P.w >= 5) items.push(cargo);
  return { ground: null, items };
}

// ---- The Park: striped lawn, a winding gravel path, flower beds, a birdbath, a bin, benches,
// a hedge, two shade trees and lamps.
function park(P, stands = () => true) {
  const mid = P.y + Math.min(1.15, P.h / 2 + 0.15), wave = Math.min(0.22, P.h / 9);
  const ground = (ctx) => {
    for (let y = P.y; y < P.y + P.h; y++) for (let x = P.x; x < P.x + P.w; x++) flat(ctx, x, y, x + 1, y + 1, BASE, x % 2 ? "#86c062" : "#7db55a");
    const pts = [];
    for (let k = 0; k <= 24; k++) { const t = k / 24; pts.push([P.x + t * P.w, mid + Math.sin(t * Math.PI * 2) * wave]); }
    E.poly(ctx, [...pts.map(([x, y]) => S(x, y - 0.24, BASE)), ...pts.reverse().map(([x, y]) => S(x, y + 0.24, BASE))], "#d8c9a6");
    for (let i = 0; i < 9 * P.w; i++) {
      const t = E.hash(i, 2), [sx, sy] = S(P.x + t * P.w, mid + (E.hash(3, i) - 0.5) * 0.4 + Math.sin(t * Math.PI * 2) * wave, BASE);
      ctx.fillStyle = i % 2 ? "#bfae88" : "#e8dcc0"; ctx.fillRect(sx - 0.7, sy - 0.4, 1.4, 0.8);
    }
    for (const [bx, cols] of [[P.x + P.w * 0.37, ["#e0566a", "#f4f0e6", "#f2c94c"]], [P.x + P.w * 0.8, ["#8e4585", "#f2a7c3", "#f4f0e6"]]]) {
      const by = Math.min(P.y + P.h - 0.3, mid + 0.57);
      E.poly(ctx, ring(bx, by, 0.32, BASE, 20), "#6b4a30");
      for (let i = 0; i < 14; i++) {
        const a = E.hash(i, bx) * 7, d = E.hash(bx, i) * 0.26, [sx, sy] = S(bx + Math.cos(a) * d, by + Math.sin(a) * d * 0.4, BASE), zm = Iso.Cam.zoom;
        ctx.fillStyle = "#4f8a3a"; ctx.beginPath(); ctx.arc(sx, sy - zm, 1.6 * zm, 0, 7); ctx.fill();
        ctx.fillStyle = cols[i % 3]; ctx.beginPath(); ctx.arc(sx, sy - 2 * zm, 0.9 * zm, 0, 7); ctx.fill();
      }
    }
  };
  // The hedge in pieces a tile long, each sorted at its own middle: one long piece sorted at the
  // park's middle hid villagers standing in front of its ends (the user's report of 2026-12-23).
  const hedge = [];
  for (let x0 = P.x + 0.1; x0 < P.x + P.w - 0.15; x0 += 1) {
    const x1 = Math.min(x0 + 1, P.x + P.w - 0.1);
    hedge.push(mark(K.prop(x0, P.y + 0.05, x1, P.y + 0.3, (ctx) => {
      E.drawFaces(ctx, E.box(x0, P.y + 0.05, BASE, x1, P.y + 0.3, BASE + 6, "#3f7a35", { topColour: "#4f8f40" }));
      ctx.fillStyle = "#5a9c48";
      for (let x = x0 + 0.1; x < x1 - 0.05; x += 0.2) { const [sx, sy] = S(x, P.y + 0.18, BASE + 6); ctx.beginPath(); ctx.arc(sx, sy, 1.8 * Iso.Cam.zoom, 0, 7); ctx.fill(); }
      if (window.Snow?.level()) {  // snow along the hedge's top, over its leafy bumps
        ctx.fillStyle = "#f3f7fc";
        for (let x = x0 + 0.1; x < x1 - 0.05; x += 0.2) { const [sx, sy] = S(x, P.y + 0.18, BASE + 6); ctx.beginPath(); ctx.ellipse(sx, sy - 0.9 * Iso.Cam.zoom, 1.9 * Iso.Cam.zoom, 1.2 * Iso.Cam.zoom, 0, 0, 7); ctx.fill(); }
      }
    }), 12));
  }
  const bx = P.x + P.w * 0.61, by = Math.min(P.y + P.h - 0.25, mid + 0.6);
  const bath = mark(K.prop(bx - 0.2, by - 0.2, bx + 0.2, by + 0.2, (ctx) => {
    drum(ctx, bx, by, BASE, BASE + 1, 0.2, "#cbbfa6"); drum(ctx, bx, by, BASE + 1, BASE + 7, 0.07, "#cbbfa6");
    drum(ctx, bx, by, BASE + 7, BASE + 8.4, 0.28, "#cbbfa6", window.Snow?.frozen() ? "#dceaf3" : "#5b9cc4");  // frozen in winter
  }), 12);
  const bin = mark(K.prop(P.x + P.w * 0.51 - 0.1, P.y + 0.6, P.x + P.w * 0.51 + 0.1, P.y + 0.8, (ctx) => drum(ctx, P.x + P.w * 0.51, P.y + 0.7, BASE, BASE + 5, 0.09, "#2e5a3a", "#1e2a22")), 8);
  const items = [...hedge, bath, bin, lamp(P.x + P.w * 0.29, P.y + 0.6, 18), lamp(P.x + P.w * 0.74, P.y + 0.6, 18)];
  for (let x = P.x + 1, i = 0; x < P.x + P.w - 1; x += 3, i++) if (stands(i)) items.push(bench(x, P.y + 0.45, "#7a5230"));
  if (P.w >= 5) items.push(tree(P.x + 0.45, P.y + P.h - 0.4, "broadleaf", 0.4), tree(P.x + P.w - 0.45, P.y + P.h - 0.45, "broadleaf", 0.8));
  return { ground, items };
}

Object.assign(window.OutdoorModels, { port, park });
})();
