// The Mainland's people and the zombies (the user's designs of 2026-12-19) on the detailed
// villager figure (model_people.js), with their kit drawn over it in the figure's own frame (y up
// from the feet, x to its front side): firefighters in navy turnout gear with a helmet, a tank and
// a hose; medics in white and red with a trauma bag, who kneel at work; soldiers in camouflage
// with a plate carrier and a rifle. Responders.draw(ctx, role, sx, sy, z, {facing, walk, work,
// firing, id, now}); facing is "se", "sw", "ne" or "nw", as for People.draw.
(() => {
"use strict";
let G, Z;
const P = (x, y) => [x * Z, y * Z];
function path(pts, fill, line) {
  G.beginPath(); pts.forEach(([x, y], i) => (i ? G.lineTo(x * Z, y * Z) : G.moveTo(x * Z, y * Z))); G.closePath();
  G.fillStyle = fill; G.fill(); if (line) { G.strokeStyle = line; G.lineWidth = 0.35 * Z; G.stroke(); }
}
const ell = (x, y, rx, ry, c) => { G.beginPath(); G.ellipse(x * Z, y * Z, rx * Z, ry * Z, 0, 0, 7); G.fillStyle = c; G.fill(); };
const seg = (x0, y0, x1, y1, c, w) => { G.beginPath(); G.moveTo(x0 * Z, y0 * Z); G.lineTo(x1 * Z, y1 * Z); G.strokeStyle = c; G.lineWidth = w * Z; G.lineCap = "round"; G.stroke(); G.lineCap = "butt"; };
// Draw fn in the figure's frame: at (sx, sy), mirrored when it faces west.
function frame(ctx, sx, sy, z, facing, fn) {
  G = ctx; Z = z; ctx.save(); ctx.translate(sx, sy); if (facing[1] === "w") ctx.scale(-1, 1); fn(facing[0] === "n"); ctx.restore();
}

// An arm from its shoulder to a hand (gloved, or the skin), in the figure's frame.
function arm(x0, x1, y1, sleeve, hand) {
  seg(x0, -15.2, x1, y1, Eng.shade(sleeve, 0.55), 3); seg(x0, -15.2, x1, y1, sleeve, 2.2); ell(x1, y1, 1.3, 1.3, hand);
}

const SKIN = ["#f1cfae", "#e0b48c", "#c08a5e", "#8d5a3a", "#5e3a26"];
const LOOK = {
  firefighter: (id) => ({ skin: SKIN[id % 5], top: "#2b3442", sleeve: "#2b3442", legs: "#2b3442", shoes: "#151515", hair: "short", hairColour: "#2a1e16" }),
  medic: (id) => ({ skin: SKIN[(id + 2) % 5], top: "#f4f4f2", sleeve: "#f4f4f2", legs: "#1f2a44", shoes: "#1a1a1a", hair: id % 2 ? "bun" : "short", hairColour: id % 2 ? "#5a3a22" : "#1c1414", extras: ["stethoscope"] }),
  soldier: (id) => ({ skin: SKIN[(id + 1) % 5], top: "#6b7350", sleeve: "#6b7350", legs: "#646b4b", shoes: "#2a251f", hair: "short", hairColour: "#2a1e16" }),
};

// ---- kit over the figure --------------------------------------------------------------------
function bands(back, legsToo = true) {   // reflective bands: yellow with a silver stripe
  for (const y of [-9.6, -12.8]) { path([[-4.3, y], [4.3, y], [4.25, y + 1.3], [-4.25, y + 1.3]], "#d9e04a"); seg(-4.2, y + 0.65, 4.2, y + 0.65, "#c9cfd6", 0.35); }
  if (legsToo) for (const x of [-1.55, 1.55]) { path([[x - 1.4, -3.4], [x + 1.4, -3.4], [x + 1.4, -2.4], [x - 1.4, -2.4]], "#d9e04a"); }
}
function fireHelmet(back) {
  G.save(); G.translate(0, (back ? -0.6 : -1.9) * Z);   // clear of the eyes
  path([[-5.8, -21.4], [5.4, -21.4], [6.6, -20], [6.2, -19.4], [-6.4, -19.4], [-7.4, -20.2]], "#c9a21e");   // the brim, longest at the back
  G.beginPath(); G.ellipse(0, -22 * Z, 4.9 * Z, 4.6 * Z, 0, Math.PI, 0); G.closePath(); G.fillStyle = "#e8c22a"; G.fill();
  seg(-0.3, -26.4, -0.3, -21.6, "#f2d65a", 0.8);   // the comb along the top
  if (!back) { path([[1.8, -25.2], [4.4, -25.2], [4.6, -22.2], [3.1, -21], [1.6, -22.2]], "#c0392b", "#8e2a1e"); ell(3.1, -23.2, 0.5, 0.5, "#f2f2ee"); }
  G.restore();
}
function tank(back) {
  if (back) { path([[-2.4, -16.6], [2.4, -16.6], [2.4, -6.8], [-2.4, -6.8]], "#b8c0c8"); path([[0.6, -16.6], [2.4, -16.6], [2.4, -6.8], [0.6, -6.8]], "#8a949e"); seg(-2.4, -15.4, 2.4, -15.4, "#1d1d1d", 0.8); seg(-2.4, -8.4, 2.4, -8.4, "#1d1d1d", 0.8); ell(0, -16.9, 0.9, 0.6, "#3a3a3a"); return; }
  path([[-5.6, -15.8], [-4.4, -15.8], [-4.4, -7.4], [-5.6, -7.4]], "#9aa3ab");   // the tank's edge past the shoulder
  for (const x of [-2.4, 2.4]) seg(x, -16, x * 0.9, -9, "#1d1d1d", 0.9);       // harness straps
  ell(-2.4, -12, 0.9, 1.1, "#2a2a2a");                                          // the mask clipped on
}
function medicKit(back) {
  path([[-4.4, -16], [4.4, -16], [4.4, -14.6], [-4.4, -14.6]], "#c0392b");        // red shoulders
  if (back) { path([[-2.2, -14], [2.2, -14], [2.2, -9.6], [-2.2, -9.6]], "#c0392b"); path([[-0.5, -13.4], [0.5, -13.4], [0.5, -10.2], [-0.5, -10.2]], "#f4f4f2"); path([[-1.6, -12.3], [1.6, -12.3], [1.6, -11.3], [-1.6, -11.3]], "#f4f4f2"); return; }
  path([[-3.2, -13.4], [-1.4, -13.4], [-1.4, -11.6], [-3.2, -11.6]], "#c0392b");
  path([[-2.5, -13.1], [-2.1, -13.1], [-2.1, -11.9], [-2.5, -11.9]], "#f4f4f2"); path([[-2.9, -12.7], [-1.7, -12.7], [-1.7, -12.3], [-2.9, -12.3]], "#f4f4f2");
  seg(-3.6, -15.6, 3.4, -9, "#7a1f18", 0.7);                                      // the bag's strap
}
function medicBag(x, y, back) {
  path([[x - 2.2, y - 3], [x + 2.2, y - 3], [x + 2.4, y], [x - 2.4, y]], "#c0392b", "#7a1f18");
  path([[x - 0.35, y - 2.6], [x + 0.35, y - 2.6], [x + 0.35, y - 0.4], [x - 0.35, y - 0.4]], "#f4f4f2"); path([[x - 1.1, y - 1.85], [x + 1.1, y - 1.85], [x + 1.1, y - 1.15], [x - 1.1, y - 1.15]], "#f4f4f2");
}
function camo(back) {   // blotches over the shirt and the trousers, clipped to them
  const spots = [[-3, -14.5, 1.4, "#4f563a"], [1.6, -13, 1.6, "#7f8762"], [-1.2, -10.4, 1.5, "#4a3f2c"], [2.6, -9, 1.2, "#4f563a"], [-1.8, -5.4, 1.1, "#7f8762"], [1.6, -3.6, 1.2, "#4a3f2c"], [-0.6, -12, 1, "#8a8a68"]];
  G.save(); G.beginPath(); G.rect(-4.6 * Z, -16.2 * Z, 9.2 * Z, 16 * Z); G.clip();
  for (const [x, y, r, c] of spots) { G.globalAlpha = 0.85; ell(x, y, r, r * 0.7, c); }
  G.restore();
}
function carrier(back) {
  path([[-4, -15.8], [4, -15.8], [3.8, -8], [-3.8, -8]], "#4a5136", "#363c27");
  if (back) { path([[-2, -15], [2, -15], [2, -10], [-2, -10]], "#3e4430"); seg(1.4, -15.4, 2.8, -24, "#1f1f1f", 0.35); path([[0.6, -15.6], [2.2, -15.6], [2.2, -12.6], [0.6, -12.6]], "#2d3324"); return; }
  for (const x of [-3, -1, 1]) path([[x, -11.4], [x + 1.8, -11.4], [x + 1.8, -8.6], [x, -8.6]], "#545c3d", "#363c27");
  seg(-3.6, -15.6, -2.6, -15.6, "#1f1f1f", 0.6); ell(3, -14.6, 0.6, 0.6, "#2a2a2a");
  seg(-4.4, -7.8, 4.4, -7.8, "#2f3626", 1);   // the belt
}
function combatHelmet(back) {
  G.beginPath(); G.ellipse(0, -22.2 * Z, 5 * Z, 4.4 * Z, 0, Math.PI, 0); G.lineTo(5.2 * Z, -20.4 * Z); G.lineTo(-5.2 * Z, -20.4 * Z); G.closePath(); G.fillStyle = "#5d6646"; G.fill();
  for (const [x, y] of [[-2.4, -24], [1.6, -25.2], [3, -22.4], [-3.6, -21.6]]) ell(x, y, 0.9, 0.5, "#4a5136");
  path([[-5.1, -22.6], [5.1, -22.6], [5.1, -21.7], [-5.1, -21.7]], "#1d1d1d");     // the goggle band
  if (!back) { path([[0.4, -23.2], [3.8, -23.2], [3.8, -21.6], [0.4, -21.6]], "#2a3a44"); seg(-3.8, -20.4, -2.6, -16.8, "#1d1d1d", 0.35); }
}
// A rifle in the figure's frame, held across the body at the low ready.
function rifle(x0, y0, a) {
  G.save(); G.translate(x0 * Z, y0 * Z); G.rotate(a); G.scale(1.3, 1.3);
  const r = (x, y, w, h, c) => { G.fillStyle = c; G.fillRect(x * Z, y * Z, w * Z, h * Z); };
  r(-5.2, -0.8, 3.2, 1.6, "#2b2e32"); r(-2.2, -1, 6, 1.9, "#2b2e32"); r(0.4, 0.8, 1.1, 2.6, "#1d1f22"); r(3.6, -0.6, 4.6, 0.9, "#1d1f22");
  r(8.1, -0.45, 1.6, 0.5, "#2b2e32"); r(-0.6, -2, 2.6, 0.9, "#1d1f22"); r(-1.2, 0.8, 0.8, 1.6, "#2b2e32");
  G.restore();
}
// Kneel: the figure drawn lower with its legs folded under it.
function kneeling(ctx, L, sx, sy, z, facing, draw) {
  const drop = 3.2 * z;
  ctx.save(); ctx.beginPath(); ctx.rect(sx - 40 * z, sy - 60 * z, 80 * z, 60 * z - 4.4 * z); ctx.clip();
  draw(sx, sy + drop); ctx.restore();
  frame(ctx, sx, sy, z, facing, () => {
    path([[-3.2, -4.6], [1.6, -4.6], [4.4, -3.2], [4.4, -1.4], [-3.2, -1.4]], L.legs);
    path([[-4.4, -2.2], [-0.6, -2.2], [-0.6, 0], [-4.4, 0]], L.legs); path([[-4.8, -1.4], [-3.6, -1.4], [-3.6, 0.2], [-4.8, 0.2]], L.shoes);
  });
}

function draw(ctx, role, sx, sy, z, o = {}) {
  const facing = o.facing || "se", id = o.id || 0, L = LOOK[role](id), back = facing[0] === "n", now = o.now || 0;
  if (role === "firefighter") {
    const hose = !!o.work;
    const line = () => {   // the hose round the hip to the nozzle in both hands
      G.beginPath(); G.moveTo(6 * Z, -10.4 * Z); G.bezierCurveTo(1 * Z, -7 * Z, -3 * Z, -2 * Z, -12 * Z, 0.8 * Z); G.strokeStyle = "#8a2f25"; G.lineWidth = 1.5 * Z; G.stroke();
      path([[5, -10.8], [8.8, -12.8], [9.4, -11.6], [5.5, -9.4]], "#2a2a2a"); path([[8.8, -13], [10.6, -13.9], [11, -12.6], [9.3, -11.5]], "#c9a21e");
      arm(-3.4, 3.4, -8.8, L.sleeve, "#1d1d1d"); arm(4, 6.8, -11, L.sleeve, "#1d1d1d");
    };
    if (hose && back) frame(ctx, sx, sy, z, facing, line);   // seen from behind, the body hides it
    People.draw(ctx, L, sx, sy, z, { facing, walk: o.walk, free: hose ? { near: true, far: true } : {} });
    frame(ctx, sx, sy, z, facing, (b) => { bands(b); tank(b); fireHelmet(b); if (hose && !b) line(); });
    return;
  }
  if (role === "medic") {
    const body = (x, y) => People.draw(ctx, L, x, y, z, { facing, walk: o.walk, noShadow: !!o.work });
    if (o.work) kneeling(ctx, L, sx, sy, z, facing, (x, y) => { body(x, y); frame(ctx, x, y, z, facing, (b) => medicKit(b)); });
    else { body(sx, sy); frame(ctx, sx, sy, z, facing, (b) => medicKit(b)); }
    frame(ctx, sx, sy, z, facing, (b) => medicBag(o.work ? 6.8 : 5.6, o.work ? 0 : -5.4, b));
    return;
  }
  const aim = o.firing ? -0.05 : o.walk != null ? -0.55 : 0.35;
  if (back) frame(ctx, sx, sy, z, facing, () => rifle(1, -10.8, aim));
  People.draw(ctx, L, sx, sy, z, { facing, walk: o.walk, free: back ? {} : { near: true, far: true } });
  frame(ctx, sx, sy, z, facing, (b) => { camo(b); carrier(b); combatHelmet(b); });
  if (!back) frame(ctx, sx, sy, z, facing, () => { arm(-3.6, -0.4, -9.4, L.sleeve, "#3a3a30"); rifle(-0.5, -11, aim); arm(4, 4.6, -10.4 + Math.sin(aim) * 5, L.sleeve, "#3a3a30"); });
  if (o.firing && Math.floor(now / 70) % 3 === 0) frame(ctx, sx, sy, z, facing, () => { G.save(); G.translate(-0.5 * Z, -11 * Z); G.rotate(aim); path([[12.6, -0.8], [16.4, -2.4], [15.2, -0.2], [16.8, 1.4], [12.6, 0.5]], "#ffd36b"); G.restore(); });
}

// The water from a firefighter's hose: a tapering stream from the nozzle to the target, with
// drops breaking off it and spray where it lands.
function stream(ctx, x0, y0, tx, ty, z, now) {
  const mx = (x0 + tx) / 2, my = Math.min(y0, ty) - 18 * z;
  ctx.strokeStyle = "rgba(190,225,250,0.75)"; ctx.lineCap = "round";
  for (const [w, a] of [[2.6, 0.35], [1.4, 0.8]]) { ctx.lineWidth = w * z; ctx.globalAlpha = a; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx, my, tx, ty); ctx.stroke(); }
  ctx.globalAlpha = 1; ctx.lineCap = "butt";
  for (let i = 0; i < 14; i++) {
    const t = (now / 600 + i / 14) % 1, u = 1 - t, j = Math.sin(i * 7 + now / 80) * 2.2 * z * t;
    ctx.fillStyle = `rgba(205,232,252,${0.9 - t * 0.5})`;
    ctx.beginPath(); ctx.arc(u * u * x0 + 2 * u * t * mx + t * t * tx + j, u * u * y0 + 2 * u * t * my + t * t * ty + j * 0.5, (0.5 + t * 1.1) * z, 0, 7); ctx.fill();
  }
  for (let i = 0; i < 6; i++) {
    const t = (now / 700 + i / 6) % 1;
    ctx.fillStyle = `rgba(235,242,248,${0.45 * (1 - t)})`; ctx.beginPath(); ctx.arc(tx + Math.cos(i * 2.1) * 6 * z * t, ty - 4 * z * t, (2 + 4 * t) * z, 0, 7); ctx.fill();
  }
}

// A zombie keeps the villager's own clothes, so you can tell who it was: grey-green skin, sunken
// eyes, torn cloth, and both arms out in front.
function zombie(ctx, look, sx, sy, z, o = {}) {
  const facing = o.facing || "se", back = facing[0] === "n", now = o.now || 0, skin = "#8fa88a";
  const L = { ...look, skin, blush: false, grin: false, glasses: false, hands: [] }, lurch = Math.sin(now / 420) * 0.06;
  ctx.save(); ctx.translate(sx, sy); ctx.rotate(lurch); ctx.translate(-sx, -sy);
  const arms = () => { const s = L.sleeve || L.top, w = Math.sin(now / 300); arm(-3.4, 6.4, -14.6 + w, s, skin); arm(4, 9, -13.4 - w, s, skin); };
  if (back) frame(ctx, sx, sy, z, facing, arms);
  People.draw(ctx, L, sx, sy, z, { facing, walk: o.walk, free: { near: true, far: true } });
  frame(ctx, sx, sy, z, facing, (b) => {
    path([[-3.6, -7.4], [-2.6, -10.4], [-1.6, -7.4]], skin); path([[1.4, -7.4], [2.4, -9.4], [3.2, -7.4]], skin);   // the ragged hem
    path([[-3.2, -13.6], [-1.4, -12.8], [-2.8, -12.2]], skin); ell(1.8, -11.4, 1.2, 0.8, "rgba(60,50,35,0.5)");   // a tear and dirt
    if (b) return;
    for (const x of [-0.65, 2.45]) { ell(x, -20.3, 1.25, 1.2, "#4c5a4a"); ell(x, -20.3, 0.5, 0.5, "#e6e2b0"); }
    seg(-0.2, -17.6, 2.2, -17.3, "#3a3030", 0.8);
  });
  if (!back) frame(ctx, sx, sy, z, facing, arms);
  ctx.restore();
}

window.Responders = { draw, stream, zombie, LOOK };
})();
