// Building states (doc 35, section 5): fine, worn, damaged, unsafe, ruinous, destroyed. The
// server sends each place's state; this draws what the state does to walls, windows and roofs,
// and the shell that is left of a ruin. A burnt place (a fire's last level) is drawn black.
// A change of state fades in over 2 seconds (Wear.fade).
(() => {
"use strict";
const { poly, hash } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const RANK = { fine: 0, worn: 1, damaged: 2, unsafe: 3, ruinous: 4, destroyed: 5 };
const FADE = [0, 0.1, 0.2, 0.28, 0.36, 0.45];  // how far colours fade toward weathered grey
const GREY = [128, 118, 104];
const SOOT = [46, 40, 36];

const rank = (p) => RANK[p?.state] ?? 0;
const burnt = (p) => !!p?.burnt;

function rgb(colour) {
  if (colour.startsWith("#")) {
    const n = parseInt(colour.slice(1), 16);
    return [n >> 16, (n >> 8) & 255, n & 255];
  }
  return (colour.match(/\d+/g) || [0, 0, 0]).slice(0, 3).map(Number);
}

// A colour faded by the state (and blackened when burnt).
function tint(colour, p) {
  const c = rgb(colour), k = FADE[rank(p)], to = burnt(p) ? SOOT : GREY, f = burnt(p) ? Math.max(k, 0.6) : k;
  const m = c.map((v, i) => Math.round(v + (to[i] - v) * f));
  return `rgb(${m[0]},${m[1]},${m[2]})`;
}

// Is window ``i`` of place ``p`` boarded up? More of them as the state gets worse.
function boarded(p, i) {
  const share = [0, 0, 0.3, 0.6, 1, 1][rank(p)];
  return share > 0 && hash(p.x * 7 + i, p.y * 13 + i) < share;
}

function planks(ctx, quad) {
  poly(ctx, quad, "#7a5a3a");
  const [a, b, c, d] = quad;
  ctx.strokeStyle = "#4e3826"; ctx.lineWidth = Math.max(1, Iso.Cam.zoom);
  ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(c[0], c[1]); ctx.moveTo(b[0], b[1]); ctx.lineTo(d[0], d[1]); ctx.stroke();
}

// Three rough boards nailed across a window or a door (doc 35: a boarded-up home).
function nailed(ctx, quad) {
  const [a, b, c, d] = quad, mix = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
  poly(ctx, quad, "#2a1f16");
  [[0.04, 0.12], [0.38, 0.32], [0.7, 0.78]].forEach(([l, r], i) => {
    const low = mix(a, d, l), right = mix(b, c, r), top = 0.24, out = 0.12;
    const p = mix(low, right, -out), q = mix(low, right, 1 + out), up = [(d[0] - a[0]) * top, (d[1] - a[1]) * top];
    poly(ctx, [p, q, [q[0] + up[0], q[1] + up[1]], [p[0] + up[0], p[1] + up[1]]], ["#9a7448", "#86623a", "#a67f50"][i]);
    ctx.fillStyle = "#3a3a3a";
    for (const e of [mix(p, q, 0.1), mix(p, q, 0.9)]) ctx.fillRect(e[0] + up[0] / 2 - 0.4 * Iso.Cam.zoom, e[1] + up[1] / 2, 0.8 * Iso.Cam.zoom, 0.8 * Iso.Cam.zoom);
  });
}

// Cracks down a wall from its top, at fixed places per building.
function cracks(ctx, a, b, base, top, p, wall) {
  const n = [0, 0, 1, 2, 3, 3][rank(p)];
  if (!n) return;
  ctx.strokeStyle = "rgba(40,32,26,0.7)"; ctx.lineWidth = Math.max(1, 0.8 * Iso.Cam.zoom);
  for (let k = 0; k < n; k++) {
    const t = 0.15 + 0.7 * hash(p.x + k * 31 + wall, p.y + k * 17);
    const at = (tt, z) => S(a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt, z);
    const len = (top - base) * (0.35 + 0.4 * hash(p.y + k, p.x + wall));
    ctx.beginPath();
    let [x, y] = at(t, top);
    ctx.moveTo(x, y);
    for (let s = 1; s <= 4; s++) {
      const [nx, ny] = at(t + (hash(k + s, wall + p.x) - 0.5) * 0.06, top - (len * s) / 4);
      ctx.lineTo(nx, ny); x = nx; y = ny;
    }
    ctx.stroke();
  }
}

// Dark gaps in the roof where tiles have gone.
function roofGaps(ctx, x0, y0, x1, y1, z, p) {
  const n = [0, 0, 2, 4, 6, 0][rank(p)];
  for (let k = 0; k < n; k++) {
    const gx = x0 + (x1 - x0) * (0.15 + 0.7 * hash(p.x + k * 5, p.y + k * 3));
    const gy = y0 + (y1 - y0) * (0.15 + 0.7 * hash(p.y + k * 7, p.x + k));
    const s = 0.18 + 0.15 * hash(k, p.x);
    poly(ctx, [S(gx, gy, z), S(gx + s, gy, z), S(gx + s, gy + s, z), S(gx, gy + s, z)], "rgba(30,24,20,0.85)");
  }
}

// Broken stone and beams around a place.
function rubble(ctx, p, count) {
  const z = Iso.Cam.zoom;
  for (let k = 0; k < count; k++) {
    const u = hash(p.x * 3 + k, p.y + k * 11), v = hash(p.y * 5 + k, p.x + k * 7);
    const gx = p.x + u * p.w, gy = p.y + p.h - 0.2 + v * 0.6, [sx, sy] = S(gx, gy, 6);
    ctx.fillStyle = burnt(p) ? "#2e2824" : k % 3 ? "#8b8376" : "#6b5a46";
    ctx.beginPath(); ctx.ellipse(sx, sy, (2 + 3 * u) * z, (1.2 + 1.5 * v) * z, u * 3, 0, Math.PI * 2); ctx.fill();
  }
}

// A ruin: walls cut down with a ragged top, empty window holes, no roof, rubble.
function shell(ctx, p, st, wallColour) {
  const [x0, y0, x1, y1] = [p.x + 0.08, p.y + 0.08, p.x + p.w - 0.08, p.y + p.h - 0.08];
  const base = 6, full = st.h, keep = rank(p) >= 5 ? 0.45 : 0.75;
  const corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  poly(ctx, corners.map(([x, y]) => S(x, y, base + 0.5)), burnt(p) ? "#2b2622" : "#5d554b");  // the open floor
  const mid = ([i, j]) => Iso.depth((corners[i][0] + corners[j][0]) / 2, (corners[i][1] + corners[j][1]) / 2);
  [[0, 1], [1, 2], [2, 3], [3, 0]].sort((m, n) => mid(m) - mid(n)).forEach(([i, j], w) => {  // far walls first
    const a = corners[i], b = corners[j], steps = 6;
    const pts = [S(a[0], a[1], base)];
    for (let s = 0; s <= steps; s++) {
      const t = s / steps, h = base + full * keep * (0.55 + 0.45 * hash(p.x + s * 13 + w, p.y + w * 7));
      pts.push(S(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h));
    }
    pts.push(S(b[0], b[1], base));
    poly(ctx, pts, Ground.shade(rgbHex(tint(wallColour, p)), w % 2 ? 0.78 : 0.92));
  });
  rubble(ctx, p, 6 + Math.round(p.w * 1.5));
}

function rgbHex(colour) {
  const c = rgb(colour);
  return "#" + c.map((v) => v.toString(16).padStart(2, "0")).join("");
}

// Fade a change of state in over 2 seconds: draw the old look under the new one.
function fade(ctx, p, now, draw) {
  if (p._shown === undefined) p._shown = p.state;
  if (p.state !== p._shown && p._since === undefined) p._since = now;
  if (p._since === undefined) return draw(p);
  const k = Math.min(1, (now - p._since) / 2000);
  ctx.save(); ctx.globalAlpha = 1 - k; draw({ ...p, state: p._shown }); ctx.restore();
  ctx.save(); ctx.globalAlpha = k; draw(p); ctx.restore();
  if (k >= 1) { p._shown = p.state; p._since = undefined; }
}

window.Wear = { RANK, rank, tint, hex: rgbHex, boarded, planks, nailed, cracks, roofGaps, rubble, shell, fade };
})();
