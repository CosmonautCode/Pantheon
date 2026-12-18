// Homes (the user's design of 2026-12-18): a villager asleep at home is inside, out of sight. Over
// the door, a small marker in their colour shows each one inside, and a few "z"s drift from the
// roof. The door stands open and lit a moment as someone goes in or out. At night a house is dark
// when nobody at home is awake. Hovering a house shows its card: who lives there, who is inside
// now and what they are doing, and what is kept there.
"use strict";
(() => {
  const ASLEEP = new Set(["asleep", "unconscious"]);
  const DOOR_MS = 1400;  // how long the door stands open
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

  // Is villager ``a`` inside their house (asleep there, not on the way)?
  function inside(a) {
    const b = a.body;
    return !!b && ASLEEP.has(b.status) && !a.moving && String(b.place).startsWith("home_");
  }

  // Each frame: who is inside each house, doors opening as someone goes in or out, dark windows.
  function update(agents, places, now, night) {
    const sleepers = {}, awake = new Set();
    for (const a of agents) {
      const b = a.body;
      if (!b) continue;
      const now_in = inside(a);
      if (a._inside !== undefined && now_in !== a._inside) {
        const p = places[now_in ? b.place : a._home];
        if (p) p.doorUntil = now + DOOR_MS;
      }
      a._inside = now_in;
      if (now_in) { a._home = b.place; (sleepers[b.place] ||= []).push(a); }
      if (b.status === "awake") awake.add(b.place);
    }
    for (const p of Object.values(places)) {
      if (p.kind !== "home") continue;
      p.sleepers = sleepers[p.key] || [];
      p.dark = night && !awake.has(p.key);
    }
  }

  // The open door, lit from inside (drawn over the house's image: models.js).
  function door(ctx, p, now) {
    if (!(p.doorUntil > now)) return;
    const y1 = p.y + p.h - 0.32, dx = p.door[0] + 0.5, z0 = 8;
    const front = Eng.face([[p.x, y1, z0], [p.x + p.w, y1, z0], [p.x + p.w, y1, z0 + 11]], [p.x, y1, z0], [1, 0, 0], [0, 0, 1], [dx, y1 - 1, z0], "#000000");
    if (!Eng.visible(front)) return;
    const pts = [[dx - 0.2, y1 + 0.01, z0], [dx + 0.2, y1 + 0.01, z0], [dx + 0.2, y1 + 0.01, z0 + 11], [dx - 0.2, y1 + 0.01, z0 + 11]].map((q) => Iso.screen(...q));
    Eng.emit(ctx, pts, "rgba(255,214,120,0.9)", "#ffd27a");
  }

  // Over the map, after the sky: the markers of those inside, and the "z"s from the roof.
  function overlay(ctx, places, now) {
    const z = Iso.Cam.zoom;
    if (z < 0.45) return;
    for (const p of Object.values(places)) {
      if (p.kind !== "home" || !p.sleepers?.length) continue;
      const [dx, dy] = Iso.screen(p.door[0] + 0.5, p.y + p.h + 0.15, 23);
      const r = 4.2 * z, gap = 10 * z, x0 = dx - ((p.sleepers.length - 1) * gap) / 2;
      p.sleepers.forEach((a, i) => {
        const x = x0 + i * gap, y = dy - 4 * z;
        ctx.fillStyle = "rgba(0,0,0,0.35)"; ctx.beginPath(); ctx.arc(x, y + 0.8 * z, r + 1.2 * z, 0, 7); ctx.fill();
        ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(x, y, r + 1 * z, 0, 7); ctx.fill();
        ctx.fillStyle = a.colour; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fill();
        ctx.fillStyle = "#ffffff"; ctx.font = `700 ${Math.round(5.5 * z)}px Segoe UI, sans-serif`; ctx.textAlign = "center";
        ctx.fillText((a.body.name || "?")[0].toUpperCase(), x, y + 2 * z);
        ctx.fillStyle = "#2a3a6a"; ctx.font = `700 ${Math.round(5 * z)}px Segoe UI, sans-serif`; ctx.fillText("z", x + r, y - r * 0.6);
        ctx.textAlign = "left";
      });
      const [sx, sy] = Iso.screen(p.x + 0.9, p.y + 0.8, 43), seed = (p.x * 7 + p.y) % 10 / 10;
      ["z", "z", "Z"].forEach((ch, i) => {
        const t = ((now / 2400) + i / 3 + seed) % 1;
        ctx.fillStyle = `rgba(230,236,255,${0.95 - t * 0.7})`; ctx.font = `700 ${Math.round((6 + t * 6) * z)}px Segoe UI, sans-serif`;
        ctx.fillText(ch, sx - 6 * z + t * 10 * z, sy - t * 22 * z);
      });
    }
  }

  // The house under the mouse: its footprint and its height, as they stand on screen.
  function at(sx, sy, places) {
    let best = null;
    for (const p of Object.values(places)) {
      if (p.kind !== "home") continue;
      const pts = [];
      for (const [x, y] of [[p.x, p.y], [p.x + p.w, p.y], [p.x + p.w, p.y + p.h], [p.x, p.y + p.h]]) for (const h of [6, 40]) pts.push(Iso.screen(x, y, h));
      const xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]);
      if (sx < Math.min(...xs) || sx > Math.max(...xs) || sy < Math.min(...ys) || sy > Math.max(...ys)) continue;
      const d = Iso.depth(p.x + p.w / 2, p.y + p.h / 2);
      if (!best || d > best.d) best = { p, d };
    }
    return best?.p || null;
  }

  // ---- the house card on hover ----------------------------------------------------------------
  const seen = {};  // key -> {at, data}: fetched again after a few seconds
  let shown = null, el = null;
  function card() {
    if (!el) { el = document.createElement("div"); el.className = "card house-card hidden"; document.getElementById("stage").appendChild(el); }
    return el;
  }
  function render(d) {
    const dot = (c) => `<span class="hc-dot" style="background:${esc(c)}"></span>`;
    const who = (d.people || []).map((x) => {
      const asleep = x.status === "asleep" || x.status === "unconscious";
      const state = asleep ? `Asleep${x.since ? `, since ${esc(x.since)}` : ""}` : esc(x.status === "awake" ? "Awake" : x.status);
      return `<div class="hc-who">${dot(x.colour)}<b>${esc(x.name.split(" ")[0])}</b><span class="hc-state ${asleep ? "asleep" : "awake"}">${state}</span>
        ${x.intention ? `<span class="hc-doing">"${esc(x.intention)}"</span>` : ""}</div>`;
    }).join("") || '<div class="row">Nobody is home.</div>';
    const stored = Object.entries(d.stored || {}).sort().map(([k, n]) => `<span>${esc(k.replace(/_/g, " "))} ×${n}</span>`).join("");
    const cond = Math.max(0, Math.min(100, d.condition ?? 100));
    return `<h3>${esc(d.name)}</h3><div class="row">${esc(d.key.replace("home_", "Home "))} · condition ${cond}%</div>
      <div class="hc-bar"><div style="width:${cond}%"></div></div>
      <h4>Lives here</h4><div class="row">${(d.household || []).map((x) => `${dot(x.colour)} ${esc(x.name.split(" ")[0])}`).join(" &nbsp;") || "Nobody"}</div>
      <h4>Inside now</h4>${who}
      <h4>Stored here</h4><div class="hc-stored">${stored || '<span class="hc-none">Nothing</span>'}</div>
      <div class="hc-foot">Click the house for the full card.</div>`;
  }
  async function load(key) {
    try { seen[key] = { at: performance.now(), data: await (await fetch(`/api/places/${encodeURIComponent(key)}`)).json() }; }
    catch { return; }
    if (shown === key) card().innerHTML = render(seen[key].data);
  }
  // Show the card of house ``p`` near (sx, sy), or hide it (p null).
  function hover(p, sx, sy) {
    const c = card();
    if (!p) { shown = null; c.classList.add("hidden"); return; }
    if (shown !== p.key) {
      shown = p.key;
      c.innerHTML = seen[p.key]?.data ? render(seen[p.key].data) : `<h3>${esc(p.name)}</h3><div class="row">…</div>`;
    }
    if (!seen[p.key] || performance.now() - seen[p.key].at > 4000) { seen[p.key] = { at: performance.now(), data: seen[p.key]?.data || null }; load(p.key); }
    const stage = document.getElementById("stage").getBoundingClientRect(), w = 300, h = c.offsetHeight || 260;
    c.style.left = `${Math.min(sx + 18, stage.width - w - 8)}px`;
    c.style.top = `${Math.max(8, Math.min(sy + 12, stage.height - h - 8))}px`;
    c.classList.remove("hidden");
  }

  window.Homes = { inside, update, door, overlay, at, hover };
})();
