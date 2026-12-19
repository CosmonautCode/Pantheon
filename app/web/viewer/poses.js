// Idle animations (doc 34 section 7), drawn in code with the villager's rectangles. Each
// villager has its own phase from its slug, so they do not move together. An event sets
// a.doing = {kind, until} for a few seconds (talk, work, eat); otherwise the place's idle pose
// shows: breathing, a turn of the head, a short wander outdoors, a mug at the Tavern, a golf
// swing for Moba in the Park, a tapping foot at a busy door.
"use strict";
(() => {
  const SHOW = { talk: 3500, eat: 2500, work: 9000, carry: 6000, throw: 2500, shoot: 1600 };
  const KINDS = { said: "talk", asked: "talk", told: "talk", whispered: "talk", announced: "talk", worked: "work", ate: "eat",
    fetched_water: "carry", doused: "throw",
    shot: "shoot", zombie_shot: "shoot" };  // doc 35: the bucket line
  const TOOLS = { farm: "hoe", olive_grove: "hoe", port: "rod", workshop: "hammer", market: "crate", library: "book" };
  const OUTDOOR = new Set(["square", "market", "farm", "park", "port", "olive_grove", "graveyard"]);

  const phase = (slug) => [...(slug || "")].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 1000, 7) / 1000;

  // A world event: the actor's pose for a few seconds.
  function note(a, e, now = performance.now()) {
    if (!a || !e) return;
    if (e.kind === "shift_ended") { a.doing = null; return; }
    const kind = KINDS[e.kind];
    if (kind) a.doing = { kind, until: now + SHOW[kind], place: e.place };
  }

  // How the body sways now: breathing, and a short wander when standing outdoors.
  function idle(a, now) {
    const p = phase(a.body?.slug), t = now / 1000 + p * 20;
    const breathe = Math.sin(t * 1.8) > 0.92 ? 1 : 0;
    const out = OUTDOOR.has(a.body?.place) && !a.moving && !a.doing;
    const wander = out ? Math.max(0, Math.sin(t * 0.17)) ** 6 * 0.6 : 0;
    return { dy: breathe, dx: wander * Math.cos(p * 9), dz: wander * Math.sin(p * 9), head: Math.sin(t * 0.4) > 0.97 ? 1 : 0 };
  }

  // What the villager holds now: the tool of their place at work, a mug, a golf club, or a gun.
  function holding(a, now) {
    const b = a.body, t = now / 1000 + phase(b.slug) * 20;
    const doing = a.doing && now < a.doing.until ? a.doing.kind : null;
    if (doing) {
      const at = a.doing?.place || b.place;
      const tool = doing === "work" ? (TOOLS[at] || (String(at).startsWith("site_") ? "hammer" : null)) : null;
      return { doing, tool };
    }
    if (b.place === "tavern" && Math.sin(t * 0.8) > 0.6) return { doing: null, tool: "mug" };
    if (b.slug === "moba" && b.place === "park") return { doing: null, tool: "club" };
    return { doing: null, tool: null };
  }
  // Which of the figure's arms a pose uses (the figure leaves those out: model_people.js).
  function uses(a, now) {
    const { doing, tool } = holding(a, now);
    if (!doing && !tool) return {};
    return { near: true, far: tool === "crate" || tool === "book" };
  }

  // Props and arms over the drawn body (sx, sy: its feet on screen). The props are in props.js.
  // Each hand is the figure's own arm reaching to it (look: the villager's look).
  function draw(ctx, a, sx, sy, z, now, look) {
    const b = a.body, t = now / 1000 + phase(b.slug) * 20;
    const doing = a.doing && now < a.doing.until ? a.doing.kind : null;
    const hand = (dx, dy) => People.reach(ctx, look, sx, sy, z, dx, dy);
    const arm = (dx, dy) => hand(dx + 1.5, dy + 1);  // a raised arm: its hand near the old top
    const hold = (name, dx, dy, angle = 0, extra) => { Props.draw(ctx, name, sx + dx * z, sy + dy * z, z, { angle, extra }); hand(dx, dy); };
    const gun = a.gun && (/revolver/.test(a.gun) ? "revolver" : "pistol");
    if (doing === "shoot") {  // the arm straight out, with a flash and a kick
      const since = a.doing.until - now, kick = since > SHOW.shoot - 160 ? 1 : 0;
      hold(gun || "revolver", 9 - kick, -13.6, kick * -0.25);
      if (since > SHOW.shoot - 110) Props.flash(ctx, sx + (9 - kick) * z, sy - 14.1 * z, z, kick * -0.25, 1, 7.5);
      return;
    }
    if (gun) Props.draw(ctx, "holster", sx - 4.2 * z, sy - 7.5 * z, z);
    if (doing === "talk") { arm(4 + Math.sin(t * 9), -14 + Math.sin(t * 7) * 2); return; }
    if (doing === "eat") { arm(3, -19 + Math.abs(Math.sin(t * 4)) * 4); return; }
    if (doing === "carry") { hold("bucket", 5.5, -9, Math.sin(t * 6) * 0.08); return; }
    if (doing === "throw") {  // swung up and out, and the water flies
      const up = Math.max(0, Math.sin(t * 6));
      hold("bucket", 6 + up * 3, -11 - up * 7, -up * 1.3, up < 0.6);
      ctx.fillStyle = "rgba(150,205,240,0.85)";
      if (up > 0.6) for (let i = 0; i < 6; i++) ctx.fillRect(sx + (13 + i * 2.4) * z, sy - (21 - (i - 2) ** 2 * 0.7) * z, 1.5 * z, 1.5 * z);
      return;
    }
    const at = a.doing?.place || b.place;
    const tool = doing === "work" ? (TOOLS[at] || (String(at).startsWith("site_") ? "hammer" : null)) : null;  // doc 35: builders hammer
    const swing = Math.sin(t * 5);
    if (tool === "hoe") { hold("hoe", 3.5, -11 + swing, 0.75 + swing * 0.25); hand(7.5, -7 + swing * 2); }
    if (tool === "hammer") hold("hammer", 5, -12, -0.5 + swing * 0.8);
    if (tool === "rod") {
      hold("rod", 5, -12, -0.7, swing);
      ctx.strokeStyle = "rgba(225,232,238,0.8)"; ctx.lineWidth = 0.4 * z;  // the line, down to the water
      ctx.beginPath(); ctx.moveTo(sx + 19.3 * z, sy - 21.4 * z); ctx.lineTo(sx + 20.5 * z, sy + (1 + swing) * z); ctx.stroke();
      ctx.fillStyle = "#d63a3a"; ctx.fillRect(sx + 19.9 * z, sy + (0.5 + swing) * z, 1.3 * z, 1.3 * z);
    }
    if (tool === "crate") { Props.draw(ctx, "crate", sx, sy + (-12 + swing) * z, z); hand(-6, -11 + swing); hand(6, -11 + swing); }
    if (tool === "book") { Props.draw(ctx, "book", sx, sy - 11 * z, z); hand(-5, -10); hand(5, -10); }
    if (tool) return;
    if (b.place === "tavern" && Math.sin(t * 0.8) > 0.6) hold("mug", 5, -14);
    if (b.slug === "moba" && b.place === "park") hold("club", 3, -10, 0.9 + Math.sin(t * 2) * 0.9);
    if (a.waiting) { ctx.fillStyle = "#3b3b4a"; ctx.fillRect(sx + 1 * z, sy - 1 * z - Math.abs(Math.sin(t * 6)) * 2 * z, 3 * z, z); }
  }

  window.Poses = { note, idle, draw, phase, uses };
})();
