// The detailed models' kit: a body (plinth, walls, roof, and the wear its state shows) and the
// wall details every building uses: brick, stone, boards, windows, doors and signs.
(() => {
"use strict";
const E = Eng, BASE = 6;

// ---- wall surfaces ---------------------------------------------------------------------------
function brick(c, f, len, h, mortar = "#c9b8a2", course = 1.1) {
  const rows = [], joints = [];
  for (let v = 0, k = 0; v < h; v += course, k++) {
    rows.push([0, v, len, v]);
    for (let u = (k % 2) * 0.07; u < len; u += 0.14) joints.push([u, v, u, v + course]);
  }
  E.lines(c, f, rows, mortar, 0.25); E.lines(c, f, joints, mortar, 0.22);
}
function ashlar(c, f, len, h, colour, course = 2.4, block = 0.42) {
  const list = [];
  for (let v = 0, k = 0; v < h; v += course, k++) {
    for (let u = (k % 2) * block / 2 - block / 2; u < len; u += block) {
      list.push([Math.max(0, u + 0.012), v + 0.12, Math.min(len, u + block - 0.012), Math.min(h, v + course - 0.05), E.vary(colour, 0.94 + E.hash(u * 7, k) * 0.12)]);
    }
  }
  E.rects(c, f, list);
}
function rubble(c, f, len, h, colour) {
  const list = [];
  for (let v = 0, row = 0; v < h; v += 2.1, row++) {
    let u = -E.hash(row, 2) * 0.2;
    while (u < len) {
      const w = 0.16 + E.hash(u * 11, row) * 0.24;
      list.push([Math.max(0, u + 0.012), v + 0.15, Math.min(len, u + w - 0.012), Math.min(h, v + 2.0), E.vary(colour, 0.88 + E.hash(row, u * 13) * 0.22)]);
      u += w;
    }
  }
  E.rects(c, f, list);
}
function boards(c, f, len, h, colour, step = 1.3) {
  const rows = [];
  for (let v = step; v < h; v += step) rows.push([0, v, len, v]);
  E.lines(c, f, rows, E.shade(colour, 0.72), 0.35);
}
function ribs(c, f, len, h, colour) {
  const light = [], dark = [];
  for (let u = 0.03; u < len; u += 0.07) { light.push([u, 0, u, h]); dark.push([u + 0.03, 0, u + 0.03, h]); }
  E.lines(c, f, light, E.shade(colour, 1.14), 0.35); E.lines(c, f, dark, E.shade(colour, 0.78), 0.35);
}
function band(c, f, len, v0, v1, colour) { E.rect(c, f, 0, v0, len, v1, colour); }
function pilasters(c, f, len, h, colour, every = 1.2, w = 0.12) {
  for (let u = 0; u <= len + 0.01; u += len / Math.max(1, Math.round(len / every))) {
    const a = Math.max(0, Math.min(len - w, u - w / 2));
    E.rect(c, f, a, 0, a + w, h, colour); E.rect(c, f, a + w * 0.65, 0, a + w, h, E.shade(colour, 0.85));
  }
}

// ---- openings -------------------------------------------------------------------------------
function arch(u, w, v, rise, n = 10) {
  const pts = [];
  for (let i = 0; i <= n; i++) { const a = Math.PI * (i / n); pts.push([u + Math.cos(a) * w, v + Math.sin(a) * rise]); }
  return pts;
}
// A window at u between v0 and v1, half width w. o: frame, bars, sill, lintel, arch, shutter, iron.
function window_(c, f, u, v0, v1, w, o = {}) {
  const frame = o.frame || "#f3f0ea";
  if (E.board(c, f, [[u - w, v0], [u + w, v0], [u + w, v1], [u - w, v1]])) return;
  if (o.lintel) E.rect(c, f, u - w - 0.05, v1, u + w + 0.05, v1 + 1.4, o.lintel);
  if (o.arch) {
    E.shape(c, f, [[u + w, v0], ...arch(u, w, v1 - w * 6, w * 6), [u - w, v0]], frame);
    const iw = w * 0.82;
    E.glass(c, f, [[u + iw, v0 + 0.4], ...arch(u, iw, v1 - w * 6, w * 5.6), [u - iw, v0 + 0.4]], "#4f7896", "#ffcf6e");
    E.line(c, f, u, v0 + 0.4, u, v1 - 0.4, frame, 0.5);
    E.line(c, f, u - iw, (v0 + v1) / 2, u + iw, (v0 + v1) / 2, frame, 0.5);
  } else {
    E.rect(c, f, u - w, v0, u + w, v1, frame);
    Houses.pane(c, f, u - w * 0.8, v0 + 0.4, u + w * 0.8, v1 - 0.4, frame, o.bars || "cross");
    if (o.bars === "grid") for (let k = 1; k < 4; k++) { const uu = u - w * 0.8 + (w * 1.6 * k) / 4; E.line(c, f, uu, v0 + 0.4, uu, v1 - 0.4, frame, 0.35); E.line(c, f, u - w * 0.8, v0 + ((v1 - v0) * k) / 4, u + w * 0.8, v0 + ((v1 - v0) * k) / 4, frame, 0.35); }
  }
  if (o.iron) for (let k = 1; k < 4; k++) E.line(c, f, u - w + (2 * w * k) / 4, v0 + 0.3, u - w + (2 * w * k) / 4, v1 - 0.3, "#2c2c30", 0.45);
  if (o.sill !== false) E.rect(c, f, u - w - 0.04, v0 - 0.8, u + w + 0.04, v0, o.sill || "#d8d0c0");
  if (o.shutter) for (const s of [-1, 1]) {
    const a = u + s * (w + 0.02), b = u + s * (w + 0.17);
    E.rect(c, f, Math.min(a, b), v0 + 0.2, Math.max(a, b), v1 - 0.2, o.shutter);
  }
}
// A door at u, half width w, height h. o: colour, frame, arch, transom, double, lamp.
function door(c, f, u, w, h, o = {}) {
  const col = o.colour || "#5a3b22", frame = o.frame || "#e8e2d4";
  if (o.arch) {
    E.shape(c, f, [[u + w + 0.07, 0], ...arch(u, w + 0.07, h, w * 7), [u - w - 0.07, 0]], frame);
    E.shape(c, f, [[u + w, 0], ...arch(u, w, h, w * 6.2), [u - w, 0]], col);
  } else {
    E.rect(c, f, u - w - 0.07, 0, u + w + 0.07, h + (o.transom ? 3 : 0.8), frame);
    E.rect(c, f, u - w, 0, u + w, h, col);
    if (o.transom) E.glass(c, f, [[u - w, h + 0.4], [u + w, h + 0.4], [u + w, h + 2.6], [u - w, h + 2.6]], "#6f93ad", "#ffd98a");
  }
  if (o.double) E.line(c, f, u, 0.2, u, h - 0.2, E.shade(col, 0.6), 0.5);
  for (const s of o.double ? [-1, 1] : [0]) {
    const uu = u + s * w * 0.5;
    E.rect(c, f, uu - w * (o.double ? 0.32 : 0.6), h * 0.12, uu - 0.02, h * 0.45, E.shade(col, 0.86));
    E.rect(c, f, uu + 0.02, h * 0.12, uu + w * (o.double ? 0.32 : 0.6), h * 0.45, E.shade(col, 0.86));
  }
  E.oval(c, f, u + (o.double ? 0.06 : w * 0.7), h * 0.5, 0.025, 0.45, "#d9b44a", 8);
}
// A sign board with painted letters.
function sign(c, f, u, v, text, px, bg, fg, halfW, border = "#3a2a1a") {
  E.rect(c, f, u - halfW - 0.04, v - 0.6, u + halfW + 0.04, v + px * 1.1 + 0.6, border);
  E.rect(c, f, u - halfW, v - 0.3, u + halfW, v + px * 1.1 + 0.3, bg);
  E.label(c, f, u, v + px * 0.2, text, px, fg);
}

// ---- roofs ------------------------------------------------------------------------------------
function tiles(kind) {
  return (c, f, L) => {
    const rows = kind === "slate" ? 0.075 : kind === "metal" ? 1 : 0.1;
    if (kind === "metal") {
      const light = [], dark = [];
      for (let u = 0.03; u < L; u += 0.09) { light.push([u, 0, u, 1]); dark.push([u + 0.04, 0, u + 0.04, 1]); }
      E.lines(c, f, light, E.shade(f.colour, 1.2), 0.45); E.lines(c, f, dark, E.shade(f.colour, 0.75), 0.45);
      return;
    }
    const cells = [], courses = [];
    for (let v = 0, row = 0; v < 1; v += rows, row++) {
      for (let u = (row % 2) * 0.06; u < L; u += 0.12) cells.push([u + 0.006, v, u + 0.114, v + rows, E.vary(f.colour, 0.88 + E.hash(u * 3, row) * 0.24)]);
      courses.push([0, v, L, v]);
    }
    E.rects(c, f, cells); E.lines(c, f, courses, E.shade(f.colour, 0.62), 0.45);
  };
}
// A flat roof: its top, and a parapet around the edge (the far sides first).
function flat(ctx, x0, y0, x1, y1, z, top, par, ph, deco) {
  E.drawFaces(ctx, [E.box(x0, y0, z - 0.5, x1, y1, z, top, { top: deco })[4]]);
  const t = 0.08, parts = [[x0, y0, x1, y0 + t], [x0, y1 - t, x1, y1], [x0, y0, x0 + t, y1], [x1 - t, y0, x1, y1]];
  parts.map((b) => [Iso.depth((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), b]).sort((a, b) => a[0] - b[0])
    .forEach(([, b]) => E.drawFaces(ctx, E.box(b[0], b[1], z, b[2], b[3], z + ph, par)));
}
// Cracks down each wall the camera sees, as the place's state worsens.
function wear(ctx, walls, z0, z1) {
  const p = E.state.place;
  if (p) walls.forEach((f, i) => E.visible(f) && Wear.cracks(ctx, f.pts[0], f.pts[1], z0, z1, p, i));
}
// A body: plinth, walls (walls(c, f, len, h, side): side front/back/left/right), and a roof
// {type: gable|flat, axis, rise, o, colour, kind, end, par, parH}. after(ctx, r): on top.
function body(s) {
  const { x0, y0, x1, y1 } = s, z0 = s.z0 ?? BASE, zp = z0 + (s.plinth ? s.plinth.h : 0), zt = zp + s.h;
  const SIDE = { s: "front", n: "back", e: "right", w: "left" }, dw = {}, dp = {};
  for (const k of "snew") { dw[k] = (c, f, w) => s.walls && s.walls(c, f, w, s.h, SIDE[k]); dp[k] = (c, f, w) => s.plinth?.deco && s.plinth.deco(c, f, w, s.plinth.h, SIDE[k]); }
  const walls = E.box(x0, y0, zp, x1, y1, zt, s.wall, dw).slice(0, 4);
  const plinth = s.plinth ? E.box(x0 - 0.05, y0 - 0.05, z0, x1 + 0.05, y1 + 0.05, zp, s.plinth.colour, dp).slice(0, 4) : null;
  const R = s.roof || { type: "flat" }, r = { x0, y0, x1, y1, zp, zt, zr: zt + (R.rise || 0) };
  const g = R.type === "gable" ? E.gable(x0, y0, x1, y1, zt, zt + R.rise, R.o ?? 0.15, R.colour, s.wall, { slope: tiles(R.kind), end: R.end }, R.axis || "x") : null;
  const draw = (ctx) => {
    if (g) E.underside(ctx, g.slopes);
    if (plinth) E.drawFaces(ctx, plinth);
    E.drawFaces(ctx, walls);
    wear(ctx, walls, zp, zt);
    if (g) { E.drawFaces(ctx, g.ends); E.drawFaces(ctx, g.slopes); Houses.roofEdges(ctx, g, R.eave || E.shade(R.colour, 0.6), R.ridge || E.shade(R.colour, 0.55), R.verge || E.shade(R.colour, 0.6)); }
    else flat(ctx, x0, y0, x1, y1, zt, R.colour || "#8d8a84", R.par || E.shade(s.wall, 0.95), R.parH ?? 2.2, R.deco);
    const p = E.state.place;
    if (p) Wear.roofGaps(ctx, x0 + 0.3, y0 + 0.3, x1 - 0.6, y1 - 0.6, R.type === "gable" ? zt + R.rise / 2 : zt, p);
    if (s.after) s.after(ctx, r);
    if (p && Wear.rank(p) >= 3) Wear.rubble(ctx, p, 3);  // unsafe: stone already falling
  };
  return [Iso.depth((x0 + x1) / 2, (y0 + y1) / 2), draw, [x0, y0, x1, y1]];
}
// An item that only draws: a prop with its footprint.
function prop(x0, y0, x1, y1, draw) { return [Iso.depth((x0 + x1) / 2, (y0 + y1) / 2), draw, [x0, y0, x1, y1]]; }
function lampPost(x, y, h = 20) {
  return prop(x - 0.1, y - 0.1, x + 0.1, y + 0.1, (ctx) => {
    const z = Iso.Cam.zoom, [bx, by] = E.S(x, y, BASE), [, ty] = E.S(x, y, BASE + h);
    ctx.fillStyle = "#2c2f36"; ctx.fillRect(bx - 0.8 * z, ty, 1.6 * z, by - ty);
    ctx.fillRect(bx - 1.6 * z, by - 2 * z, 3.2 * z, 2 * z);
    E.emit(ctx, [[bx - 2.4 * z, ty], [bx + 2.4 * z, ty], [bx + 1.6 * z, ty - 3.6 * z], [bx - 1.6 * z, ty - 3.6 * z]], "#e8dfb8", "#ffe39a");
    E.poly(ctx, [[bx - 2.8 * z, ty - 3.6 * z], [bx + 2.8 * z, ty - 3.6 * z], [bx, ty - 6 * z]], "#2c2f36");
  });
}
function bench(x, y, colour = "#8a5a32") {
  return prop(x, y, x + 0.5, y + 0.16, (ctx) => {
    E.drawFaces(ctx, E.box(x, y, BASE + 2.6, x + 0.5, y + 0.16, BASE + 3.4, colour));
    E.drawFaces(ctx, E.box(x, y, BASE + 3.4, x + 0.5, y + 0.04, BASE + 6, colour));
    for (const xx of [x + 0.04, x + 0.42]) E.drawFaces(ctx, E.box(xx, y + 0.04, BASE, xx + 0.04, y + 0.12, BASE + 2.6, "#3a3a3a"));
  });
}
function shrub(x, y, r = 0.22, colour = "#4f8a3a") {
  return prop(x - r, y - r, x + r, y + r, (ctx) => {
    const z = Iso.Cam.zoom, [sx, sy] = E.S(x, y, BASE), R = r * E.KU * z;
    ctx.fillStyle = "rgba(0,0,0,0.2)"; ctx.beginPath(); ctx.ellipse(sx, sy, R, R * 0.45, 0, 0, 7); ctx.fill();
    for (let i = 0; i < 7; i++) {
      const a = (i / 7) * Math.PI * 2;
      ctx.fillStyle = E.shade(colour, 0.8 + (i % 3) * 0.12);
      ctx.beginPath(); ctx.ellipse(sx + Math.cos(a) * R * 0.45, sy - R * 0.7 + Math.sin(a) * R * 0.3, R * 0.55, R * 0.48, 0, 0, 7); ctx.fill();
    }
    ctx.fillStyle = E.shade(colour, 1.15); ctx.beginPath(); ctx.ellipse(sx - R * 0.2, sy - R * 1.05, R * 0.45, R * 0.35, 0, 0, 7); ctx.fill();
  });
}

window.Kit = { wear, BASE, brick, ashlar, rubble, boards, ribs, band, pilasters, arch, window: window_, door, sign, tiles, flat, body, prop, lampPost, bench, shrub };
})();
