// Parts of the farm and the graveyard: hay bales, the scarecrow, iron railings, gate pillars and
// headstones.
(() => {
"use strict";
const E = Eng, K = Kit, { S, mark, ring, drum, BASE } = OutdoorKit;

function bales(x, y) {
  return mark(K.prop(x, y, x + 1.25, y + 0.65, (ctx) => {
    for (const [du, dv, z0] of [[0, 0, 0], [0.62, 0, 0], [0.3, 0.05, 4.5]]) E.drawFaces(ctx, E.box(x + du, y + dv, BASE + z0, x + du + 0.6, y + dv + 0.6 - (z0 ? 0.1 : 0), BASE + z0 + 4.5, "#d8b860", {
      s: (g, f, w) => { for (let v = 1; v < 4.5; v += 1.1) E.line(g, f, 0, v, w, v, "#b8983e", 0.4); E.line(g, f, w * 0.3, 0, w * 0.3, 4.5, "#7a5a2a", 0.4); E.line(g, f, w * 0.7, 0, w * 0.7, 4.5, "#7a5a2a", 0.4); },
      e: (g, f, w) => { for (let v = 1; v < 4.5; v += 1.1) E.line(g, f, 0, v, w, v, "#b8983e", 0.4); }, topColour: "#e4c870",
    }));
  }), 12);
}
function scarecrow(x, y) {
  return mark(K.prop(x - 0.1, y - 0.1, x + 0.1, y + 0.1, (ctx) => {
    const [sx, sy] = S(x, y, BASE), z = Iso.Cam.zoom;
    ctx.fillStyle = "#6b4a2b"; ctx.fillRect(sx - 0.8 * z, sy - 24 * z, 1.6 * z, 24 * z); ctx.fillRect(sx - 8 * z, sy - 18 * z, 16 * z, 1.4 * z);
    E.poly(ctx, [[sx - 5 * z, sy - 19 * z], [sx + 5 * z, sy - 19 * z], [sx + 4 * z, sy - 9 * z], [sx - 4 * z, sy - 9 * z]], "#3a6aa0");
    for (const d of [-1, 1]) E.poly(ctx, [[sx + d * 5 * z, sy - 19 * z], [sx + d * 8 * z, sy - 18.6 * z], [sx + d * 8 * z, sy - 15.6 * z], [sx + d * 4.6 * z, sy - 16 * z]], "#3a6aa0");
    ctx.fillStyle = "#e8cc6a"; for (const d of [-1, 1]) ctx.fillRect(sx + d * 8.6 * z - 0.8 * z, sy - 18.4 * z, 1.6 * z, 2.6 * z);
    ctx.fillStyle = "#e4d0a0"; ctx.beginPath(); ctx.arc(sx, sy - 22 * z, 3 * z, 0, 7); ctx.fill();
    ctx.fillStyle = "#c8a050"; ctx.beginPath(); ctx.ellipse(sx, sy - 24.4 * z, 5.6 * z, 1.6 * z, 0, 0, 7); ctx.fill(); ctx.fillRect(sx - 2.6 * z, sy - 28 * z, 5.2 * z, 3.6 * z);
    ctx.fillStyle = "#2a2a2a"; ctx.fillRect(sx - 1.4 * z, sy - 22.6 * z, 0.8 * z, 0.8 * z); ctx.fillRect(sx + 0.6 * z, sy - 22.6 * z, 0.8 * z, 0.8 * z);
  }), 32);
}
// Iron railings on a low stone plinth, with a gap [g0, g1] for the gate.
function railing(x0, y0, x1, y1, g) {
  return mark(K.prop(Math.min(x0, x1) - 0.05, Math.min(y0, y1) - 0.05, Math.max(x0, x1) + 0.05, Math.max(y0, y1) + 0.05, (ctx) => {
    const zm = Iso.Cam.zoom, len = Math.hypot(x1 - x0, y1 - y0), p = (t) => [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t];
    for (const [a, b] of g ? [[0, g[0]], [g[1], 1]] : [[0, 1]]) {
      if (b - a < 1e-3) continue;
      const [ax, ay] = p(a), [bx, by] = p(b);
      E.drawFaces(ctx, E.box(Math.min(ax, bx) - 0.05, Math.min(ay, by) - 0.05, BASE, Math.max(ax, bx) + 0.05, Math.max(ay, by) + 0.05, BASE + 2.4, "#b0a898"));
      ctx.strokeStyle = "#26282c"; ctx.lineWidth = 0.6 * zm; ctx.beginPath();
      for (let t = a; t <= b + 1e-6; t += 0.1 / len) { const [x, y] = p(t); ctx.moveTo(...S(x, y, BASE + 2.4)); ctx.lineTo(...S(x, y, BASE + 10)); }
      for (const h of [4, 9]) { ctx.moveTo(...S(ax, ay, BASE + h)); ctx.lineTo(...S(bx, by, BASE + h)); }
      ctx.stroke(); ctx.fillStyle = "#26282c"; ctx.beginPath();
      for (let t = a; t <= b + 1e-6; t += 0.1 / len) { const [sx, sy] = S(...p(t), BASE + 10); ctx.moveTo(sx - 0.8 * zm, sy); ctx.lineTo(sx + 0.8 * zm, sy); ctx.lineTo(sx, sy - 2 * zm); }
      ctx.fill();
    }
  }), 14);
}
function pillar(x, y) {
  return mark(K.prop(x - 0.1, y - 0.1, x + 0.1, y + 0.1, (ctx) => {
    E.drawFaces(ctx, E.box(x - 0.1, y - 0.1, BASE, x + 0.1, y + 0.1, BASE + 13, "#b0a898"));
    drum(ctx, x, y, BASE + 13, BASE + 14, 0.11, "#c4bcae");
    const [sx, sy] = S(x, y, BASE + 16.2); ctx.fillStyle = "#c4bcae"; ctx.beginPath(); ctx.arc(sx, sy, 2.2 * Iso.Cam.zoom, 0, 7); ctx.fill();
  }), 20);
}
// A headstone on its mound: rounded, a cross, an obelisk or a flat-topped slab, by turn.
function headstone(x, y, i) {
  const kind = i % 4, grey = ["#a8a8a0", "#b8b2a4", "#9a9e9a", "#c4bcae"][kind];
  return mark(K.prop(x, y, x + 0.45, y + 0.6, (ctx) => {
    E.poly(ctx, [S(x + 0.02, y + 0.14, BASE), S(x + 0.43, y + 0.14, BASE), S(x + 0.43, y + 0.6, BASE), S(x + 0.02, y + 0.6, BASE)], "#6e9a4e");
    E.drawFaces(ctx, E.box(x + 0.04, y + 0.16, BASE, x + 0.41, y + 0.58, BASE + 1, "#7aa858"));
    if (i % 3 === 0) for (let n = 0; n < 4; n++) { const [sx, sy] = S(x + 0.12 + n * 0.07, y + 0.3, BASE + 1); ctx.fillStyle = ["#e0566a", "#f4f0e6", "#f2c94c", "#8e4585"][n]; ctx.beginPath(); ctx.arc(sx, sy, Iso.Cam.zoom, 0, 7); ctx.fill(); }
    if (kind === 1) {
      E.drawFaces(ctx, E.box(x + 0.19, y + 0.03, BASE, x + 0.26, y + 0.1, BASE + 15, grey));
      E.drawFaces(ctx, E.box(x + 0.09, y + 0.03, BASE + 9.5, x + 0.36, y + 0.1, BASE + 11.5, grey));
    } else if (kind === 2) {
      E.drawFaces(ctx, E.box(x + 0.1, y, BASE, x + 0.35, y + 0.14, BASE + 3, E.shade(grey, 0.9)));
      E.drawFaces(ctx, E.box(x + 0.16, y + 0.03, BASE + 3, x + 0.29, y + 0.11, BASE + 15, grey));
      const t = S(x + 0.225, y + 0.07, BASE + 18), a = S(x + 0.16, y + 0.11, BASE + 15), b = S(x + 0.29, y + 0.11, BASE + 15), c = S(x + 0.29, y + 0.03, BASE + 15);
      E.poly(ctx, [t, a, b], E.shade(grey, 1.05)); E.poly(ctx, [t, b, c], E.shade(grey, 0.75));
    } else {
      const top = kind === 0 ? 10 : 8, faces = E.box(x + 0.06, y + 0.04, BASE, x + 0.39, y + 0.12, BASE + top, grey, {
        s: (g, f, w) => E.lines(g, f, [[0.08, top - 2.2, w - 0.08, top - 2.2], [0.1, top - 3.8, w - 0.1, top - 3.8], [0.12, top - 5, w - 0.12, top - 5]], E.shade(grey, 0.64), 0.45),
      });
      E.drawFaces(ctx, faces);
      if (kind === 0) for (const f of [faces[0], faces[1]]) if (E.visible(f)) E.shape(ctx, f, K.arch(0.165, 0.165, top, 3.2), grey);
      if (kind === 3) E.drawFaces(ctx, E.box(x + 0.03, y + 0.02, BASE + top, x + 0.42, y + 0.14, BASE + top + 1, E.shade(grey, 1.05)));
    }
  }), 22);
}

window.OutdoorFarm = { bales, scarecrow, railing, pillar, headstone };
})();
