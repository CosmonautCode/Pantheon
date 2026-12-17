// Placing a building by hand (doc 35, the Overseer's "Raise"). The building's footprint follows
// the mouse on the map as a silhouette: green where it can stand, red where it cannot (the same
// rule as the server: open land, a tile clear of every place and of water, room for the door
// below). A click builds it there; a right-click or Esc cancels.
(() => {
"use strict";
const { poly } = Ground;
const S = (x, y, z) => Iso.screen(x, y, z);
const OPEN = new Set(['"', "T"]), ROAD = new Set([".", "P"]);
let job = null, bar = null;

function taken(places) {
  const cells = new Set();
  for (const p of Object.values(places)) {
    for (let y = p.y - 1; y < p.y + p.h + 2; y++) for (let x = p.x - 1; x < p.x + p.w + 1; x++) cells.add(`${x},${y}`);
  }
  return cells;
}

function fits(x, y, w, h, places) {
  if (x < 1 || y < 1 || x + w >= Iso.W || y + h >= Iso.H) return false;
  const busy = taken(places);
  for (let cy = y; cy < y + h; cy++) for (let cx = x; cx < x + w; cx++) {
    if (busy.has(`${cx},${cy}`) || !OPEN.has(Ground.at(cx, cy))) return false;
  }
  const door = Ground.at(x + Math.floor(w / 2), y + h);
  return OPEN.has(door) || ROAD.has(door);
}

function say(text, bad = false) {
  if (!bar) {
    bar = document.createElement("div");
    bar.className = "timelapse-bar place-bar";
    document.body.appendChild(bar);
  }
  bar.innerHTML = `<span${bad ? ' class="error"' : ""}>${Desk.esc(text)}</span><button id="place-cancel">Cancel</button>`;
  bar.querySelector("#place-cancel").onclick = cancel;
}

function start(found) {
  job = { ...found, at: null, ok: false };
  if (window.Desk?.show) Desk.show("World");
  say(`Place ${found.name}: move the mouse over the map and click where it should stand. Right-click or Esc cancels.`);
}

function cancel() {
  job = null;
  bar?.remove(); bar = null;
}

function move(gx, gy, places) {
  if (!job) return;
  const x = Math.floor(gx - job.w / 2 + 0.5), y = Math.floor(gy - job.h / 2 + 0.5);
  job.at = [x, y];
  job.ok = fits(x, y, job.w, job.h, places);
}

async function click(after) {
  if (!job?.at) return;
  if (!job.ok) { say(`${job.name} cannot stand there: it needs open land, clear of other places and water, with room for its door.`, true); return; }
  const [x, y] = job.at, kind = job.kind, name = job.name;
  try {
    const r = await fetch("/api/overseer/god", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "build_now", place: kind, x, y, message: job.message || "" }) });
    const out = await r.json().catch(() => ({}));
    if (!r.ok) { say(String(out.detail || "It was refused."), true); return; }
    job = null;
    say(`${name} is raised.`);
    setTimeout(cancel, 3000);
    after?.();
  } catch { say("The server did not answer.", true); }
}

// The silhouette: the footprint on the ground and the outline of a building above it.
function draw(ctx) {
  if (!job?.at) return;
  const [x, y] = job.at, { w, h } = job, top = 6 + 16;
  const fill = job.ok ? "rgba(90,200,120,0.35)" : "rgba(220,80,70,0.35)", line = job.ok ? "#5ac878" : "#dc5046";
  const ground = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
  poly(ctx, ground.map(([gx, gy]) => S(gx, gy, 6.2)), fill);
  ctx.strokeStyle = line; ctx.lineWidth = Math.max(1, 1.5 * Iso.Cam.zoom);
  ctx.beginPath();
  ground.forEach(([gx, gy], i) => {
    const [a, b] = S(gx, gy, 6.2), [c, d] = S(gx, gy, top);
    ctx.moveTo(a, b); ctx.lineTo(c, d);
    const [nx, ny] = ground[(i + 1) % 4], [e, f] = S(nx, ny, top);
    ctx.moveTo(c, d); ctx.lineTo(e, f);
  });
  ctx.stroke();
  const [dx, dy] = S(x + Math.floor(w / 2) + 0.5, y + h + 0.5, 6.2);  // the door
  ctx.fillStyle = line; ctx.beginPath(); ctx.arc(dx, dy, 3 * Iso.Cam.zoom, 0, Math.PI * 2); ctx.fill();
}

window.Placer = { start, cancel, move, click, draw, fits, active: () => !!job };
})();
