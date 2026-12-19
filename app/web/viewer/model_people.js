// The detailed villagers (the user's designs of 2026-12-18): a small cartoon figure drawn in code,
// with a face, hair, clothes by trade, arms and legs that swing, and four facings. Each look comes
// from model_cast.js (the cast, and a look made up for any other agent).
// draw(ctx, look, sx, sy, z, {facing: "se"|"sw"|"ne"|"nw", walk: 0..1 or null, free: {near, far}})
(() => {
"use strict";
const dark = (c, f = 0.5) => Eng.shade(c, f);

let G, Z, OUT;  // the context, the zoom, and the outline width for the figure being drawn
function path(pts, fill, outline = true) {
  G.beginPath(); G.moveTo(pts[0][0] * Z, pts[0][1] * Z);
  for (let i = 1; i < pts.length; i++) G.lineTo(pts[i][0] * Z, pts[i][1] * Z);
  G.closePath(); G.fillStyle = fill; G.fill();
  if (outline) { G.strokeStyle = dark(fill, 0.42); G.lineWidth = OUT; G.lineJoin = "round"; G.stroke(); }
}
function ell(x, y, rx, ry, fill, outline = true, rot = 0) {
  G.beginPath(); G.ellipse(x * Z, y * Z, rx * Z, ry * Z, rot, 0, Math.PI * 2); G.fillStyle = fill; G.fill();
  if (outline) { G.strokeStyle = dark(fill, 0.42); G.lineWidth = OUT; G.stroke(); }
}
function rrect(x0, y0, x1, y1, r, fill, outline = true) {
  G.beginPath(); G.roundRect(x0 * Z, y0 * Z, (x1 - x0) * Z, (y1 - y0) * Z, r * Z); G.fillStyle = fill; G.fill();
  if (outline) { G.strokeStyle = dark(fill, 0.42); G.lineWidth = OUT; G.stroke(); }
}
function seg(x0, y0, x1, y1, colour, w) {
  G.beginPath(); G.moveTo(x0 * Z, y0 * Z); G.lineTo(x1 * Z, y1 * Z); G.strokeStyle = colour; G.lineWidth = w * Z; G.lineCap = "round"; G.stroke();
}
// A limb: a thick rounded line with an outline under it.
function limb(x0, y0, x1, y1, colour, w) {
  seg(x0, y0, x1, y1, dark(colour, 0.42), w + OUT / Z * 2);
  seg(x0, y0, x1, y1, colour, w);
}

// ---- hair and hats (front: the face side; back: seen from behind) ---------------------------
const HAIR = {
  short(h, c, back) { path([[-4.5, -21], [-4.2, -24.2], [-1.5, -25.6], [2.5, -25.3], [4.6, -23], [4.6, -20.5], [3, -22.6], [-1, -23.2], [-3.4, -22.4], [-3.8, -19.8]], c); if (back) { ell(0, -21.4, 4.6, 3.9, c); path([[-4.3, -20], [4.3, -20], [3.6, -17.4], [0, -16.9], [-3.6, -17.4]], c); } },
  crop(h, c, back) { path([[-4.4, -21.5], [-3.8, -24.4], [0, -25.4], [3.8, -24.4], [4.4, -21.5], [2.5, -23.2], [-2.5, -23.2]], c); if (back) ell(0, -20.5, 4.4, 3.6, c); },
  bun(h, c, back) { ell(0, -26, 2, 1.7, c); HAIR.short(h, c, back); },
  ponytail(h, c, back) { path([[-4.2, -21.5], [-5.8, -19], [-6.2, -14.5], [-4.8, -15], [-4.5, -19]], c); HAIR.short(h, c, back); },
  long(h, c, back) { path([[-4.8, -22], [-5.4, -14], [-2.5, -13.5], [-3.6, -19]], c); path([[4.8, -22], [5.4, -14], [2.5, -13.5], [3.6, -19]], c); if (back) path([[-5, -22], [5, -22], [5.2, -14], [-5.2, -14]], c); HAIR.crop(h, c, back); },
  curly(h, c, back) { for (const [x, y] of [[-3.8, -22.5], [-2, -24.6], [0.6, -25.3], [3, -24.4], [4.3, -22.2], [-4.4, -20.2], [4.5, -19.8]]) ell(x, y, 1.9, 1.8, c); if (back) ell(0, -20.6, 4.6, 3.8, c); },
  spiky(h, c, back) { path([[-4.6, -20.5], [-5.4, -24], [-3, -23.8], [-2.4, -26.6], [0, -24.6], [1.6, -27], [2.8, -24.6], [5.4, -25], [4.6, -20.5], [2.6, -22.4], [-2.6, -22.4]], c); if (back) ell(0, -20.6, 4.5, 3.6, c); },
  messy(h, c, back) { path([[-4.8, -20], [-5.6, -23], [-3.6, -25.4], [-0.5, -26.4], [2.6, -25.8], [5.6, -23.6], [4.8, -20], [3.6, -22.2], [1.2, -21.8], [0, -23.2], [-1.6, -21.6], [-3.6, -22.6]], c); if (back) ell(0, -20.6, 4.6, 3.8, c); },
  slick(h, c, back) { path([[-4.5, -21.2], [-4, -24.4], [0, -25.6], [4.2, -24.6], [4.6, -22], [3, -23.4], [-3.6, -22.6]], c); seg(-2, -24.4, 2.8, -23.6, Eng.shade(c, 1.6), 0.4); if (back) ell(0, -20.8, 4.4, 3.5, c); },
  braid(h, c, back) { HAIR.crop(h, c, back); for (let i = 0; i < 4; i++) ell(-4.6 - i * 0.2, -18.5 + i * 1.8, 1.1, 1, c); },
  bald(h, c, back) { path([[-4.4, -20.5], [-4.6, -18.5], [-3.8, -18.6]], c); path([[4.4, -20.5], [4.6, -18.5], [3.8, -18.6]], c); },
};
const HATS = {
  straw(c) { ell(0, -23.6, 8, 2.1, "#e2c36b"); path([[-3.8, -23.8], [-3.2, -27.4], [3.2, -27.4], [3.8, -23.8]], "#e9cd7a"); seg(-3.6, -24.6, 3.6, -24.6, "#b0412f", 0.9); },
  cap(c) { path([[-4.6, -22.2], [-4.2, -26.4], [4.2, -26.4], [4.6, -22.2]], c); path([[0.5, -22.6], [6.8, -22], [6.4, -21], [0.5, -21.6]], dark(c, 0.6)); ell(0, -24.4, 0.9, 0.9, "#e8c547"); },
  beanie(c) { path([[-4.7, -21.4], [-4.3, -25], [0, -26.6], [4.3, -25], [4.7, -21.4]], c); rrect(-4.9, -22.6, 4.9, -20.8, 0.6, dark(c, 0.8)); },
  flatcap(c) { path([[-4.7, -22], [-4, -25.2], [3.6, -25.4], [6.6, -22.6], [4.8, -21.8]], c); },
  fedora(c) { ell(0, -23, 6.6, 1.5, c); path([[-3.6, -23.2], [-3, -27.4], [0, -26.4], [3, -27.4], [3.6, -23.2]], c); seg(-3.5, -24, 3.5, -24, dark(c, 0.5), 0.9); },
  visor(c) { seg(-4.4, -23.2, 4.4, -23.2, c, 1.6); path([[1, -23.6], [7, -22.6], [6.8, -21.6], [1, -22.4]], c); },
  hardhat(c) { path([[-5.4, -21.8], [-4.6, -25.4], [0, -27.2], [4.6, -25.4], [5.4, -21.8]], c); seg(-6, -21.8, 6, -21.8, dark(c, 0.8), 1); },
  // Crash: a hood up, with round hyena ears and spots.
  hyena(c, back) {
    ell(-3.6, -26, 1.8, 2, c); ell(3.6, -26, 1.8, 2, c);
    ell(-3.6, -25.8, 0.9, 1.1, "#3a2d38", false); ell(3.6, -25.8, 0.9, 1.1, "#3a2d38", false);
    path([[-5.4, -17.6], [-5.6, -23], [-3, -26.4], [3, -26.4], [5.6, -23], [5.4, -17.6], [3.8, -18.6], [3.9, -22.5], [-3.9, -22.5], [-3.8, -18.6]], c);
    if (back) { ell(0, -21, 4.4, 4.2, c); for (const [x, y] of [[-1.6, -21.4], [1.8, -19.6], [0.2, -23.4]]) ell(x, y, 0.6, 0.5, dark(c, 0.62), false); }
    for (const [x, y] of [[-2, -24.6], [1.4, -25.2], [-4.5, -21], [4.5, -20.4]]) ell(x, y, 0.55, 0.45, dark(c, 0.62), false);
    if (!back) seg(-1, -22.5, 1, -22.5, "#d6d0e8", 0.5);
  },
};

// ---- the figure -----------------------------------------------------------------------------
function draw(ctx, L, sx, sy, z, opt = {}) {
  const facing = opt.facing || "se", back = facing[0] === "n", flip = facing[1] === "w";
  const p = opt.walk == null ? null : opt.walk * Math.PI * 2;
  const k = L.size || 1;
  G = ctx; Z = z * k; OUT = Math.max(0.6, 0.55 * z);
  const free = opt.free || {};
  ctx.save(); ctx.translate(sx, sy);
  if (!opt.noShadow) { ctx.fillStyle = "rgba(0,0,0,0.22)"; ctx.beginPath(); ctx.ellipse(0, 0, 6 * Z, 2.1 * Z, 0, 0, Math.PI * 2); ctx.fill(); }
  if (flip) ctx.scale(-1, 1);
  const bob = p == null ? 0 : -Math.abs(Math.sin(p)) * 0.6;
  ctx.translate(0, bob * Z);
  const s = p == null ? 0 : Math.sin(p);
  const skin = L.skin, top = L.top, legs = L.legs || "#3b3f52", shoes = L.shoes || "#2e2622";
  // legs and shoes (the far leg first)
  for (const side of [1, -1]) {
    const swing = s * side * 1.4, lift = p == null ? 0 : Math.max(0, s * side) * 0.9;
    const x = side * 1.55 + swing * 0.35;
    limb(x, -8, x + swing * 0.6, -1.8 - lift, legs, 2.6);
    rrect(x + swing * 0.6 - 1.5, -2.3 - lift, x + swing * 0.6 + 2.1, -0.2 - lift, 0.9, shoes);
  }
  const arm = (side, front) => {
    const a = (p == null ? 0 : -s * side * 0.45) + side * 0.12, len = 6.2;
    const x0 = side * 4.1, y0 = -15.2, x1 = x0 + Math.sin(a) * len * 0.5 + side * 0.4, y1 = y0 + Math.cos(a) * len;
    if (front === undefined || front) { limb(x0, y0, x1, y1, L.sleeve || top, 2.3); ell(x1, y1 + 0.6, 1.25, 1.25, skin); }
  };
  if (!free.far) arm(-1);
  // torso
  if (L.coat) path([[-4.6, -15.8], [4.6, -15.8], [5.2, -4.8], [-5.2, -4.8]], L.coat);
  path([[-4.4, -16], [4.4, -16], [3.9, -7.6], [-3.9, -7.6]], top);
  if (!back) {
    path([[1.4, -16], [4.4, -16], [3.9, -7.6], [1.2, -7.6]], dark(top, 0.85), false);   // the shaded side
    (L.extras || []).forEach((e) => EXTRA[e]?.(L));
    if (L.coat) { path([[-4.6, -15.8], [-1.2, -15.8], [-1.6, -4.8], [-5.2, -4.8]], L.coat); path([[1.2, -15.8], [4.6, -15.8], [5.2, -4.8], [1.6, -4.8]], dark(L.coat, 0.88)); }
  } else {
    if (L.coat) path([[-4.6, -15.8], [4.6, -15.8], [5.2, -4.8], [-5.2, -4.8]], L.coat);
    (L.extras || []).filter((e) => BACK_OK.has(e)).forEach((e) => EXTRA[e]?.(L, true));
  }
  rrect(-1.1, -17.6, 1.1, -15.6, 0.4, skin, false);
  // head
  if (L.hair === "long" && !back) path([[-5, -22], [5, -22], [5.2, -14.5], [-5.2, -14.5]], dark(L.hairColour, 0.8));
  ell(0, -20.6, 4.5, 4.3, skin);
  if (!back) {
    ell(-4.4, -20.2, 0.9, 1.3, skin);
    const fx = 0.9;
    for (const ex of [fx - 1.55, fx + 1.55]) {
      ell(ex, -20.4, 0.62, 0.95, "#2a2230", false);
      if (z >= 2) ell(ex + 0.2, -20.8, 0.22, 0.26, "#ffffff", false);
    }
    if (L.brows) for (const ex of [fx - 1.55, fx + 1.55]) seg(ex - 0.7, -22 + (L.brows === "stern" ? (ex > fx ? -0.2 : 0.2) : 0), ex + 0.7, -22 - (L.brows === "stern" ? (ex > fx ? 0.25 : -0.25) : 0), dark(L.hairColour, 0.8), 0.45);
    if (L.blush) { ell(fx - 2.4, -18.9, 0.8, 0.45, "rgba(235,110,120,0.45)", false); ell(fx + 2.6, -18.9, 0.8, 0.45, "rgba(235,110,120,0.45)", false); }
    if (L.freckles) for (const [x, y] of [[-1.6, -19], [-1, -18.6], [2.6, -19], [3.2, -18.7]]) ell(x + fx * 0.4, y, 0.18, 0.18, "#b5713f", false);
    ell(fx + 0.15, -19.2, 0.4, 0.3, dark(skin, 0.82), false);
    G.beginPath();
    if (L.grin) { G.moveTo((fx - 1.2) * Z, -18 * Z); G.quadraticCurveTo(fx * Z, -16.4 * Z, (fx + 1.3) * Z, -18 * Z); G.closePath(); G.fillStyle = "#5a2630"; G.fill(); }
    else { G.moveTo((fx - 0.8) * Z, -17.9 * Z); G.quadraticCurveTo(fx * Z, (L.frown ? -18.3 : -17.3) * Z, (fx + 0.8) * Z, -17.9 * Z); G.strokeStyle = "#6a3a38"; G.lineWidth = 0.45 * Z; G.stroke(); }
    if (L.beard) path([[-4.2, -19.6], [-3.2, -16], [0, -14.8], [3.4, -16], [4.4, -19.6], [2.6, -18], [0.9, -17.2], [-1, -18]], L.hairColour);
    if (L.moustache) path([[fx - 1.6, -18.3], [fx, -18.9], [fx + 1.6, -18.3], [fx, -17.9]], L.hairColour);
    if (L.stubble) for (let i = 0; i < 14; i++) ell(-2.6 + (i % 7) * 0.9 + fx * 0.3, -17.4 + Math.floor(i / 7) * 0.8, 0.14, 0.14, dark(skin, 0.6), false);
    if (L.glasses) { G.strokeStyle = "#2b2b33"; G.lineWidth = 0.4 * Z; for (const ex of [fx - 1.55, fx + 1.55]) { G.beginPath(); G.arc(ex * Z, -20.4 * Z, 1.15 * Z, 0, Math.PI * 2); G.stroke(); } seg(fx - 0.4, -20.5, fx + 0.4, -20.5, "#2b2b33", 0.35); }
    if (L.shades) { for (const ex of [fx - 1.55, fx + 1.55]) ell(ex, -20.4, 1.25, 0.9, "#1d1d24", false); seg(fx - 0.4, -20.6, fx + 0.4, -20.6, "#1d1d24", 0.4); }
  }
  HAIR[L.hair]?.(L, L.hairColour, back);
  if (L.hat) HATS[L.hat](L.hatColour || L.top, back);
  if (!free.near) arm(1);
  if (!back && !free.near) (L.hands || []).forEach((h) => HAND[h]?.());
  ctx.restore();
}

// An arm reaching from its shoulder to (x, y) with the hand there: poses.js holds things with it.
// The near arm for x >= 0, the far one for x < 0 (before any flip the caller applies).
function reach(ctx, L, sx, sy, z, x, y) {
  G = ctx; Z = z; OUT = Math.max(0.6, 0.55 * z);
  ctx.save(); ctx.translate(sx, sy);
  limb(x >= 0 ? 4.1 : -4.1, -15.2, x, y, L.sleeve || L.top, 2.3);
  ell(x, y, 1.25, 1.25, L.skin);
  ctx.restore();
}

// ---- clothes and things carried -------------------------------------------------------------
const BACK_OK = new Set(["hood", "satchel", "toolbelt", "headphones", "scarf", "jacket"]);
const EXTRA = {
  // An open leather jacket to the hip: the shirt shows down the middle, a collar, a shine.
  jacket(L, back) {
    const c = L.jacket;
    if (back) { path([[-4.7, -16.2], [4.7, -16.2], [4.4, -7], [-4.4, -7]], c); seg(-3.6, -14.6, -3.2, -8.4, Eng.shade(c, 1.5), 0.4); return; }
    path([[-4.7, -16.2], [-0.9, -16.2], [-1.3, -7], [-4.4, -7]], c);
    path([[0.9, -16.2], [4.7, -16.2], [4.4, -7], [1.3, -7]], dark(c, 0.85));
    path([[-2.6, -16.6], [-0.7, -16.2], [-1.2, -13.2]], Eng.shade(c, 1.25));
    path([[2.6, -16.6], [0.7, -16.2], [1.2, -13.2]], Eng.shade(c, 1.1));
    seg(-3.7, -14.6, -3.3, -8.6, Eng.shade(c, 1.6), 0.4);
    seg(1.3, -12, 1.5, -8, "#b8b8be", 0.3);
  },
  apron(L) { path([[-3.2, -14.6], [3.2, -14.6], [3.6, -6], [-3.6, -6]], L.apron || "#f2ede2"); seg(-2.6, -14.6, -1.6, -16.2, L.apron || "#f2ede2", 0.5); seg(2.6, -14.6, 1.6, -16.2, L.apron || "#f2ede2", 0.5); },
  overalls(L) { path([[-2.8, -13.8], [2.8, -13.8], [3.6, -7.6], [-3.6, -7.6]], L.legs); seg(-2.4, -13.8, -3.2, -16, L.legs, 0.8); seg(2.4, -13.8, 3.2, -16, L.legs, 0.8); ell(-2.3, -13.2, 0.4, 0.4, "#e0c060", false); ell(2.3, -13.2, 0.4, 0.4, "#e0c060", false); },
  hood(L, back) { if (back) path([[-3.6, -17], [3.6, -17], [3, -13.4], [-3, -13.4]], dark(L.top, 0.85)); else { rrect(-2.6, -11.4, 2.6, -8.6, 0.8, dark(L.top, 0.88)); seg(-0.8, -16, -0.9, -13.4, "#efe9f2", 0.35); seg(0.8, -16, 0.9, -13.4, "#efe9f2", 0.35); } },
  suit(L) { path([[-0.2, -16], [-1.6, -16], [-0.4, -11.5]], "#f1eee8", false); path([[0.2, -16], [1.6, -16], [0.4, -11.5]], "#f1eee8", false); path([[-0.45, -15.6], [0.45, -15.6], [0.7, -10.6], [0, -9.8], [-0.7, -10.6]], L.tie || "#8c2b2b"); path([[-4.4, -16], [-1.6, -16], [-0.3, -10.4], [-3.4, -9]], dark(L.top, 0.92)); },
  vest(L) { path([[-3.6, -15.4], [-0.6, -15.4], [0, -8.4], [-3.6, -8.6]], L.vest); path([[0.6, -15.4], [3.6, -15.4], [3.6, -8.6], [0, -8.4]], dark(L.vest, 0.85)); for (const y of [-14, -12, -10]) ell(0.15, y, 0.3, 0.3, "#d8c070", false); },
  uniform(L) { seg(-3.9, -8.6, 3.9, -8.6, "#1f1f26", 1.1); ell(0, -8.6, 0.6, 0.55, "#d9b44a", false); star(-2.2, -13.4, 1.05, "#e8c547"); seg(-4.4, -15.7, -2.4, -15.7, "#e8c547", 0.6); seg(2.4, -15.7, 4.4, -15.7, "#e8c547", 0.6); },
  coatcollar(L) { path([[-2, -16], [0, -13], [2, -16]], dark(L.top, 0.6)); },
  stethoscope() { G.beginPath(); G.moveTo(-1.8 * Z, -16 * Z); G.quadraticCurveTo(-2.4 * Z, -11 * Z, 0.4 * Z, -11.2 * Z); G.moveTo(1.8 * Z, -16 * Z); G.quadraticCurveTo(2.2 * Z, -12.4 * Z, 0.4 * Z, -11.2 * Z); G.strokeStyle = "#5d6470"; G.lineWidth = 0.45 * Z; G.stroke(); ell(0.4, -10.8, 0.6, 0.6, "#a8b0ba"); },
  toolbelt(L) { seg(-4, -8.4, 4, -8.4, "#6b4a2b", 1.2); rrect(-3.8, -8.4, -1.8, -6, 0.3, "#8a6238"); rrect(1.6, -8.4, 3.6, -6.4, 0.3, "#8a6238"); seg(2.2, -9.4, 2.6, -6.8, "#c4c9cf", 0.45); },
  satchel(L) { seg(-3.6, -15.6, 3.4, -9, "#5c3d24", 0.7); rrect(1.6, -10, 5.2, -6.8, 0.5, "#7a5230"); },
  headphones() { G.beginPath(); G.arc(0, -16.6 * Z, 2.8 * Z, 0.15 * Math.PI, 0.85 * Math.PI); G.strokeStyle = "#2a2a32"; G.lineWidth = 0.8 * Z; G.stroke(); ell(-2.7, -15.6, 0.9, 1.1, "#3b8fd6"); ell(2.7, -15.6, 0.9, 1.1, "#3b8fd6"); },
  scarf(L) { path([[-3.4, -16.8], [3.4, -16.8], [3.2, -15], [-3.2, -15]], L.scarf || "#d8b46a"); path([[1.2, -15.4], [2.6, -15.4], [2.9, -11.6], [1.4, -11.8]], L.scarf || "#d8b46a"); for (const [x, y] of [[-2.2, -16], [0, -15.8], [2, -13.6], [1.9, -12.4]]) ell(x, y, 0.42, 0.34, "#4a3526", false); },
  shawl(L) { path([[-4.6, -16.2], [4.6, -16.2], [0.4, -10.2]], L.shawl || "#5b4f6b"); },
  polo(L) { path([[-1.8, -16], [0, -14.2], [1.8, -16]], "#f4f4f0"); for (const y of [-14.6, -13.4]) ell(0, y, 0.25, 0.25, "#f4f4f0", false); },
  sash(L) { path([[-4.2, -15.6], [-2.8, -16], [4, -9], [2.6, -8.4]], "#d4af37"); },
  hivis(L) { seg(-3.9, -11.2, 3.8, -11.2, "#d8e84a", 0.9); seg(-3.8, -9.6, 3.8, -9.6, "#c9cfd6", 0.5); },
};
const HAND = {
  notepad() { rrect(3.8, -10.6, 6.6, -7, 0.3, "#f4f1e6"); seg(4.3, -9.6, 6.1, -9.6, "#8aa0b8", 0.25); seg(4.3, -8.6, 6.1, -8.6, "#8aa0b8", 0.25); },
  club() { seg(5, -9, 8.6, -1.4, "#c9ced4", 0.5); path([[8, -1.8], [10.2, -1.2], [10, -0.4], [7.8, -0.9]], "#e8eaee"); },
  wrench() { seg(4.8, -9, 7.6, -5.4, "#b4bcc6", 0.9); ell(7.9, -5, 0.9, 0.9, "#b4bcc6"); },
  book() { rrect(3.6, -11, 6.8, -7.6, 0.3, "#6b2f5e"); seg(5.2, -11, 5.2, -7.6, "#e8dcc2", 0.3); },
  mug() { rrect(4, -10.6, 6.4, -8, 0.4, "#e8e2d4"); },
  shovel() { seg(4.6, -14, 6.2, 0, "#7a5636", 0.7); path([[5.4, -1], [7.2, -1], [7, 1.2], [5.8, 1.4]], "#8a929a"); },
  rod() { seg(4.8, -9, 12, -22, "#5a3e28", 0.45); },
  coin() { ell(5.4, -9.4, 1, 1, "#e8c547"); },
  blueprint() { rrect(3.6, -12, 7.6, -7.4, 0.3, "#2f6fb4"); seg(4.2, -10.6, 7, -10.6, "#d4e6f8", 0.25); seg(4.2, -9.4, 6.4, -9.4, "#d4e6f8", 0.25); seg(5.6, -11.6, 5.6, -8, "#d4e6f8", 0.25); },
};
function star(x, y, r, c) {
  const pts = [];
  for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, rr = i % 2 ? r * 0.45 : r; pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]); }
  path(pts, c);
}

window.People = { draw, reach };
})();
