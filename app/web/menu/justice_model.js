// Lady Justice as a marble bust, the Overseer's backdrop (plan 21): a signed distance field of
// rounded shapes, after a classical bust. Her head lifts and tilts a little to her right; a
// cloth wraps her brow and blinds her eyes, with a laurel wreath over it; drapery covers her
// shoulders; she stands on a square pedestal. She faces +z.
"use strict";
(() => {
  const len = (x, y, z) => Math.sqrt(x * x + y * y + z * z);
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const smin = (a, b, k) => { const h = clamp(0.5 + (0.5 * (b - a)) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h); };
  const smax = (a, b, k) => -smin(-a, -b, k);
  function cone(x, y, z, ax, ay, az, bx, by, bz, r1, r2) {
    const px = x - ax, py = y - ay, pz = z - az, dx = bx - ax, dy = by - ay, dz = bz - az;
    const h = clamp((px * dx + py * dy + pz * dz) / (dx * dx + dy * dy + dz * dz), 0, 1);
    return len(px - dx * h, py - dy * h, pz - dz * h) - (r1 + (r2 - r1) * h);
  }
  function ell(x, y, z, rx, ry, rz) { // an ellipsoid at the origin
    const ax = x / rx, ay = y / ry, az = z / rz, k0 = len(ax, ay, az), k1 = len(ax / rx, ay / ry, az / rz);
    return k1 === 0 ? -Math.min(rx, ry, rz) : (k0 * (k0 - 1)) / k1;
  }
  const norm = (v) => { const l = len(...v); return v.map((c) => c / l); };
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

  // The head's frame: centre H, face direction F (lifted), up U and side S (to her left).
  const HEAD = [0, 1.04, 0.04], SCALE = 1.5; // the head is drawn 1.5 times its sketch size
  const F = norm([-0.12, 0.42, 0.9]);
  const S = norm(cross([0.08, 1, -0.1], F));
  const U = cross(F, S);
  const local = (x, y, z) => {
    const px = x - HEAD[0], py = y - HEAD[1], pz = z - HEAD[2];
    return [px * S[0] + py * S[1] + pz * S[2], px * U[0] + py * U[1] + pz * U[2], px * F[0] + py * F[1] + pz * F[2]];
  };

  function head(x, y, z) {
    const [s0, u0, f0] = local(x, y, z), s = s0 / SCALE, u = u0 / SCALE, f = f0 / SCALE;
    if (len(s, u, f) > 0.24) return (len(s, u, f) - 0.2) * SCALE;
    return headSketch(s, u, f) * SCALE;
  }

  function headSketch(s, u, f) {
    let h = ell(s, u, f, 0.1, 0.13, 0.115); // skull and face
    h = smin(h, ell(s, u + 0.085, f - 0.055, 0.045, 0.035, 0.04), 0.035); // jaw and chin
    h = smin(h, ell(s, u + 0.005, f - 0.112, 0.014, 0.034, 0.02), 0.012); // nose
    h = smin(h, ell(s, u + 0.052, f - 0.1, 0.03, 0.012, 0.014), 0.01); // lips
    // The blindfold: a band of cloth round the head over the eyes, with soft folds.
    let band = smax(ell(s, u, f, 0.112, 0.142, 0.128), Math.abs(u - 0.03) - 0.04, 0.01);
    band += 0.004 * Math.sin(s * 90 + u * 40);
    // The wrap over the crown and the back of the head, gathered in folds.
    let wrap = smax(ell(s, u - 0.02, f + 0.015, 0.118, 0.14, 0.128), -(u - 0.035), 0.02);
    if (wrap < 0.03) wrap += 0.007 * Math.sin(s * 60 + f * 35 + u * 20);
    // The laurel: a ring over the cloth, its leaves standing up in a row.
    const ring = Math.sqrt(s * s + (f + 0.01) * (f + 0.01));
    const a = Math.atan2(s, f + 0.01);
    let laurel = len(ring - 0.125, u - 0.075 - 0.02 * Math.max(0, Math.sin(a * 13)), 0) - 0.017;
    laurel = Math.max(laurel, -(f + 0.06)); // not across her brow at the front
    return Math.min(smin(h, band, 0.006), wrap, laurel);
  }

  function bust(x, y, z) {
    const out = len(x, y - 0.7, z) - 0.66;
    if (out > 0.06) return out;
    let b = ell(x, y - 0.56, z + 0.02, 0.38, 0.2, 0.2); // chest and shoulders
    b = smin(b, ell(x - 0.25, y - 0.6, z + 0.02, 0.14, 0.11, 0.14), 0.06); // her left shoulder
    b = smin(b, ell(x + 0.25, y - 0.6, z + 0.02, 0.14, 0.11, 0.14), 0.06); // her right
    b = smax(b, 0.38 - y, 0.02); // cut flat underneath, as busts are
    b = smin(b, cone(x, y, z, 0, 0.66, 0, -0.01, 0.92, 0.04, 0.1, 0.085), 0.06); // the neck
    // Drapery from her right shoulder across the chest, in folds.
    let cloth = smax(ell(x + 0.04, y - 0.56, z + 0.01, 0.39, 0.19, 0.215), Math.max(0.66 - y - x * 0.45, 0.4 - y), 0.03);
    if (cloth < 0.03) cloth += 0.01 * Math.sin(x * 38 + y * 26);
    // The cloth from her head falls behind her right shoulder.
    const tail = cone(x, y, z, -0.14, 1.04, -0.1, -0.23, 0.66, -0.1, 0.08, 0.11);
    return Math.min(smin(b, cloth, 0.02), tail + 0.006 * Math.sin(y * 50));
  }

  function sdf(x, y, z) {
    const pedestal = Math.max(Math.abs(x) - 0.2, Math.abs(z) - 0.17, Math.abs(y - 0.2) - 0.19) - 0.01;
    const step = Math.max(Math.abs(x) - 0.25, Math.abs(z) - 0.21, Math.abs(y - 0.03) - 0.03) - 0.006;
    return Math.min(pedestal, step, bust(x, y, z), head(x, y, z));
  }

  window.JusticeModel = { sdf, HEAD };
})();
