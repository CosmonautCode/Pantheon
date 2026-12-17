// What people hold, drawn properly (doc 35, the user's request of 2026-12-17). Each prop is drawn
// in its own frame: the grip of the hand at (0, 0), pointing right (+x), in the units of a
// villager (a body is 8 wide and 22 tall). ``at`` places, turns and mirrors it.
(() => {
"use strict";
const STEEL = "#2b2e32", STEEL_LIGHT = "#565c63", WOOD = "#7a5230", WOOD_DARK = "#5b3b20";

function at(ctx, sx, sy, z, angle, facing, draw) {
  ctx.save();
  ctx.translate(sx, sy); ctx.scale(facing * z, z); ctx.rotate(angle);
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  draw(ctx);
  ctx.restore();
}
const shape = (ctx, fill, pts) => { ctx.fillStyle = fill; ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.fill(); };
const rect = (ctx, fill, x, y, w, h) => { ctx.fillStyle = fill; ctx.fillRect(x, y, w, h); };
const line = (ctx, colour, width, pts) => { ctx.strokeStyle = colour; ctx.lineWidth = width; ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); };

const DRAW = {
  // The M16: fixed stock, carrying handle with the rear sight, curved magazine, ribbed round
  // handguard, the tall triangular front sight, thin barrel and flash hider.
  rifle(ctx) {
    shape(ctx, STEEL, [[-8, -1.6], [-3, -1.9], [-3, 0.1], [-7.6, 1.5]]);             // the stock
    rect(ctx, "#15171a", -8.3, -1.7, 0.7, 3.3);                                      // its butt plate
    rect(ctx, STEEL, -3.2, -2, 6.4, 2);                                              // the receiver
    shape(ctx, STEEL, [[-1.2, 0], [0.5, 0], [-0.2, 2.8], [-1.6, 2.6]]);              // the pistol grip
    shape(ctx, STEEL_LIGHT, [[1.2, 0], [2.9, 0], [3.5, 3.4], [1.9, 3.7]]);           // the magazine
    line(ctx, STEEL, 0.7, [[-2.4, -2], [-1.8, -3.3], [2, -3.3], [2.6, -2]]);         // the carrying handle
    rect(ctx, "#1d2023", 3.2, -1.9, 5.4, 1.8);                                       // the handguard
    for (let x = 4; x < 8.4; x += 0.9) line(ctx, STEEL_LIGHT, 0.25, [[x, -1.8], [x, -0.2]]);
    line(ctx, STEEL, 0.7, [[8.6, -1.1], [13, -1.1]]);                                // the barrel
    shape(ctx, STEEL, [[9, -1.2], [10.3, -1.2], [9.7, -3.4]]);                       // the front sight
    rect(ctx, "#15171a", 12.8, -1.6, 1.2, 1);                                        // the flash hider
  },
  // A six-shot revolver: curved wooden grip, frame with its trigger guard, fluted cylinder,
  // barrel with an under-lug, hammer and front sight.
  revolver(ctx) {
    shape(ctx, WOOD, [[-1.4, -0.4], [0.5, -0.2], [0, 1.8], [-0.9, 3.4], [-2.5, 2.9], [-1.7, 1.2]]);
    shape(ctx, STEEL_LIGHT, [[-1.3, -1.8], [3.2, -1.8], [3.2, 0], [0.4, 0.2], [-1.3, -0.3]]);
    rect(ctx, STEEL, 0.5, -2, 2.3, 2);                                               // the cylinder
    line(ctx, "#8b929a", 0.25, [[0.7, -1.4], [2.6, -1.4]]); line(ctx, "#8b929a", 0.25, [[0.7, -0.7], [2.6, -0.7]]);
    rect(ctx, STEEL_LIGHT, 3.1, -1.9, 4.2, 0.9); rect(ctx, STEEL, 3.1, -1, 2.9, 0.5); // barrel and lug
    rect(ctx, STEEL, 6.6, -2.4, 0.5, 0.6);                                           // the front sight
    line(ctx, STEEL, 0.5, [[-1.1, -1.7], [-1.9, -2.6]]);                             // the hammer
    ctx.strokeStyle = STEEL; ctx.lineWidth = 0.35; ctx.beginPath(); ctx.arc(1, 0.6, 0.9, 0, Math.PI); ctx.stroke();
  },
  // A service pistol: a square slide over an angled grip.
  pistol(ctx) {
    shape(ctx, "#1d2023", [[-1.8, -0.6], [0.4, -0.6], [-0.3, 3.2], [-2.3, 3.2]]);
    rect(ctx, STEEL_LIGHT, -2, -1.9, 7.4, 1.3); rect(ctx, STEEL, -1.6, -0.7, 5.6, 0.6);
    for (let x = -1.6; x < -0.2; x += 0.4) line(ctx, "#1d2023", 0.2, [[x, -1.7], [x, -0.8]]);
    ctx.strokeStyle = STEEL; ctx.lineWidth = 0.35; ctx.beginPath(); ctx.arc(1.1, 0.1, 0.9, 0, Math.PI); ctx.stroke();
  },
  holster(ctx) {  // the revolver at the hip: only its grip shows
    shape(ctx, "#4a2f1a", [[-1.2, 0], [1.2, 0], [0.8, 4.4], [-0.5, 4.4]]);
    shape(ctx, WOOD, [[-1, 0.2], [0.6, 0.2], [-0.4, -2], [-1.9, -1.6]]);
  },
  hoe(ctx) {
    line(ctx, WOOD, 1, [[-6, 0], [9, 0]]);
    line(ctx, STEEL_LIGHT, 0.8, [[9, 0], [10, 0.8]]);
    shape(ctx, "#8f979e", [[9.3, 0.6], [10.6, 0.2], [11.2, 4], [8.4, 4.2]]);
  },
  hammer(ctx) {
    line(ctx, WOOD, 1.1, [[-1.5, 0], [6, 0]]);
    rect(ctx, "#8f979e", 5.2, -2.2, 2, 3.6);                                         // the head
    shape(ctx, "#8f979e", [[5.4, -2.2], [7, -2.2], [7.4, -4], [6.6, -3.2]]);         // the claw
  },
  rod(ctx, sway = 0) {
    line(ctx, WOOD_DARK, 1.2, [[-3, 0], [1.5, 0]]);
    ctx.strokeStyle = WOOD; ctx.lineWidth = 0.7; ctx.beginPath(); ctx.moveTo(1.5, 0); ctx.quadraticCurveTo(10, -1, 17, 2 + sway); ctx.stroke();
    ctx.fillStyle = STEEL_LIGHT; ctx.beginPath(); ctx.arc(1, 1.2, 1.1, 0, Math.PI * 2); ctx.fill();  // the reel
  },
  crate(ctx) {
    rect(ctx, "#a87a46", -6, -3.5, 12, 7);
    ctx.strokeStyle = "#76512a"; ctx.lineWidth = 0.6; ctx.strokeRect(-6, -3.5, 12, 7);
    line(ctx, "#76512a", 0.5, [[-6, -1.2], [6, -1.2]]); line(ctx, "#76512a", 0.5, [[-6, 1.2], [6, 1.2]]);
    for (const x of [-4, 0, 4]) { ctx.fillStyle = x ? "#c9473a" : "#5f8a3a"; ctx.beginPath(); ctx.arc(x, -4, 1.4, 0, Math.PI * 2); ctx.fill(); }
  },
  book(ctx) {
    shape(ctx, "#8c3b3b", [[-5, -2.4], [0, -1.6], [5, -2.4], [5, 2], [0, 2.8], [-5, 2]]);
    shape(ctx, "#f4eedc", [[-4.4, -2.6], [0, -1.8], [0, 2.2], [-4.4, 1.4]]);
    shape(ctx, "#e9e2cf", [[4.4, -2.6], [0, -1.8], [0, 2.2], [4.4, 1.4]]);
    for (const y of [-1.2, -0.2, 0.8]) { line(ctx, "#9a927e", 0.25, [[-3.8, y - 0.5], [-0.7, y]]); line(ctx, "#9a927e", 0.25, [[0.7, y], [3.8, y - 0.5]]); }
  },
  mug(ctx) {
    rect(ctx, "#d9a441", -1.5, -3, 3.4, 4); rect(ctx, "#fff8e6", -1.8, -4, 4, 1.4);
    ctx.strokeStyle = "#c9ced3"; ctx.lineWidth = 0.6; ctx.strokeRect(-1.5, -3, 3.4, 4);
    ctx.beginPath(); ctx.arc(2.2, -1, 1.2, -Math.PI / 2, Math.PI / 2); ctx.stroke();
  },
  club(ctx) {
    line(ctx, "#222", 1.1, [[-1, 0], [2.5, 0]]); line(ctx, "#b8bfc6", 0.6, [[2.5, 0], [10, 0]]);
    shape(ctx, "#8d949c", [[9.6, -0.5], [11, -0.5], [11.6, 2.4], [10, 2.2]]);
  },
  bucket(ctx, full = true) {
    ctx.strokeStyle = "#5b646b"; ctx.lineWidth = 0.5; ctx.beginPath(); ctx.arc(0, 1, 2.8, Math.PI, 0); ctx.stroke();  // the handle
    shape(ctx, "#8d989f", [[-3, 1], [3, 1], [2.3, 6], [-2.3, 6]]);
    line(ctx, "#6a747b", 0.4, [[-2.8, 3], [2.8, 3]]);
    if (full) { ctx.fillStyle = "#5fa8d6"; ctx.beginPath(); ctx.ellipse(0, 1, 2.9, 0.8, 0, 0, Math.PI * 2); ctx.fill(); }
  },
  nozzle(ctx) {
    line(ctx, "#c9a227", 1.6, [[-4, 0], [2, 0]]); shape(ctx, "#b8942a", [[2, -1.2], [6, -0.6], [6, 0.6], [2, 1.2]]);
  },
  medkit(ctx) {
    rect(ctx, "#f2f2ee", -3.5, 0, 7, 5); ctx.strokeStyle = "#b9b9b2"; ctx.lineWidth = 0.4; ctx.strokeRect(-3.5, 0, 7, 5);
    line(ctx, "#8d8d86", 0.7, [[-1.4, 0], [-1.4, -1.2], [1.4, -1.2], [1.4, 0]]);
    rect(ctx, "#d63a3a", -0.6, 1, 1.2, 3); rect(ctx, "#d63a3a", -1.5, 1.9, 3, 1.2);
  },
};

// Draw prop ``name`` with the hand at screen point (sx, sy). ``facing``: 1 right, -1 left.
function draw(ctx, name, sx, sy, z, { angle = 0, facing = 1, extra } = {}) {
  at(ctx, sx, sy, z, angle, facing, (c) => DRAW[name](c, extra));
}

// The flash at a muzzle ``reach`` units along the gun.
function flash(ctx, sx, sy, z, angle, facing, reach) {
  at(ctx, sx, sy, z, angle, facing, (c) => {
    shape(c, "#ffd84a", [[reach, -1.2], [reach + 5, -3], [reach + 3.4, -1.1], [reach + 7, -0.9], [reach + 3.4, -0.4], [reach + 5, 1.2]]);
    shape(c, "#fff6cf", [[reach, -1], [reach + 3, -1.6], [reach + 3.6, -0.8], [reach + 3, 0]]);
  });
}

window.Props = { draw, flash, names: Object.keys(DRAW) };
})();
