// Snow on the map (plan 39, feature 10; the user's wish of 2026-12-23): it falls while it snows,
// and as it lies deeper the island turns white: the ground, every roof and ledge that looks up, the
// foot of each wall and the trees. In winter it only grows; it melts after (seasons.py). The
// depth comes in steps, so the cached images of the ground, buildings and trees are drawn again
// only when it crosses one. Loaded after model_trees.js and before trees.js.
"use strict";
window.Snow = (() => {
  const E = Eng, S = (x, y, z) => Iso.screen(x, y, z);
  const WHITE = "#f3f7fc", LIP = "#c9d8ea";
  const W = { depth: 0 };  // 0, then patches (0.35), then a cover (0.6 to 1)

  // The server's depth (0 to 100) in five steps.
  const level = (d) => (d < 10 ? 0 : d < 30 ? 0.35 : d < 55 ? 0.6 : d < 80 ? 0.85 : 1);

  function set(depth) {
    const next = level(depth || 0);
    if (next === W.depth) return;
    W.depth = next;
    for (const c of [window.Models, window.Trees, window.Outdoor, window.Ground]) c?.clear?.();
  }

  // ---- what looks up: roofs, ledges and tops get a raised cover, walls a drift at their foot ---
  function cover(ctx, f) {
    const up = f.n[2], d = W.depth;
    if (up < 0.25) return;
    if (E.facing(f) < 0.3) { if (d >= 0.5) E.poly(ctx, f.pts.map((p) => S(...p)), "#c3d1e2"); return; }
    const low = f.pts.map((p) => S(...p)), z = Iso.Cam.zoom;
    if (d < 0.5) {  // thin: patches, with the roof between them
      ctx.save(); ctx.beginPath(); low.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.clip();
      const xs = low.map((p) => p[0]), ys = low.map((p) => p[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), w = Math.max(...xs) - x0, h = Math.max(...ys) - y0;
      const n = Math.min(300, Math.ceil((w * h) / (9 * z * z)));
      ctx.fillStyle = E.shade(WHITE, E.light(f) / 1.06);
      for (let i = 0; i < n; i++) { ctx.beginPath(); ctx.ellipse(x0 + E.hash(i, x0) * w, y0 + E.hash(y0, i) * h, (0.8 + E.hash(i, 5) * 2.6) * z * (0.5 + d), (0.4 + E.hash(i, 9) * 1.1) * z * (0.5 + d), 0, 0, 7); ctx.fill(); }
      ctx.restore(); return;
    }
    const t = (0.6 + 2.2 * d) * Math.min(1, up + 0.25), top = f.pts.map((p) => S(p[0], p[1], p[2] + t));
    for (let i = 0; i < low.length; i++) { const j = (i + 1) % low.length; E.poly(ctx, [top[i], top[j], low[j], low[i]], LIP); }
    E.poly(ctx, top, E.shade(WHITE, Math.min(0.985, E.light(f) / 1.06)));
  }
  function drift(ctx, f) {
    if (W.depth < 0.5 || Math.abs(f.n[2]) > 0.1 || f.pts.length !== 4) return;
    const zs = f.pts.map((p) => p[2]), base = Math.min(...zs);
    if (base > 7.5 || Math.max(...zs) - base < 5) return;
    const low = f.pts.filter((p) => p[2] < base + 0.1);
    if (low.length !== 2) return;
    const [a, b] = low, n = Math.max(3, Math.round(Math.hypot(a[0] - b[0], a[1] - b[1]) * 5)), pts = [S(...a)];
    for (let i = 0; i <= n; i++) { const t = i / n; pts.push(S(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, base + 0.8 + E.hash(i, a[0] * 3 + b[1]) * 2.2 * W.depth)); }
    pts.push(S(...b)); E.poly(ctx, pts, E.shade(WHITE, 0.94));
  }
  const plain = E.drawFaces, plainCyl = E.cylinder;
  E.drawFaces = (ctx, faces) => {
    if (W.depth <= 0 || E.state.pass !== "scene") return plain(ctx, faces);
    for (const f of faces) { if (!E.visible(f)) continue; plain(ctx, [f]); cover(ctx, f); drift(ctx, f); }
  };
  if (plainCyl) E.cylinder = (ctx, x, y, z0, z1, r, colour, top) => plainCyl(ctx, x, y, z0, z1, r, colour, W.depth >= 0.5 && E.state.pass === "scene" ? WHITE : top);

  // ---- the ground: one tile at a time, into the cached terrain image (ground.js) -------------
  const ROAD = new Set([".", "D"]), BARE = new Set(["~", "w"]);  // paved places (P) lie white
  function tile(ctx, P, x, y, ch, z) {
    const d = W.depth;
    if (!d || BARE.has(ch)) return;
    const q = [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1]].map(([a, b]) => P(a, b, z)), r = E.hash(x, y);
    const dot = (u, v, c, rx, ry) => { const [sx, sy] = P(x + u, y + v, z), k = Math.abs(q[1][0] - q[0][0]) / 22; ctx.fillStyle = c; ctx.beginPath(); ctx.ellipse(sx, sy, rx * k, ry * k, 0, 0, 7); ctx.fill(); };
    if (ROAD.has(ch) || ch === "W") {  // trodden: grey-white, the stones or planks show through
      ctx.globalAlpha = (ch === "W" ? 0.45 : 0.72) * d; Ground.poly(ctx, q, "#dfe5ec"); ctx.globalAlpha = 1;
      for (let i = 0; i < 4; i++) dot(0.15 + E.hash(i, x * 3 + y) * 0.7, 0.15 + E.hash(y * 5 + x, i) * 0.7, "rgba(150,152,158,0.5)", 1.7, 0.8);
      return;
    }
    if (d < 0.5) {  // patches
      for (let i = 0; i < 5; i++) if (E.hash(x * 5 + i, y) < d * 1.6) dot(0.2 + E.hash(i, x + y) * 0.6, 0.2 + E.hash(y, i + x) * 0.6, "#eef3f9", 6, 3);
      return;
    }
    ctx.globalAlpha = Math.min(1, d * 1.15); Ground.poly(ctx, q, E.shade("#eef3f9", 0.965 + r * 0.05)); ctx.globalAlpha = 1;
    if (r > 0.62) dot(r, 1 - r, "#dbe5f0", 5, 2);
  }

  // ---- the trees: snow along each tier of the cone tree and the spruce, a cap on the rest ------
  const T = TreeShapes;
  function tier(ctx, sx, top, bottom, w, z, n) {
    const pts = [[sx, top - 0.6 * z]], y = top + (bottom - top) * 0.62;
    for (let i = 0; i <= n; i++) { const t = i / n; pts.push([sx + w * 0.66 * (1 - 2 * t), y + (i % 2 ? 1.8 : -1) * z + Math.abs(0.5 - t) * 2 * z]); }
    E.poly(ctx, pts, WHITE);
    E.poly(ctx, [[sx, top - 0.6 * z], [sx + w * 0.66, y + z], [sx + w * 0.3, y - 0.5 * z], [sx, y]], "#d8e4f1");
  }
  const cone = T.cone, spruce = T.spruce, cypress = T.cypress, broadleaf = T.broadleaf;
  T.cone = (ctx, sx, sy, z, k = 0.5, ...rest) => {
    cone(ctx, sx, sy, z, k, ...rest);
    if (W.depth < 0.3) return;
    const s = 0.95 + k * 0.2;
    for (let i = 0; i < 3; i++) { const t = sy - (12 + i * 7) * z * s; tier(ctx, sx, t - 6 * z * s, t + 8 * z, (9 - i * 2.5) * z * s, z, 6); }
  };
  T.spruce = (ctx, sx, sy, z, k = 0.5, ...rest) => {
    spruce(ctx, sx, sy, z, k, ...rest);
    if (W.depth < 0.3) return;
    const H = (40 + k * 12) * z, w = (11 + k * 3) * z;
    for (let i = 0; i < 6; i++) { const t = i / 6, b = sy - 5 * z - t * (H - 10 * z); tier(ctx, sx, b - H * 0.26, b, w * (1 - t * 0.8) * 0.95, z, 6); }
  };
  // The cypress: snow along both edges where they slope in towards the tip, and a cap on it.
  T.cypress = (ctx, sx, sy, z, k = 0.5, sway = 0, ...rest) => {
    cypress(ctx, sx, sy, z, k, sway, ...rest);
    if (W.depth < 0.3) return;
    const { L, R, tip } = T.cypressSides(sx, sy, z, k, sway), d = W.depth;
    // A thin line of snow just inside each sloping edge, from the widest point up to the tip.
    ctx.strokeStyle = WHITE; ctx.lineWidth = (0.5 + 0.7 * d) * z; ctx.lineCap = "round";
    for (const edge of [L, R]) {
      ctx.beginPath();
      edge.slice(2).forEach(([x, y], i) => { const px = x + (sx - x) * 0.18; i ? ctx.lineTo(px, y) : ctx.moveTo(px, y); });
      ctx.stroke();
    }
    ctx.lineCap = "butt";
    ctx.fillStyle = WHITE;  // a few dabs caught in the foliage
    for (let i = 0; i < 7; i++) {
      const t = 2 + E.hash(i, k * 7) * 6, j = Math.floor(t), q = t - j, a = L[j], b = R[j];
      const x = a[0] + (b[0] - a[0]) * (0.25 + E.hash(k * 3, i) * 0.5), y = a[1] + (L[j + 1][1] - a[1]) * q;
      ctx.beginPath(); ctx.ellipse(x, y, 0.9 * z, 0.6 * z, 0, 0, 7); ctx.fill();
    }
    ctx.beginPath(); ctx.ellipse(tip[0], tip[1] + 1.6 * z, 0.9 * z, 1.8 * z, 0, 0, 7); ctx.fill();
  };
  // The broadleaf: snow on the upper side of every clump of leaves, clipped to the clump.
  T.broadleaf = (ctx, sx, sy, z, k = 0.5, sway = 0, ...rest) => {
    broadleaf(ctx, sx, sy, z, k, sway, ...rest);
    if (W.depth < 0.3) return;
    const { cx, cy, u, clumps } = T.crown(sx, sy, z, k, sway), d = W.depth;
    for (const [dx, dy, r] of [...clumps].sort((a, b) => b[1] - a[1])) {  // the lowest first: higher clumps lie over them
      const x = cx + dx * u, y = cy + dy * u, rr = r * u * 0.92;
      ctx.save(); ctx.beginPath(); ctx.arc(x, y, rr, 0, 7); ctx.clip();
      ctx.fillStyle = E.shade(WHITE, dx > 0 ? 0.94 : 1);
      ctx.beginPath(); ctx.ellipse(x - rr * 0.1, y - rr * (1.15 - 0.45 * d), rr * 1.05, rr * 0.75, 0, 0, 7); ctx.fill();
      ctx.restore();
    }
  };

  // ---- falling snow, over everything, in screen space ------------------------------------------
  // The flakes hang in the world, not on the screen: a pan carries them with the island.
  const wrap = (v, m) => ((v % m) + m) % m;
  function flakes(ctx, vw, vh, now) {
    const calm = window.Comfort?.calm(), n = calm ? 120 : 260, t = calm ? 0 : now, { x: cx, y: cy } = Iso.Cam;
    ctx.fillStyle = "rgba(255,255,255,0.85)";
    for (let i = 0; i < n; i++) {
      const r = 0.8 + Ground.hash(i, 3) * 1.8, fall = 0.012 + r * 0.01;
      const x = wrap(Ground.hash(i, 1) * vw + Math.sin(t / 1400 + i) * 14 + t * 0.006 + cx, vw);
      const y = wrap(Ground.hash(i, 2) * vh + t * fall + cy, vh);
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
    }
  }
  // Snow on a plank deck drawn each frame (the quay and the pier: ground_tex.js).
  function deck(ctx, quad) {
    if (!W.depth) return;
    ctx.globalAlpha = Math.min(0.9, 0.95 * W.depth); Ground.poly(ctx, quad, "#eef2f6"); ctx.globalAlpha = 1;
    const [a, b, , d] = quad;  // footprints: a few grey marks across the deck
    ctx.fillStyle = "rgba(150,155,165,0.35)";
    for (let i = 0; i < 3; i++) {
      const u = 0.2 + Ground.hash(i, a[0]) * 0.6, v = 0.2 + Ground.hash(a[1], i) * 0.6;
      const x = a[0] + (b[0] - a[0]) * u + (d[0] - a[0]) * v, y = a[1] + (b[1] - a[1]) * u + (d[1] - a[1]) * v;
      ctx.beginPath(); ctx.ellipse(x, y, 1.6 * Iso.Cam.zoom, 0.8 * Iso.Cam.zoom, 0, 0, 7); ctx.fill();
    }
  }

  // For what draws its faces itself (the awnings, the market's canvas): their snow on top.
  const onFace = (ctx, f) => { if (W.depth > 0 && E.state.pass === "scene") cover(ctx, f); };

  return { set, tile, flakes, deck, cover: onFace, frozen: () => W.depth > 0, level: () => W.depth };
})();
