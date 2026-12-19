// The detailed houses (the user's designs of 2026-12-18) on the 3 x 2 home plot: the body every
// style shares (plinth, walls, gable roof, wear), style A, the island cottage, and small props.
// Styles B (timber-framed) and C (harbour stone): model_houses2.js.
(() => {
"use strict";
const E = Eng;
const BASE = 6;

// ---- shared pieces ------------------------------------------------------------------------
function speckle(ctx, f, len, h, colour, n, seed) {
  const list = [];
  for (let i = 0; i < n; i++) {
    const u = E.hash(seed + i, 1) * len, v = E.hash(seed, i + 3) * h;
    list.push([u, v, u + 0.025, v + 0.35, colour]);
  }
  E.rects(ctx, f, list);
}
function quoins(ctx, f, len, h, colour, w = 0.17) {
  for (let v = 0, k = 0; v < h - 0.5; v += 2.4, k++) {
    const ww = k % 2 ? w * 0.65 : w;
    E.rect(ctx, f, 0, v, ww, Math.min(h, v + 2.1), colour);
    E.rect(ctx, f, len - ww, v, len, Math.min(h, v + 2.1), colour);
  }
}
function band(ctx, f, len, v0, v1, colour) { E.rect(ctx, f, 0, v0, len, v1, colour); }

// Glass with a sky reflection by day; lit warm by night (drawn again over the night sky).
function pane(ctx, f, u0, v0, u1, v1, frame, bars = "cross") {
  if (E.board(ctx, f, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]])) return;
  E.glass(ctx, f, [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], "#4f7896", "#ffcf6e");
  E.glass(ctx, f, [[u0, v1 - (v1 - v0) * 0.45], [u1, v1 - (v1 - v0) * 0.7], [u1, v1], [u0, v1]], "#9cc6e0", "#ffe3a0");
  const um = (u0 + u1) / 2, vm = (v0 + v1) / 2;
  if (bars === "cross" || bars === "sash") E.line(ctx, f, u0, vm, u1, vm, frame, 0.7);
  if (bars === "cross") E.line(ctx, f, um, v0, um, v1, frame, 0.6);
  if (bars === "lead") {
    for (let k = -3; k <= 3; k++) {
      const d = k * 0.09;
      E.line(ctx, f, um + d - 0.2, v0, um + d + 0.2, v1, "#3b3430", 0.25);
      E.line(ctx, f, um + d + 0.2, v0, um + d - 0.2, v1, "#3b3430", 0.25);
    }
  }
}
function flowers(ctx, f, u0, u1, v, colours, seed) {
  for (let i = 0; i < 9; i++) {
    const u = u0 + (u1 - u0) * E.hash(seed, i), dv = E.hash(i, seed) * 1.6;
    E.oval(ctx, f, u, v + dv, 0.035, 0.75, i % 3 ? "#4f8a3a" : "#3c6e2c", 6);
  }
  for (let i = 0; i < 8; i++) {
    const u = u0 + (u1 - u0) * E.hash(seed + 7, i), dv = 0.8 + E.hash(i, seed + 7) * 1.4;
    E.oval(ctx, f, u, v + dv, 0.03, 0.6, colours[i % colours.length], 6);
  }
}
function roofEdges(ctx, g, eave, ridge, verge) {
  for (const s of g.slopes) {
    if (!E.visible(s)) continue;
    const [a, b, c, d] = s.pts.map((p) => E.S(...p));
    const edgeOn = E.facing(s) < 0.25, trim = edgeOn ? E.shade(s.colour, 0.55) : verge;
    if (!edgeOn) E.stroke(ctx, [a, b], eave, 1.2);
    E.stroke(ctx, [a, d], trim, 0.9); E.stroke(ctx, [b, c], trim, 0.9);
  }
  E.stroke(ctx, g.ridge.map((p) => E.S(...p)), ridge, 1.6);
}
const depthOf = (x, y) => Iso.depth(x, y);

// ---- the body every style shares: plinth, walls, gable roof, then style details ---------------
function body(p, st) {
  const x0 = p.x + 0.18, y0 = p.y + 0.2, x1 = p.x + p.w - 0.18, y1 = p.y + p.h - 0.32;
  const zp = BASE + st.plinth, zt = zp + st.wallH, zr = zt + st.roofH;
  const len = x1 - x0, dep = y1 - y0, doorU = p.door[0] + 0.5 - x0;
  const plinth = E.box(x0 - 0.04, y0 - 0.04, BASE, x1 + 0.04, y1 + 0.04, zp, st.plinthColour, {
    s: (c, f, w) => st.plinthDeco(c, f, w, st.plinth), n: (c, f, w) => st.plinthDeco(c, f, w, st.plinth),
    e: (c, f, w) => st.plinthDeco(c, f, w, st.plinth), w: (c, f, w) => st.plinthDeco(c, f, w, st.plinth),
  });
  const walls = E.box(x0, y0, zp, x1, y1, zt, st.wall, {
    s: (c, f, w) => st.wallDeco(c, f, w, st.wallH, "front", doorU),
    n: (c, f, w) => st.wallDeco(c, f, w, st.wallH, "back"),
    e: (c, f, w) => st.wallDeco(c, f, w, st.wallH, "side"),
    w: (c, f, w) => st.wallDeco(c, f, w, st.wallH, "side"),
  }).slice(0, 4);
  const g = E.gable(x0, y0, x1, y1, zt, zr, st.overhang, st.roof, st.wall, { slope: st.slopeDeco, end: st.endDeco });
  const draw = (ctx) => {
    E.underside(ctx, g.slopes);
    E.drawFaces(ctx, plinth.slice(0, 4));
    E.drawFaces(ctx, walls);
    Kit.wear(ctx, walls, zp, zt);
    E.drawFaces(ctx, g.ends);
    E.drawFaces(ctx, g.slopes);
    roofEdges(ctx, g, st.eaveColour, st.ridgeColour, st.vergeColour);
    const pl = E.state.place;
    if (pl) Wear.roofGaps(ctx, x0 + 0.3, y0 + 0.3, x1 - 0.6, y1 - 0.6, (zt + zr) / 2, pl);
    if (st.onRoof && (!pl || Wear.rank(pl) < 3)) st.onRoof(ctx, { x0, y0, x1, y1, zt, zr, g });
    if (pl && Wear.rank(pl) >= 3) Wear.rubble(ctx, pl, 3);
  };
  const items = [[depthOf((x0 + x1) / 2, (y0 + y1) / 2), draw, [x0, y0, x1, y1]]];
  if (st.extras) items.push(...st.extras({ x0, y0, x1, y1, zp, zt, zr, doorU, p }));
  items.smoke = st.smoke ? st.smoke({ x0, y0, x1, y1, zt, zr }) : [];  // chimney tops (models.js)
  return items;
}

// ---- A: whitewashed island cottage ---------------------------------------------------------
function styleA(v = {}) {
  const shutter = v.shutter || "#3f7fb0", wall = "#f4efe4", stone = "#d8cfbd";
  return {
    plinth: 2.2, wallH: 17, roofH: 13, overhang: 0.16,
    plinthColour: "#a89b86", wall, roof: v.roof || "#c3603e", eaveColour: "#f7f3ea", ridgeColour: "#8f3f27", vergeColour: "#f7f3ea",
    plinthDeco(c, f, len, h) {
      const joints = [[0, h * 0.5, len, h * 0.5]];
      for (let u = 0.05; u < len; u += 0.3) joints.push([u, 0, u, h]);
      E.lines(c, f, joints, "#8a7e6b", 0.4);
    },
    wallDeco(c, f, len, h, side, doorU) {
      speckle(c, f, len, h, "#e3ddcf", Math.round(len * 22), Math.round(len * 100 + h));
      band(c, f, len, 0, 1.1, "#dcd5c6");                      // damp line at the foot
      band(c, f, len, h - 1.3, h, "#e2dbcc");                   // shadow under the eaves
      quoins(c, f, len, h, stone);
      const wins = side === "front" ? [doorU - 0.82, doorU + 0.82] : side === "back" ? [len * 0.3, len * 0.7] : [len / 2];
      for (const u of wins) {
        if (u < 0.4 || u > len - 0.4) continue;
        E.rect(c, f, u - 0.21, 6, u + 0.21, 13.6, "#c9c1b1");       // reveal
        pane(c, f, u - 0.17, 6.4, u + 0.17, 13.2, "#f7f3ea");
        E.rect(c, f, u - 0.24, 5.4, u + 0.24, 6.2, stone);          // sill
        for (const s of [-1, 1]) {                                    // open shutters
          const a = u + s * 0.23, b = u + s * 0.4;
          E.rect(c, f, Math.min(a, b), 6.2, Math.max(a, b), 13.4, shutter);
          for (let vv = 7; vv < 13.2; vv += 0.9) E.line(c, f, Math.min(a, b) + 0.02, vv, Math.max(a, b) - 0.02, vv, E.shade(shutter, 0.7), 0.35);
        }
        if (side !== "back") {                                        // a window box of geraniums
          E.rect(c, f, u - 0.22, 3.7, u + 0.22, 5.3, "#a5532f");
          flowers(c, f, u - 0.2, u + 0.2, 5, ["#e0384a", "#ff6f86", "#f4f0f0"], Math.round(u * 50));
        }
      }
      if (side === "front") {
        const arch = [];
        for (let i = 0; i <= 10; i++) { const a = Math.PI * (i / 10); arch.push([doorU + Math.cos(a) * 0.27, 11.5 + Math.sin(a) * 2.4]); }
        E.shape(c, f, [[doorU + 0.27, 0], ...arch, [doorU - 0.27, 0]], stone);           // stone surround
        const inner = arch.map(([u, vv]) => [doorU + (u - doorU) * 0.8, 11.5 + (vv - 11.5) * 0.8]);
        E.shape(c, f, [[doorU + 0.216, 0], ...inner, [doorU - 0.216, 0]], shutter);
        E.line(c, f, doorU, 0.4, doorU, 12.8, E.shade(shutter, 0.7), 0.4);
        for (const vv of [2.5, 7]) { E.rect(c, f, doorU - 0.17, vv, doorU - 0.04, vv + 3.4, E.shade(shutter, 0.85)); E.rect(c, f, doorU + 0.04, vv, doorU + 0.17, vv + 3.4, E.shade(shutter, 0.85)); }
        E.oval(c, f, doorU + 0.13, 6.4, 0.025, 0.5, "#d9b44a", 8);
        E.rect(c, f, doorU + 0.42, 10.5, doorU + 0.5, 11, "#2c2c2c");                   // lantern
        E.glass(c, f, [[doorU + 0.4, 8.2], [doorU + 0.52, 8.2], [doorU + 0.52, 10.5], [doorU + 0.4, 10.5]], "#e8d9a6", "#ffe9a8");
        E.rect(c, f, doorU + 0.38, 10.5, doorU + 0.54, 11.1, "#2c2c2c");
        for (let i = 0; i < 26; i++) {                                    // bougainvillea up the corner
          const u = len - 0.12 - E.hash(i, 3) * 0.42 * (1 - i / 34), vv = 0.5 + (i / 26) * (h - 2) + E.hash(3, i) * 1.5;
          E.oval(c, f, u, vv, 0.05, 0.9, i % 4 ? "#c8327f" : "#e65fa5", 7);
          if (i % 3 === 0) E.oval(c, f, u + 0.05, vv - 0.6, 0.04, 0.7, "#3f7a33", 6);
        }
      }
    },
    endDeco(c, f, w, h) {
      speckle(c, f, w, h * 0.7, "#e3ddcf", 14, 77);
      E.oval(c, f, w / 2, h * 0.38, 0.13, 2.2, "#c9c1b1", 14);
      E.oval(c, f, w / 2, h * 0.38, 0.1, 1.7, "#3a3430", 14);
    },
    slopeDeco(c, f, L) {  // barrel tiles: each with a shadow and a highlight, in rows
      const cells = [], shadows = [], lights = [], rows = [];
      for (let v = 0, row = 0; v < 1; v += 0.11, row++) {
        for (let u = (row % 2) * 0.07; u < L; u += 0.14) {
          cells.push([u, v, u + 0.13, v + 0.115, E.vary(f.colour, 0.92 + E.hash(u * 7, row) * 0.16)]);
          shadows.push([u + 0.105, v, u + 0.105, v + 0.11]); lights.push([u + 0.03, v + 0.01, u + 0.03, v + 0.1]);
        }
        rows.push([0, v, L, v]);
      }
      E.rects(c, f, cells); E.lines(c, f, shadows, E.shade(f.colour, 0.72), 0.5);
      E.lines(c, f, lights, E.shade(f.colour, 1.18), 0.4); E.lines(c, f, rows, E.shade(f.colour, 0.66), 0.45);
    },
    smoke: (r) => [[r.x1 - 0.55, (r.y0 + r.y1) / 2, r.zr + 11]],
    onRoof(ctx, r) {
      const cx = r.x1 - 0.55, ym = (r.y0 + r.y1) / 2;
      E.drawFaces(ctx, E.box(cx - 0.17, ym - 0.17, r.zr - 6, cx + 0.17, ym + 0.17, r.zr + 7, wall).slice(0, 4));
      E.drawFaces(ctx, E.box(cx - 0.22, ym - 0.22, r.zr + 7, cx + 0.22, ym + 0.22, r.zr + 8.5, "#c3603e"));
      E.drawFaces(ctx, E.box(cx - 0.07, ym - 0.07, r.zr + 8.5, cx + 0.07, ym + 0.07, r.zr + 11, "#b3542f"));
    },
    extras(b) {
      const out = [];
      const st = E.box(b.p.door[0] + 0.18, b.y1, BASE, b.p.door[0] + 0.82, b.y1 + 0.22, BASE + 1.4, "#cfc6b4");
      out.push([depthOf(b.p.door[0] + 0.5, b.y1 + 0.11), (ctx) => E.drawFaces(ctx, st), [b.p.door[0] + 0.18, b.y1, b.p.door[0] + 0.82, b.y1 + 0.22]]);
      out.push(pot(b.p.door[0] - 0.1, b.y1 + 0.16, "#b5603a", "#4f8a3a"));
      out.push(pot(b.x1 - 0.15, b.y1 + 0.16, "#b5603a", "#6e9e3c"));
      return out;
    },
  };
}


// ---- small props ------------------------------------------------------------------------------
function pot(x, y, colour, leaf) {
  return [depthOf(x, y), (ctx) => {
    const z = Iso.Cam.zoom, [sx, sy] = E.S(x, y, BASE);
    ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.beginPath(); ctx.ellipse(sx, sy, 3.2 * z, 1.4 * z, 0, 0, 7); ctx.fill();
    E.poly(ctx, [[sx - 2.6 * z, sy - 5 * z], [sx + 2.6 * z, sy - 5 * z], [sx + 1.9 * z, sy], [sx - 1.9 * z, sy]], colour);
    E.poly(ctx, [[sx + 0.4 * z, sy - 5 * z], [sx + 2.6 * z, sy - 5 * z], [sx + 1.9 * z, sy], [sx + 0.3 * z, sy]], E.shade(colour, 0.78));
    for (let i = 0; i < 7; i++) {
      const a = (i / 7) * Math.PI * 2, r = 2.4 * z;
      ctx.fillStyle = i % 2 ? leaf : E.shade(leaf, 0.8);
      ctx.beginPath(); ctx.ellipse(sx + Math.cos(a) * r * 0.7, sy - 7.5 * z + Math.sin(a) * r * 0.5, 2 * z, 1.6 * z, a, 0, 7); ctx.fill();
    }
  }, [x - 0.15, y - 0.15, x + 0.15, y + 0.15]];
}
function barrel(ctx, x, y) {
  const z = Iso.Cam.zoom, [sx, sy] = E.S(x, y, BASE), w = 3.4 * z, h = 8 * z;
  ctx.fillStyle = "rgba(0,0,0,0.22)"; ctx.beginPath(); ctx.ellipse(sx, sy, w * 1.1, w * 0.45, 0, 0, 7); ctx.fill();
  const g = ctx.createLinearGradient(sx - w, 0, sx + w, 0);
  g.addColorStop(0, "#8a5a34"); g.addColorStop(0.4, "#a4703f"); g.addColorStop(1, "#5e3c22");
  ctx.fillStyle = g; ctx.fillRect(sx - w, sy - h, 2 * w, h);
  ctx.beginPath(); ctx.ellipse(sx, sy, w, w * 0.4, 0, 0, Math.PI); ctx.fill();
  ctx.fillStyle = "#3d4a52"; ctx.beginPath(); ctx.ellipse(sx, sy - h, w, w * 0.4, 0, 0, 7); ctx.fill();
  ctx.fillStyle = "#5c7a8c"; ctx.beginPath(); ctx.ellipse(sx, sy - h + 0.3 * z, w * 0.82, w * 0.3, 0, 0, 7); ctx.fill();
  ctx.strokeStyle = "#3b3b3b"; ctx.lineWidth = 0.7 * z;
  for (const t of [0.25, 0.75]) { ctx.beginPath(); ctx.ellipse(sx, sy - h * t, w, w * 0.4, 0, 0, Math.PI); ctx.stroke(); }
}
function crate(ctx, x, y) {
  const faces = E.box(x, y, BASE, x + 0.3, y + 0.25, BASE + 4.5, "#9a7650", {
    s: (c, f, w) => { E.line(c, f, 0, 2.2, w, 2.2, "#6e5236", 0.5); E.line(c, f, 0, 0, w, 4.5, "#6e5236", 0.5); },
    e: (c, f, w) => { E.line(c, f, 0, 2.2, w, 2.2, "#6e5236", 0.5); },
    top: (c, f) => { for (let i = 0; i < 4; i++) E.oval(c, f, 0.07 + i * 0.06, 0.12, 0.03, 0.05, "#c8d3da", 8); },
  });
  E.drawFaces(ctx, faces);
}
function woodpile(ctx, x, y) {
  const faces = E.box(x, y, BASE, x + 0.45, y + 0.22, BASE + 5, "#7a5638", {
    s: (c, f, w) => {
      for (let r = 0; r < 3; r++) for (let i = 0; i < 4; i++) {
        const u = 0.06 + i * 0.11 + (r % 2) * 0.05, vv = 0.9 + r * 1.6;
        if (u > w - 0.04) continue;
        E.oval(c, f, u, vv, 0.05, 0.8, "#c69b6d", 10); E.oval(c, f, u, vv, 0.025, 0.4, "#a67c52", 8);
      }
    },
  });
  E.drawFaces(ctx, faces);
}

window.Houses = { styleA, body, BASE, pane, flowers, quoins, speckle, roofEdges, pot, barrel, crate, woodpile };
})();
