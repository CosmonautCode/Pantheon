// The marble figure behind the main menu, after "Nymph Untying Her Sandal": a signed distance
// field built from rounded shapes. She faces +z, seated upright on a draped stump on a round
// plinth, with a vase beside her. Her head turns to her left (+x) and lifts a little; her right
// arm hangs with the hand on the seat; her left hand rests on her lap, holding the drapery. Her
// left knee is raised over the right, and both sandalled feet stand forward on the plinth.
"use strict";
(() => {
  const FLOOR = -0.1, PLINTH = 0.46;
  const len = (x, y, z) => Math.sqrt(x * x + y * y + z * z); // Math.hypot is slow in V8
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const smin = (a, b, k) => { const h = clamp(0.5 + (0.5 * (b - a)) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h); };
  const smax = (a, b, k) => -smin(-a, -b, k);
  // A capsule whose radius runs from r1 (at a) to r2 (at b).
  function cone(x, y, z, ax, ay, az, bx, by, bz, r1, r2) {
    const px = x - ax, py = y - ay, pz = z - az, dx = bx - ax, dy = by - ay, dz = bz - az;
    const h = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz), 0, 1);
    return len(px - dx * h, py - dy * h, pz - dz * h) - (r1 + (r2 - r1) * h);
  }
  function ell(x, y, z, cx, cy, cz, rx, ry, rz) {
    const ax = (x - cx) / rx, ay = (y - cy) / ry, az = (z - cz) / rz;
    const k0 = len(ax, ay, az), k1 = len(ax / rx, ay / ry, az / rz);
    return k1 === 0 ? -Math.min(rx, ry, rz) : (k0 * (k0 - 1)) / k1;
  }

  // The head: where it is, which way the face looks (D), and the face's side direction (S).
  const HEAD = [0.035, 1.27, 0.03];
  const D = (() => { const v = [0.55, 0.12, 0.83], l = len(...v); return v.map((c) => c / l); })();
  const S = (() => { const l = Math.sqrt(D[2] * D[2] + D[0] * D[0]); return [D[2] / l, 0, -D[0] / l]; })();
  const at = (fwd, up, side) => [0, 1, 2].map((i) => HEAD[i] + D[i] * fwd + (i === 1 ? up : 0) + S[i] * side);
  const NOSE = at(0.088, -0.012, 0), CHIN = at(0.062, -0.068, 0), BROW = at(0.072, 0.028, 0);
  const EYES = [at(0.078, 0.012, 0.03), at(0.078, 0.012, -0.03)];
  const HAIR = at(-0.014, 0.02, 0), BUN = at(-0.09, 0.025, 0);

  function head(x, y, z) {
    const out = len(x - HEAD[0], y - HEAD[1], z - HEAD[2]) - 0.17;
    if (out > 0.04) return out;
    let h = ell(x, y, z, HEAD[0], HEAD[1], HEAD[2], 0.074, 0.096, 0.086);
    h = smin(h, ell(x, y, z, CHIN[0], CHIN[1], CHIN[2], 0.03, 0.028, 0.03), 0.03); // jaw and chin
    h = smin(h, ell(x, y, z, BROW[0], BROW[1], BROW[2], 0.042, 0.014, 0.022), 0.012); // brow
    h = smin(h, ell(x, y, z, NOSE[0], NOSE[1], NOSE[2], 0.013, 0.024, 0.016), 0.01); // nose
    for (const e of EYES) h = smax(h, -(len(x - e[0], y - e[1], z - e[2]) - 0.016), 0.01); // sockets
    h = Math.min(h, ell(x, y, z, HAIR[0], HAIR[1], HAIR[2], 0.079, 0.084, 0.088)); // hair, swept back
    return smin(h, len(x - BUN[0], y - BUN[1], z - BUN[2]) - 0.042, 0.02); // the bun
  }

  // Each group of shapes sits inside a sphere. Away from it, the distance to the sphere stands
  // in for the group: never more than the true distance, so marching stays safe, and cheap.
  function upper(x, y, z) { // torso, head and arms
    const out = len(x, y - 0.98, z - 0.06) - 0.6;
    if (out > 0.06) return out;
    let b = cone(x, y, z, 0, 0.68, 0.01, 0.01, 0.98, 0, 0.13, 0.12); // waist to chest
    b = smin(b, ell(x, y, z, 0.01, 0.95, 0.02, 0.165, 0.12, 0.1), 0.05); // ribs
    b = smin(b, cone(x, y, z, -0.16, 1.04, -0.01, 0.17, 1.04, -0.01, 0.055, 0.055), 0.05); // shoulders
    b = smin(b, len(x - 0.075, y - 0.93, z - 0.1) - 0.042, 0.03); // breasts
    b = smin(b, len(x + 0.06, y - 0.93, z - 0.1) - 0.042, 0.03);
    b = smin(b, cone(x, y, z, 0.01, 1.06, -0.005, 0.03, 1.2, 0.02, 0.048, 0.042), 0.03); // neck
    b = smin(b, head(x, y, z), 0.02);
    // Her right arm hangs, the hand on the seat; her left hand rests on her lap.
    b = smin(b, cone(x, y, z, -0.17, 1.03, -0.01, -0.21, 0.8, 0, 0.045, 0.038), 0.03);
    b = smin(b, cone(x, y, z, -0.21, 0.8, 0, -0.2, 0.6, 0.07, 0.036, 0.028), 0.02);
    b = smin(b, ell(x, y, z, -0.2, 0.55, 0.08, 0.025, 0.05, 0.035), 0.02);
    b = smin(b, cone(x, y, z, 0.17, 1.03, -0.01, 0.24, 0.82, 0.04, 0.045, 0.038), 0.03);
    b = smin(b, cone(x, y, z, 0.24, 0.82, 0.04, 0.12, 0.7, 0.17, 0.036, 0.028), 0.02);
    return smin(b, ell(x, y, z, 0.07, 0.67, 0.19, 0.045, 0.025, 0.05), 0.02);
  }

  function legs(x, y, z) { // the left leg crosses over the right, both feet forward
    const out = len(x, y - 0.33, z - 0.3) - 0.5;
    if (out > 0.06) return out;
    let b = cone(x, y, z, 0.09, 0.63, 0.06, 0.17, 0.6, 0.38, 0.09, 0.065);
    b = smin(b, cone(x, y, z, 0.17, 0.6, 0.38, 0.15, 0.1, 0.45, 0.06, 0.035), 0.03);
    b = smin(b, ell(x, y, z, 0.16, 0.03, 0.5, 0.04, 0.03, 0.08), 0.03);
    b = smin(b, cone(x, y, z, -0.08, 0.61, 0.06, 0, 0.48, 0.33, 0.085, 0.062), 0.04);
    b = smin(b, cone(x, y, z, 0, 0.48, 0.33, -0.15, 0.1, 0.4, 0.058, 0.035), 0.03);
    return smin(b, ell(x, y, z, -0.17, 0.03, 0.46, 0.04, 0.03, 0.08), 0.03);
  }

  function sdf(x, y, z) {
    const plinth = Math.max(Math.sqrt(x * x + z * z) - PLINTH, Math.abs(y - FLOOR / 2) + FLOOR / 2) - 0.008;
    let d = ell(x, y, z, 0, 0.3, -0.04, 0.23, 0.32, 0.21); // the stump
    let lap = ell(x, y, z, 0.06, 0.66, 0.15, 0.16, 0.05, 0.13); // cloth over the lap
    let side = cone(x, y, z, 0.16, 0.6, 0.08, 0.21, 0.04, 0.03, 0.08, 0.2); // falling to her left
    let back = cone(x, y, z, 0, 0.6, -0.12, 0, 0.04, -0.15, 0.12, 0.2); // and behind
    if (side < 0.04) side += 0.011 * Math.sin((x * 0.8 + z) * 55 + y * 6); // folds
    if (back < 0.04) back += 0.011 * Math.sin(x * 50 + y * 5);
    if (lap < 0.04) lap += 0.006 * Math.sin(x * 70 - z * 40);
    d = smin(smin(d, back, 0.06), smin(side, lap, 0.05), 0.05);
    d = smin(d, ell(x, y, z, 0, 0.64, 0.02, 0.19, 0.12, 0.15), 0.05); // hips
    const vase = smin(ell(x, y, z, 0.3, 0.17, -0.06, 0.07, 0.11, 0.07),
      cone(x, y, z, 0.3, 0.27, -0.06, 0.3, 0.36, -0.06, 0.028, 0.04), 0.03);
    return Math.min(plinth, vase, smin(d, smin(upper(x, y, z), legs(x, y, z), 0.04), 0.035));
  }

  window.StatueModel = { sdf, FLOOR, PLINTH, HEAD };
})();
