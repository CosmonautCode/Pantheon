// The supply boat (doc 34 section 7): a small modern motor cargo ferry, drawn along its course.
// A white hull with a blue waterline stripe and a pointed bow, cargo crates on a grey deck, the
// wheelhouse aft with its windows facing forward, a red funnel, a radar mast, and a wake of foam
// while it moves. Boat.draw(ctx, cx, cy, now, dir, moving): (cx, cy) its middle in tiles, dir
// the unit vector its bow points along.
"use strict";
(() => {
  const S = (x, y, z) => Iso.screen(x, y, z);

  // A footprint (points in tiles) raised from z0 to z1: the far sides first, then the top.
  function prism(ctx, foot, z0, z1, side, top) {
    const faces = foot.map((p, i) => [p, foot[(i + 1) % foot.length]])
      .sort((a, b) => Iso.depth((a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2) - Iso.depth((b[0][0] + b[1][0]) / 2, (b[0][1] + b[1][1]) / 2));
    faces.forEach(([p, q], i) => Ground.poly(ctx, [S(p[0], p[1], z1), S(q[0], q[1], z1), S(q[0], q[1], z0), S(p[0], p[1], z0)],
      Ground.shade(side, 0.62 + (0.25 * i) / faces.length)));
    Ground.poly(ctx, foot.map(([x, y]) => S(x, y, z1)), top);
  }

  function draw(ctx, cx, cy, now, dir, moving) {
    const [ux, uy] = dir, [nx, ny] = [-uy, ux];
    const at = (u, v) => [cx + ux * u + nx * v, cy + uy * u + ny * v];
    const rect = (u0, u1, v0, v1) => [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)];
    const bob = Math.sin(now / 800) * 0.8, z = Iso.Cam.zoom;
    if (moving) {  // the wake: two fading lines of foam spreading from the stern
      ctx.save(); ctx.globalAlpha = 0.35;
      for (const s of [1, -1]) Ground.poly(ctx, [S(...at(-1.9, 0.5 * s), 0), S(...at(-5.5, 2.2 * s), 0), S(...at(-5.5, 1.6 * s), 0), S(...at(-1.9, 0.2 * s), 0)], "#eef6fa");
      ctx.restore();
    }
    const hull = [at(2.2, 0), at(1.2, 0.75), at(-1.9, 0.75), at(-1.9, -0.75), at(1.2, -0.75)];
    prism(ctx, hull, -1 + bob, 1.5 + bob, "#1f5f8b", "#1f5f8b");  // the waterline stripe
    prism(ctx, hull, 1.5 + bob, 5 + bob, "#e9eef1", "#8a949c");   // the hull, and the deck on it
    prism(ctx, rect(0.4, 1.1, -0.5, -0.02), 5 + bob, 8 + bob, "#c0392b", "#d9503f");  // crates
    prism(ctx, rect(0.4, 1.1, 0.02, 0.5), 5 + bob, 8 + bob, "#e3a33b", "#f0b75a");
    prism(ctx, rect(-0.6, 0.3, -0.45, 0.45), 5 + bob, 7.5 + bob, "#2e86c1", "#4a9fd6");
    const house = rect(-1.8, -0.8, -0.55, 0.55);
    prism(ctx, house, 5 + bob, 11.5 + bob, "#f4f6f7", "#5d6870");  // the wheelhouse
    if (Iso.depth(...at(-0.8, 0)) > Iso.depth(...at(-1.3, 0))) {  // its windows, when they face us
      Ground.poly(ctx, [S(...at(-0.79, -0.45), 10.5 + bob), S(...at(-0.79, 0.45), 10.5 + bob), S(...at(-0.79, 0.45), 8.5 + bob), S(...at(-0.79, -0.45), 8.5 + bob)], "#1d2a33");
    }
    prism(ctx, rect(-1.6, -1.2, -0.18, 0.18), 11.5 + bob, 15 + bob, "#c0392b", "#1b1b1b");  // the funnel
    const [m0, m1] = [S(...at(-1.0, 0), 11.5 + bob), S(...at(-1.0, 0), 18 + bob)];
    ctx.strokeStyle = "#3b4650"; ctx.lineWidth = 1.2 * z;
    ctx.beginPath(); ctx.moveTo(m0[0], m0[1]); ctx.lineTo(m1[0], m1[1]); ctx.stroke();  // the radar mast
    const [r0, r1] = [S(...at(-1.0, -0.35), 17 + bob), S(...at(-1.0, 0.35), 17 + bob)];
    ctx.beginPath(); ctx.moveTo(r0[0], r0[1]); ctx.lineTo(r1[0], r1[1]); ctx.stroke();
  }

  window.Boat = { draw };
})();
