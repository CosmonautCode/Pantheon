// The craft, part 2: the Mainland helicopter, a light single-engine machine about 2.3 tiles
// long with a 3.2-tile rotor. A faceted cabin with a glass nose, the engine cowling, a tapered
// tail boom with its fin and stabiliser, skids, a rotor disc that lies flat in the camera's view,
// and navigation lights. Livery by what it carries.
(() => {
"use strict";
const E = Eng, S = (x, y, z) => Iso.screen(x, y, z), { frame, quadFace, obox, item } = Vessels;
const LOOK = {
  firefighters: { body: "#c8352a", trim: "#f2f2ee" }, medics: { body: "#f2f2ee", trim: "#d63a3a" },
  soldiers: { body: "#56613f", trim: "#3a4230" }, food: { body: "#2f6fb3", trim: "#f2f2ee" },
};
// The cabin's side profile (u forward, z up) from the belly round the nose to the roof.
const PROFILE = [[-0.45, 0], [0.42, 0], [0.68, 3.2], [0.62, 7.2], [0.3, 10.4], [-0.45, 10.4]];
const GLASS = new Set([2, 3]);  // the faces between these profile points are the glass nose

// heli(gx, gy, z0, dir, kind, opts): z0 the height of its skids above the ground in px.
function heli(gx, gy, z0, dir, kind = "food", { now = 0, rotor = 1, ground = 6 } = {}) {
  const k = LOOK[kind] || LOOK.food, L = frame(gx, gy, z0, dir), W = 0.3;
  const shadow = [-1e9, (ctx) => {
    const s = Math.max(0.25, 1 - (z0 - ground) / 90);
    ctx.fillStyle = `rgba(0,0,0,${0.24 * s})`; ctx.beginPath();
    const pts = [[-1.8, -0.15], [-0.4, -0.4], [0.7, -0.35], [0.7, 0.35], [-0.4, 0.4], [-1.8, 0.15]].map(([u, v]) => S(...frame(gx, gy, ground, dir)(u * s, v * s, 0)));
    pts.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.fill();
  }, null];
  const skids = item(L, [[-0.6, -0.4], [0.6, 0.4]], (ctx) => {
    const z = Iso.Cam.zoom; ctx.strokeStyle = "#3a3f45"; ctx.lineWidth = 1.1 * z; ctx.beginPath();
    for (const v of [-0.36, 0.36]) {
      ctx.moveTo(...S(...L(-0.6, v, -3))); ctx.lineTo(...S(...L(0.55, v, -3))); ctx.quadraticCurveTo(...S(...L(0.7, v, -3)), ...S(...L(0.7, v, -1.5)));
      for (const u of [-0.3, 0.3]) { ctx.moveTo(...S(...L(u, v, -3))); ctx.lineTo(...S(...L(u, v * 0.7, 0.5))); }
    }
    ctx.stroke();
  });
  const body = item(L, [[-0.45, -W], [0.7, W]], (ctx) => {
    const c = L(0.1, 0, 5), faces = [];
    for (let i = 0; i < PROFILE.length; i++) {   // the strips round the profile, across the cabin
      const a = PROFILE[i], b = PROFILE[(i + 1) % PROFILE.length];
      faces.push(quadFace([L(a[0], W, a[1]), L(a[0], -W, a[1]), L(b[0], -W, b[1]), L(b[0], W, b[1])], c, GLASS.has(i) ? "#9fd0ee" : k.body,
        GLASS.has(i) ? (g, f, len) => E.glass(g, f, [[0.04, 0.1], [len - 0.04, 0.1], [len - 0.04, 0.9], [0.04, 0.9]], "#9fd0ee", "#bfe4ff") : null));
    }
    for (const v of [W, -W]) {   // the two sides: windows, the door and the livery stripe
      const pts = PROFILE.map(([u, z]) => L(u, v, z)), f = E.face(pts, L(-0.45, v, 0), [dir[0], dir[1], 0], [0, 0, 1], c, k.body, (g, ff) => {
        E.rect(g, ff, 0, 2.2, 1.1, 3.6, k.trim);
        E.shape(g, ff, [[0.5, 4.2], [0.95, 4.2], [1.08, 7.4], [0.8, 10], [0.5, 10]], "#86b8d6");
        E.shape(g, ff, [[0.05, 4.6], [0.42, 4.6], [0.42, 9.2], [0.05, 9.2]], "#86b8d6");
        E.line(g, ff, 0.46, 0.4, 0.46, 10, E.shade(k.body, 0.7), 0.5);
      });
      faces.push(f);
    }
    E.drawFaces(ctx, faces);
    E.drawFaces(ctx, obox(L, -0.42, 0.18, -0.2, 0.2, 10.4, 13.4, k.body, { topColour: E.shade(k.body, 1.08) }));
    const m0 = S(...L(-0.1, 0, 13.4)), m1 = S(...L(-0.1, 0, 16)); ctx.strokeStyle = "#3a3f45"; ctx.lineWidth = 1.4 * Iso.Cam.zoom;
    ctx.beginPath(); ctx.moveTo(...m0); ctx.lineTo(...m1); ctx.stroke();
  });
  const tail = item(L, [[-1.95, -0.12], [-0.45, 0.12]], (ctx) => {
    const c = L(-1.1, 0, 7), A = [[-0.42, -0.11, 5.5], [-0.42, 0.11, 5.5], [-0.42, 0.11, 9], [-0.42, -0.11, 9]], B = [[-1.8, -0.04, 7.4], [-1.8, 0.04, 7.4], [-1.8, 0.04, 8.8], [-1.8, -0.04, 8.8]];
    const faces = [];
    for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; faces.push(quadFace([L(...A[i]), L(...B[i]), L(...B[j]), L(...A[j])].map((p) => p), c, i === 2 ? E.shade(k.body, 1.05) : k.body)); }
    E.drawFaces(ctx, faces);
    E.drawFaces(ctx, obox(L, -1.55, -1.35, -0.32, 0.32, 7.8, 8.6, k.trim));   // the stabiliser
    const fin = [L(-1.72, 0, 8.4), L(-1.86, 0, 8.4), L(-1.98, 0, 15.5), L(-1.86, 0, 15.5)];
    E.poly(ctx, fin.map((p) => S(...p)), k.trim);
    const [tx, ty] = S(...L(-1.86, 0.08, 10)), z = Iso.Cam.zoom;
    ctx.fillStyle = `rgba(60,60,60,${0.2 + 0.25 * rotor})`; ctx.beginPath(); ctx.ellipse(tx, ty, 1.4 * z, 4.6 * z, 0, 0, 7); ctx.fill();
    E.lamp(ctx, ...L(-1.98, 0, 15.8), 1, "#f4f4f4", Math.floor(now / 500) % 2 ? "#ffffff" : "#ff6a5a");
  });
  const blades = [-1e9 + 2, (ctx) => {   // drawn last: the rotor is above everything
    const z = Iso.Cam.zoom, hub = L(-0.1, 0, 16), R = 1.6, spin = rotor > 0 ? (now / 35) % (Math.PI * 2) : 0.5;
    if (rotor > 0) {
      const disc = []; for (let i = 0; i < 28; i++) { const a = (i / 28) * Math.PI * 2; disc.push(S(hub[0] + Math.cos(a) * R, hub[1] + Math.sin(a) * R, hub[2])); }
      E.poly(ctx, disc, `rgba(60,60,60,${0.18 * rotor})`);
    }
    ctx.strokeStyle = "rgba(35,35,35,0.85)"; ctx.lineWidth = Math.max(1, 1.4 * z); ctx.beginPath();
    for (let b = 0; b < 3; b++) { const a = spin + (b * Math.PI * 2) / 3; ctx.moveTo(...S(...hub)); ctx.lineTo(...S(hub[0] + Math.cos(a) * R, hub[1] + Math.sin(a) * R, hub[2])); }
    ctx.stroke();
    E.lamp(ctx, ...L(0.15, -W - 0.02, 6), 0.9, "#d63a3a", "#ff4a3a"); E.lamp(ctx, ...L(0.15, W + 0.02, 6), 0.9, "#2faa5a", "#5aff8a");
  }, null];
  return { first: [shadow], items: [skids, tail, body], last: blades };
}

window.HeliModel = { heli, LOOK };
})();
