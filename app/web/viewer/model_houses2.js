// Detailed house styles B and C (the user's designs of 2026-12-18): the timber-framed cottage
// (brick plinth, wooden shingles, a chimney stack up the gable) and the harbour stone house
// (coursed stone, slate, white sashes, a red door, buoys and a barrel). Shared parts: Houses.
(() => {
"use strict";
const E = Eng, H = Houses;

// ---- B: timber-framed cottage ---------------------------------------------------------------
function styleB(v = {}) {
  const plaster = v.plaster || "#efe2c4", beam = "#5a3d29";
  return {
    plinth: 3, wallH: 16, roofH: 15, overhang: 0.2,
    plinthColour: "#9b5a44", wall: plaster, roof: v.roof || "#6f5b4b", eaveColour: "#3e2c20", ridgeColour: "#3e2c20", vergeColour: "#3e2c20",
    plinthDeco(c, f, len, h) {
      for (let vv = 0, k = 0; vv < h; vv += 0.75, k++) {
        E.line(c, f, 0, vv, len, vv, "#c9b8a2", 0.3);
        for (let u = (k % 2) * 0.07; u < len; u += 0.14) E.line(c, f, u, vv, u, vv + 0.75, "#c9b8a2", 0.3);
      }
    },
    wallDeco(c, f, len, h, side, doorU) {
      const posts = [0, len];
      const n = Math.max(1, Math.round(len / 0.75));
      for (let i = 1; i < n; i++) posts.push((len * i) / n);
      const B = (u0, v0, u1, v1) => { E.line(c, f, u0, v0, u1, v1, beam, 1.5); };
      B(0, 0.4, len, 0.4); B(0, h * 0.5, len, h * 0.5); B(0, h - 0.3, len, h - 0.3);
      for (const u of posts) B(u, 0, u, h);
      const doorAt = side === "front" ? doorU : null;
      const wins = side === "front" ? [doorU - 0.85, doorU + 0.85] : side === "back" ? [len * 0.3, len * 0.72] : [len / 2];
      if (posts.length > 2) { B(posts[0], h * 0.5, posts[2] ?? len, h - 0.3); B(len, h * 0.5, posts[posts.length - 1] === len ? posts[posts.length - 2] : len, h - 0.3); }
      for (const u of wins) {
        if (u < 0.3 || u > len - 0.3) continue;
        E.rect(c, f, u - 0.22, 7, u + 0.22, 13, beam);
        H.pane(c, f, u - 0.18, 7.4, u + 0.18, 12.6, beam, "lead");
        E.rect(c, f, u - 0.26, 6.3, u + 0.26, 7, "#6b4a33");
        if (side !== "back") { E.rect(c, f, u - 0.2, 4.9, u + 0.2, 6.3, "#5b4030"); H.flowers(c, f, u - 0.18, u + 0.18, 6.2, ["#f2c94c", "#ffffff", "#9b59b6"], Math.round(u * 40)); }
      }
      if (doorAt !== null) {
        E.rect(c, f, doorAt - 0.28, 0, doorAt + 0.28, 11.6, beam);
        E.rect(c, f, doorAt - 0.22, 0, doorAt + 0.22, 11, "#7a4b2a");
        for (let u = doorAt - 0.15; u < doorAt + 0.2; u += 0.11) E.line(c, f, u, 0.2, u, 10.8, "#5b3820", 0.35);
        for (const vv of [2.5, 8.5]) E.line(c, f, doorAt - 0.2, vv, doorAt - 0.02, vv, "#2a2a2a", 0.6);
        E.oval(c, f, doorAt + 0.14, 5.6, 0.03, 0.55, "#1c1c1c", 8);
      }
    },
    endDeco(c, f, w, h) {
      E.line(c, f, w / 2, 0, w / 2, h - 0.5, beam, 1.4);
      E.line(c, f, w * 0.2, h * 0.2, w * 0.8, h * 0.2, beam, 1.4);
      E.line(c, f, w * 0.12, 0, w / 2, h * 0.6, beam, 1.2);
      E.line(c, f, w * 0.88, 0, w / 2, h * 0.6, beam, 1.2);
    },
    slopeDeco(c, f, L) {
      E.clip(c, f, () => {
        for (let vv = 0, row = 0; vv < 1; vv += 0.085, row++) {
          for (let u = (row % 2) * 0.06; u < L; u += 0.12) {
            const w = 0.09 + E.hash(u * 5, row) * 0.03;
            E.rect(c, f, u, vv, u + w, vv + 0.09, E.shade(f.colour, 0.86 + E.hash(row, u * 9) * 0.26));
          }
          E.line(c, f, 0, vv, L, vv, E.shade(f.colour, 0.6), 0.5);
        }
        for (let i = 0; i < 10; i++) E.oval(c, f, E.hash(i, 9) * L, E.hash(9, i) * 0.4, 0.035, 0.025, i % 2 ? "#6f8a3a" : "#87a147", 7);  // moss
      });
    },
    smoke: (r) => [[r.x1 + 0.16, (r.y0 + r.y1) / 2, r.zr + 10]],
    extras(b) {
      const out = [];
      const cx0 = b.x1 + 0.02, cy = (b.y0 + b.y1) / 2;          // brick stack up the east gable
      const brick = (c, f, w) => { for (let vv = 0, k = 0; vv < 60; vv += 0.9, k++) { E.line(c, f, 0, vv, w, vv, "#c9b8a2", 0.25); for (let u = (k % 2) * 0.06; u < w; u += 0.12) E.line(c, f, u, vv, u, vv + 0.9, "#c9b8a2", 0.25); } };
      const stack = E.box(cx0, cy - 0.22, H.BASE, cx0 + 0.3, cy + 0.22, b.zr + 6, "#9b5a44", { s: brick, n: brick, e: brick, w: brick });
      const cap = E.box(cx0 - 0.03, cy - 0.26, b.zr + 6, cx0 + 0.33, cy + 0.26, b.zr + 7.5, "#7d4634");
      const pots = E.box(cx0 + 0.08, cy - 0.08, b.zr + 7.5, cx0 + 0.2, cy + 0.06, b.zr + 10, "#a85a3a");
      out.push([Iso.depth(cx0 + 0.15, cy), (ctx) => { E.drawFaces(ctx, stack); E.drawFaces(ctx, cap); E.drawFaces(ctx, pots); }, [cx0, cy - 0.26, cx0 + 0.33, cy + 0.26]]);
      out.push([Iso.depth(b.x0 + 0.3, b.y1 + 0.2), (ctx) => H.woodpile(ctx, b.x0 + 0.05, b.y1 + 0.05), [b.x0 + 0.05, b.y1 + 0.05, b.x0 + 0.5, b.y1 + 0.27]]);
      out.push(H.pot(b.p.door[0] + 0.85, b.y1 + 0.15, "#7a6a5a", "#5f8f3a"));
      return out;
    },
  };
}

// ---- C: harbour stone house ------------------------------------------------------------------
function styleC(v = {}) {
  const door = v.door || "#a8402f";
  return {
    plinth: 1.2, wallH: 18, roofH: 12, overhang: 0.12,
    plinthColour: "#8d8576", wall: "#b9ad97", roof: v.roof || "#56636f", eaveColour: "#3d4750", ridgeColour: "#38424b", vergeColour: "#eae6dc",
    plinthDeco() {},
    wallDeco(c, f, len, h, side, doorU) {
      for (let vv = 0, row = 0; vv < h; vv += 2.1, row++) {          // coursed stone
        let u = -E.hash(row, 2) * 0.2;
        while (u < len) {
          const w = 0.16 + E.hash(u * 11, row) * 0.24, t = 0.88 + E.hash(row, u * 13) * 0.22;
          E.rect(c, f, Math.max(0, u + 0.012), vv + 0.15, Math.min(len, u + w - 0.012), Math.min(h, vv + 2.0), E.shade("#b9ad97", t));
          u += w;
        }
      }
      H.quoins(c, f, len, h, "#d4ccbb", 0.2);
      const wins = side === "front" ? [doorU - 0.85, doorU + 0.85] : side === "back" ? [len * 0.3, len * 0.7] : [len / 2];
      for (const u of wins) {
        if (u < 0.35 || u > len - 0.35) continue;
        E.rect(c, f, u - 0.26, 14, u + 0.26, 15.6, "#d4ccbb");      // lintel
        E.rect(c, f, u - 0.2, 6, u + 0.2, 14, "#f3f0ea");          // white frame
        H.pane(c, f, u - 0.16, 6.4, u + 0.16, 13.6, "#f3f0ea", "sash");
        E.rect(c, f, u - 0.25, 5.3, u + 0.25, 6.1, "#d4ccbb");
      }
      if (side === "front") {
        E.rect(c, f, doorU - 0.32, 13, doorU + 0.32, 14.8, "#d4ccbb");
        E.rect(c, f, doorU - 0.25, 0, doorU + 0.25, 13, "#f3f0ea");
        E.glass(c, f, [[doorU - 0.2, 11], [doorU + 0.2, 11], [doorU + 0.2, 12.6], [doorU - 0.2, 12.6]], "#6f93ad", "#ffd98a");
        E.rect(c, f, doorU - 0.2, 0, doorU + 0.2, 10.6, door);
        for (const [a, bb] of [[0.8, 4.8], [5.6, 9.8]]) { E.rect(c, f, doorU - 0.15, a, doorU - 0.03, bb, E.shade(door, 0.82)); E.rect(c, f, doorU + 0.03, a, doorU + 0.15, bb, E.shade(door, 0.82)); }
        E.oval(c, f, doorU, 7.6, 0.035, 0.6, "#d9b44a", 8);
        for (let i = 0; i < 4; i++) {                              // buoys on a rope
          const u = doorU + 0.5 + i * 0.13, vv = 9.5 - Math.abs(i - 1.5) * 0.6;
          E.oval(c, f, u, vv, 0.055, 1.1, i % 2 ? "#f0f0ea" : "#e8692c", 10);
        }
        E.line(c, f, doorU + 0.43, 10.2, doorU + 0.95, 10.2, "#7b6a50", 0.4);
      }
    },
    endDeco(c, f, w, h) {
      for (let vv = 0, row = 0; vv < h; vv += 2.1, row++) E.line(c, f, 0, vv, w, vv, "#9c917d", 0.4);
      E.rect(c, f, w / 2 - 0.12, h * 0.25, w / 2 + 0.12, h * 0.5, "#f3f0ea");
      H.pane(c, f, w / 2 - 0.09, h * 0.27, w / 2 + 0.09, h * 0.48, "#f3f0ea", "none");
    },
    slopeDeco(c, f, L) {
      E.clip(c, f, () => {
        for (let vv = 0, row = 0; vv < 1; vv += 0.075, row++) {
          for (let u = (row % 2) * 0.05; u < L; u += 0.1) E.rect(c, f, u + 0.006, vv, u + 0.094, vv + 0.075, E.shade(f.colour, 0.88 + E.hash(u * 3, row) * 0.24));
          E.line(c, f, 0, vv, L, vv, E.shade(f.colour, 0.62), 0.45);
        }
      });
    },
    smoke: (r) => [[r.x1 - 0.15, (r.y0 + r.y1) / 2, r.zr + 9.6]],
    onRoof(ctx, r) {
      const ym = (r.y0 + r.y1) / 2;
      for (const cx of [r.x0 + 0.15, r.x1 - 0.15]) {
        E.drawFaces(ctx, E.box(cx - 0.16, ym - 0.24, r.zr - 5, cx + 0.16, ym + 0.24, r.zr + 6, "#a99d88").slice(0, 4));
        E.drawFaces(ctx, E.box(cx - 0.19, ym - 0.27, r.zr + 6, cx + 0.19, ym + 0.27, r.zr + 7.2, "#8d8576"));
        for (const dy of [-0.11, 0.11]) E.drawFaces(ctx, E.box(cx - 0.06, ym + dy - 0.06, r.zr + 7.2, cx + 0.06, ym + dy + 0.06, r.zr + 9.6, "#b0603c"));
      }
    },
    extras(b) {
      const st = E.box(b.p.door[0] + 0.2, b.y1, H.BASE, b.p.door[0] + 0.8, b.y1 + 0.2, H.BASE + 1.4, "#a59c8b");
      return [
        [Iso.depth(b.p.door[0] + 0.5, b.y1 + 0.1), (ctx) => E.drawFaces(ctx, st), [b.p.door[0] + 0.2, b.y1, b.p.door[0] + 0.8, b.y1 + 0.2]],
        [Iso.depth(b.x0 + 0.25, b.y1 + 0.2), (ctx) => H.barrel(ctx, b.x0 + 0.25, b.y1 + 0.18), [b.x0 + 0.08, b.y1 + 0.01, b.x0 + 0.42, b.y1 + 0.35]],
        [Iso.depth(b.x1 - 0.3, b.y1 + 0.25), (ctx) => H.crate(ctx, b.x1 - 0.45, b.y1 + 0.06), [b.x1 - 0.45, b.y1 + 0.06, b.x1 - 0.15, b.y1 + 0.31]],
      ];
    },
  };
}

Object.assign(Houses, { styleB, styleC });
})();
