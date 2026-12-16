// Idle animations (doc 34 section 7), drawn in code with the villager's rectangles. Each
// villager has its own phase from its slug, so they do not move together. An event sets
// a.doing = {kind, until} for a few seconds (talk, work, eat); otherwise the place's idle pose
// shows: breathing, a turn of the head, a short wander outdoors, a mug at the Tavern, a golf
// swing for Moba in the Park, a tapping foot at a busy door.
"use strict";
(() => {
  const SHOW = { talk: 3500, eat: 2500, work: 9000 };
  const KINDS = { said: "talk", asked: "talk", told: "talk", whispered: "talk", announced: "talk", worked: "work", ate: "eat" };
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

  function stick(ctx, x0, y0, x1, y1, colour, z) {
    ctx.strokeStyle = colour; ctx.lineWidth = 1.6 * z;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
  }

  // Props and arms over the drawn body (sx, sy: its feet on screen).
  function draw(ctx, a, sx, sy, z, now) {
    const b = a.body, t = now / 1000 + phase(b.slug) * 20;
    const doing = a.doing && now < a.doing.until ? a.doing.kind : null;
    const arm = (dx, dy) => { ctx.fillStyle = a.colour; ctx.fillRect(sx + dx * z, sy + dy * z, 2 * z, 5 * z); };
    if (doing === "talk") { arm(4 + Math.sin(t * 9), -14 + Math.sin(t * 7) * 2); return; }
    if (doing === "eat") { arm(3, -19 + Math.abs(Math.sin(t * 4)) * 4); return; }
    const tool = doing === "work" ? TOOLS[a.doing.place || b.place] : null;
    const swing = Math.sin(t * 5) * 4 * z;
    if (tool === "hoe" || tool === "hammer") stick(ctx, sx + 4 * z, sy - 14 * z, sx + 9 * z, sy - 4 * z + swing, "#6b4a2a", z);
    if (tool === "rod") { stick(ctx, sx + 4 * z, sy - 14 * z, sx + 16 * z, sy - 26 * z, "#6b4a2a", z); stick(ctx, sx + 16 * z, sy - 26 * z, sx + 18 * z, sy - 4 * z + swing / 2, "#cfd6dc", z * 0.5); }
    if (tool === "crate") { ctx.fillStyle = "#a87a46"; ctx.fillRect(sx - 5 * z, sy - 16 * z + swing / 3, 10 * z, 6 * z); }
    if (tool === "book") { ctx.fillStyle = "#e9e2cf"; ctx.fillRect(sx - 4 * z, sy - 14 * z, 8 * z, 4 * z); }
    if (tool) return;
    if (b.place === "tavern" && Math.sin(t * 0.8) > 0.6) { ctx.fillStyle = "#d9a441"; ctx.fillRect(sx + 4 * z, sy - 18 * z, 3 * z, 4 * z); }
    if (b.slug === "moba" && b.place === "park") stick(ctx, sx + 3 * z, sy - 12 * z, sx + 3 * z + Math.cos(t * 2) * 9 * z, sy - 3 * z + Math.sin(t * 2) * 3 * z, "#9aa3ab", z);
    if (a.waiting) { ctx.fillStyle = "#3b3b4a"; ctx.fillRect(sx + 1 * z, sy - 1 * z - Math.abs(Math.sin(t * 6)) * 2 * z, 3 * z, z); }
  }

  window.Poses = { note, idle, draw, phase };
})();
