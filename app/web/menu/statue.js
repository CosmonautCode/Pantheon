// ASCII statues. Statue.engine(model, options) draws any shape model (a signed distance field)
// as ASCII art, lit from behind by a cold light, with a slow camera that never goes round to
// its back; the figure is raymarched once per character cell, and only rays that enter its
// bounding sphere are marched. window.Statue is the main menu backdrop, "Nymph Untying Her
// Sandal" (statue_model.js), on a loop of shots that fade in and out.
"use strict";
(() => {
  const RAMP = " .:-=+*#%@";
  // The menu's loop of shots. Angles are degrees round her from the front (positive: to her left);
  // lift is the camera's height angle at the start and end; fl is the lens (bigger: tighter).
  const SHOTS = [
    { len: 22, at: [0, 0.66, 0.05], dist: 3.2, from: 60, to: -15, lift: [-2, 4], fl: 3.0 }, // low, wide
    { len: 18, at: [0.04, 1.22, 0.04], dist: 0.8, from: 15, to: 70, lift: [6, 12], fl: 2.6 }, // her head
    { len: 18, at: [0, 0.64, 0.05], dist: 3.0, from: -70, to: 35, lift: [10, 15], fl: 3.0 }, // wide
    { len: 18, at: [0.03, 0.92, 0.08], dist: 1.8, from: -40, to: 10, lift: [18, 12], fl: 2.8 }, // torso and lap
  ];
  const FADE = 1.2; // seconds of fade at each end of a shot

  const len = (x, y, z) => Math.sqrt(x * x + y * y + z * z); // Math.hypot is slow in V8
  const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);

  // A loop of shots as a camera path: where it looks (at), how far (dist), the angle round the
  // figure and the lift (degrees), the lens, and the brightness (fades at each end of a shot).
  const shotsPath = (shots) => {
    const loop = shots.reduce((s, x) => s + x.len, 0);
    return (t) => {
      let k = ((t % loop) + loop) % loop, shot = shots[0];
      for (const s of shots) { if (k < s.len) { shot = s; break; } k -= s.len; }
      const p = k / shot.len, fade = clamp(Math.min(k, shot.len - k) / FADE, 0, 1);
      return { at: shot.at, dist: shot.dist, fl: shot.fl, fade, angle: shot.from + (shot.to - shot.from) * p,
        lift: shot.lift[0] + (shot.lift[1] - shot.lift[0]) * p };
    };
  };

  // options: path (t => shot), centre and radius of the bounding sphere, floor and plinth (or
  // none), haze (light behind the figure), key (the key light's direction), colours (rgb at dark
  // and at bright; warm: blue rises last, for marble and gold), background, fps.
  function engine(model, o) {
    const { sdf } = model, C = o.centre, R = o.radius, FLOOR = o.floor, PLINTH = o.plinth ?? 0;
    let flare = 0, flareAt = 0; // a brief brightening, e.g. when the Overseer casts
    const K = o.key || [0.62, 0.45, -0.64]; // the key light's direction

    // Where the camera is at time t, which way it looks, and how bright the frame is (fades).
    function camera(t) {
      const shot = o.path(t), rad = Math.PI / 180;
      const th = shot.angle * rad, ph = shot.lift * rad;
      const T = shot.at, d = shot.dist;
      const cam = [T[0] + d * Math.cos(ph) * Math.sin(th), T[1] + d * Math.sin(ph), T[2] + d * Math.cos(ph) * Math.cos(th)];
      let f = [T[0] - cam[0], T[1] - cam[1], T[2] - cam[2]];
      const fl = len(...f); f = f.map((v) => v / fl);
      let r = [-f[2], 0, f[0]]; const rl = len(...r); r = r.map((v) => v / rl);
      const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
      const fade = shot.fade;
      return { cam, f, r, u, lens: shot.fl, fade: fade * fade * (3 - 2 * fade) };
    }

    function shade(ox, oy, oz, dx, dy, dz) {
      const bx = ox - C[0], by = oy - C[1], bz = oz - C[2];
      const b = bx * dx + by * dy + bz * dz, h = b * b - (bx * bx + by * by + bz * bz - R * R);
      if (h > 0) {
        let t = Math.max(0, -b - Math.sqrt(h));
        const end = -b + Math.sqrt(h);
        for (let i = 0; i < 48 && t < end; i++) { // one cell spans about 0.004 of distance
          const x = ox + dx * t, y = oy + dy * t, z = oz + dz * t, d = sdf(x, y, z);
          if (d < 0.0012 * t) return lit(x, y, z, dx, dy, dz);
          t += Math.max(d, 0.002);
        }
      }
      if (FLOOR != null && dy < 0) { // the floor: a pool of light round the plinth, darker at its foot
        const t = (FLOOR - oy) / dy, x = ox + dx * t, z = oz + dz * t, r = Math.sqrt(x * x + z * z);
        return 0.16 * Math.exp(-r * r * 0.7) * (r < PLINTH ? 1 : 0.45 + 0.55 * clamp((r - PLINTH) / 0.5, 0, 1));
      }
      return -1; // sky: the caller draws the backdrop
    }

    function lit(x, y, z, dx, dy, dz) {
      const e = 0.0015, k = sdf(x, y, z);
      let nx = sdf(x + e, y, z) - k, ny = sdf(x, y + e, z) - k, nz = sdf(x, y, z + e) - k;
      const nl = len(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
      const key = Math.max(0, nx * K[0] + ny * K[1] + nz * K[2]); // by default behind, right, above
      const fill = Math.max(0, nx * -0.55 + ny * 0.35 + nz * 0.76); // softer, from the front left
      const rim = Math.pow(1 - Math.max(0, -(nx * dx + ny * dy + nz * dz)), 3);
      const ao = clamp(0.4 + 6 * sdf(x + nx * 0.06, y + ny * 0.06, z + nz * 0.06), 0, 1);
      return clamp((0.05 + 0.9 * key + 0.24 * fill + 0.45 * rim) * ao, 0, 1);
    }

    // One frame as rows of ramp levels (0 = empty). Cells are cw x ch pixels; the figure is
    // centred at cx (a share of the width) so the menu on the left stays clear.
    function render(cols, rows, t, cw, ch, cx) {
      const { cam, f, r, u, lens: fl, fade } = camera(t), W = cols * cw, H = rows * ch, scale = H * 0.5;
      const boost = 1 + flare * Math.max(0, 1 - (performance.now() - flareAt) / 1400);
      const out = [];
      for (let j = 0; j < rows; j++) {
        const row = new Uint8Array(cols), v = -((j + 0.5) * ch - H * 0.53) / scale;
        for (let i = 0; i < cols; i++) {
          const uu = ((i + 0.5) * cw - W * cx) / scale;
          let dx = f[0] * fl + r[0] * uu + u[0] * v, dy = f[1] * fl + r[1] * uu + u[1] * v, dz = f[2] * fl + r[2] * uu + u[2] * v;
          const dl = len(dx, dy, dz); dx /= dl; dy /= dl; dz /= dl;
          let s = shade(cam[0], cam[1], cam[2], dx, dy, dz);
          if (s > 0) s = Math.min(1, s * fade * boost);
          const top = RAMP.length - 1;
          if (s >= 0.06) { row[i] = Math.round(clamp(Math.pow(s, 0.8), 0, 1) * top); continue; }
          // Dim things (haze in the light behind the figure, the floor) as dithered dots, and
          // a little drifting dust.
          if (s < 0) s = (o.haze ?? 0.035) * boost * Math.exp(-uu * uu * 2.5) * clamp(0.3 + 0.7 * v, 0, 1);
          const h = Math.sin((i * 127.1 + Math.floor(j + t * 0.8) * 311.7) * 0.0123) * 43758.5;
          if (h - Math.floor(h) > 0.997) s = 0.25;
          row[i] = Math.min(top, Math.floor(s * top * 1.4 + BAYER[(j & 3) * 4 + (i & 3)]));
        }
        out.push(row);
      }
      return out;
    }

    // Draw on a canvas: one text run per row and brightness level, in a monospace font. The
    // canvas fills the window, or with fit: "box" its own box; it stops once it leaves the page,
    // and skips frames while it is hidden.
    function start(canvas, { cx = null, fit = "window", lines = 84 } = {}) {
      const ctx = canvas.getContext("2d"), still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      const [lo, hi] = o.colours;
      const colours = Array.from(RAMP, (_, k) => { const a = k / (RAMP.length - 1);
        const curve = o.warm ? [a, a, a * a] : [a * a, a, a]; // cold: red comes in last; warm: blue
      return `rgb(${[0, 1, 2].map((i) => Math.round(lo[i] + (hi[i] - lo[i]) * curve[i])).join(", ")})`; });
      let last = 0, t0 = 0;
      const draw = (now) => {
        const dpr = window.devicePixelRatio || 1;
        const W = Math.round((fit === "box" ? canvas.clientWidth : innerWidth) * dpr), H = Math.round((fit === "box" ? canvas.clientHeight : innerHeight) * dpr);
        if (!W || !H) return;
        if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
        const ch = Math.max(9, Math.round(H / lines)), font = `${ch}px ui-monospace, Consolas, monospace`;
        ctx.font = font;
        const cw = ctx.measureText("M").width || ch * 0.6, cols = Math.ceil(W / cw), rows = Math.ceil(H / ch);
        const grid = render(cols, rows, now / 1000, cw, ch, cx ?? (W > 900 * dpr ? 0.68 : 0.5));
        ctx.fillStyle = o.background; ctx.fillRect(0, 0, W, H);
        ctx.textBaseline = "top";
        for (let k = 1; k < RAMP.length; k++) {
          ctx.fillStyle = colours[k];
          for (let j = 0; j < rows; j++) {
            let line = "", any = false;
            for (let i = 0; i < cols; i++) { const hit = grid[j][i] === k; line += hit ? RAMP[k] : " "; any ||= hit; }
            if (any) ctx.fillText(line, 0, j * ch);
          }
        }
      };
      let live = true;
      const loop = (now) => {
        if (!t0) t0 = now - FADE * 1000; // open on the first shot, already faded in
        if (fit === "box" && !canvas.isConnected) return; // its page was redrawn or left
        if (now - last >= 1000 / (o.fps || 20) && canvas.getClientRects().length) { last = now; draw(now - t0); } // not while hidden (display: none)
        if (!still && live) requestAnimationFrame(loop);
      };
      requestAnimationFrame(loop);
      return () => (live = false);
    }

    const pulse = (strength = 0.8) => { flare = strength; flareAt = performance.now(); };
    return { render, start, camera, pulse };
  }

  const nymph = engine(window.StatueModel, { path: shotsPath(SHOTS), centre: [0, 0.62, 0], radius: 0.9,
    floor: window.StatueModel.FLOOR, plinth: window.StatueModel.PLINTH, background: "#04080b",
    colours: [[18, 44, 58], [200, 240, 255]] });
  window.Statue = { ...nymph, engine, shotsPath, RAMP, LOOP: SHOTS.reduce((s, x) => s + x.len, 0) };
})();
