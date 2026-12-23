// Where the animals are on the map (plan 39, feature 11): the Farm's goats and hens, pets beside their
// owners, strays where they wait, gulls at the Harbour, a dolphin now and then, rabbits by the trees
// by day, and the fishing boat out at sea with its crew. The drawings are in model_animals.js. Few
// of them, and only those on screen, so a frame costs well under a millisecond.
"use strict";
(() => {
  const A = () => window.AnimalModels;
  const hash = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };
  const MIN_ZOOM = 0.5;  // farther out they are too small to see
  const PET = { cat: (x, y, o) => A().cat(x, y, o), dog: (x, y, o) => A().dog(x, y, o), fox: (x, y, o) => A().fox(x, y, o) };

  // Open water near the pier: the first spot out from its far end (in the pier's direction, else
  // any) with sea all round it, kept for each map. The boat fishes there; dolphins leap near it.
  let found = { grid: null, spot: null };
  function sea(state) {
    const port = state.places.port, grid = state.grid;
    if (!port || !state.pier?.length || !grid) return null;
    if (found.grid === grid) return found.spot;
    const [dx, dy] = port.door;
    const [px, py] = state.pier.reduce((a, b) => (Math.hypot(b[0] - dx, b[1] - dy) > Math.hypot(a[0] - dx, a[1] - dy) ? b : a));
    const len = Math.hypot(px - dx, py - dy) || 1, ways = [[(px - dx) / len, (py - dy) / len]];
    for (let k = 0; k < 16; k++) ways.push([Math.cos((k / 16) * 7), Math.sin((k / 16) * 7)]);
    const water = (x, y) => grid[Math.round(y)]?.[Math.round(x)] === "~";
    const open = (x, y) => [-2, 0, 2].every((a) => [-2, 0, 2].every((b) => water(x + a, y + b)));
    found = { grid, spot: null };
    for (const [ox, oy] of ways) {
      for (let d = 4; d <= 18 && !found.spot; d += 1) if (open(px + ox * d, py + oy * d)) found.spot = { x: px + ox * d, y: py + oy * d, ox, oy };
      if (found.spot) break;
    }
    return found.spot;
  }

  // The yard beside the Farm's shed (model_outdoor3.js puts the shed at the east end of a farm at
  // least 7 wide), else a strip inside the front fence.
  function yard(p) {
    if (p.w >= 7 && p.h >= 2) return { x0: p.x + p.w - 1.45, x1: p.x + p.w - 0.3, y0: p.y + 0.35, y1: p.y + p.h - 0.35 };
    return { x0: p.x + 0.5, x1: p.x + p.w - 0.5, y0: p.y + p.h - 0.6, y1: p.y + p.h - 0.35 };
  }

  function farm(state, herd, now, push, seen) {
    const p = state.places.farm;
    if (!p || !herd || !seen(p.x + p.w / 2, p.y + p.h / 2)) return;
    const y = yard(p), w = y.x1 - y.x0, h = y.y1 - y.y0;
    for (let i = 0; i < herd.goats; i++) {
      const t = now / 7000 + i * 1.7;
      push(A().goat(y.x0 + w * (0.2 + 0.6 * hash(i, 7)) + Math.sin(t) * 0.12, y.y0 + h * ((i + 0.5) / herd.goats),
        { coat: ["#f1ece2", "#8a5a3a", "#e9e2d4", "#4a3c34"][i % 4], flip: Math.cos(t) < 0, eat: Math.sin(now / 3100 + i) > 0.35 }));
    }
    for (let i = 0; i < herd.hens; i++) {
      const t = now / 2300 + i * 2.3;
      push(A().hen(y.x0 + w * hash(i, 3) + Math.sin(t) * 0.1, y.y0 + h * hash(3, i),
        { coat: ["#b5652e", "#f2efe8", "#2f2a28"][i % 3], flip: Math.cos(t) < 0, peck: Math.sin(now / 900 + i * 3) > 0.2 }));
    }
  }

  function pets(state, list, now, push, seen) {
    for (const pet of list || []) {
      const draw = PET[pet.kind];
      if (!draw) continue;
      const owner = pet.owner && !pet.until ? state.agents[pet.owner] : null;
      if (owner) {
        if (!owner.anchor || Homes.inside(owner) || owner.atSea || owner.gx === undefined) continue;  // indoors, or out of sight
        const side = hash(pet.id, 1) > 0.5 ? 1 : -1;
        if (seen(owner.gx, owner.gy)) push(draw(owner.gx + 0.45 * side, owner.gy + 0.3, { flip: side < 0, walk: owner.moving, sit: !owner.moving }));
        continue;
      }
      const p = state.places[pet.place];
      if (!p || !seen(p.x, p.y)) continue;
      const [dx, dy] = p.door || [p.x + p.w / 2, p.y + p.h - 1];
      push(draw(dx + 0.3 + hash(pet.id, 2) * 0.8, dy + 0.6, { sit: true, flip: hash(pet.id, 4) > 0.5 }));
    }
  }

  function wild(state, now, push, seen) {
    const port = state.places.port;
    if (port && seen(port.x + port.w / 2, port.y + port.h / 2)) {
      push(A().gull(port.x + 0.5, port.y + 0.4, {}), A().gull(port.x + port.w - 0.6, port.y + 0.5, { flip: true }));
      for (let i = 0; i < 2; i++) {
        const a = now / (5200 + i * 900) + i * 3, cx = port.x + port.w / 2, cy = port.y + port.h / 2;
        push(A().gull(cx + Math.cos(a) * 2.4, cy + Math.sin(a) * 1.4, { z: 46 + i * 10, fly: true, beat: now / 160 + i, flip: Math.sin(a) > 0 }));
      }
    }
    const out = sea(state), cycle = now % 45000;
    if (out && cycle < 4000) {  // a dolphin leaps for four seconds in every forty-five
      const k = Math.floor(now / 45000), d = 1 + hash(k, 5) * 1.5, w = (hash(5, k) - 0.5) * 3;
      const x = out.x + out.ox * d - out.oy * w, y = out.y + out.oy * d + out.ox * w;
      if (seen(x, y)) push(A().dolphin(x, y, cycle / 4000));
    }
    if (state.world.night || !state.trees.length) return;
    for (let i = 0; i < 4; i++) {
      const [x, y] = state.trees[Math.floor(hash(i, 9) * state.trees.length)];
      const hop = Math.max(0, Math.sin(now / 260 + i * 2)) * 0.06;
      if (seen(x, y)) push(A().rabbit(x + 0.7 + Math.sin(now / 4000 + i) * 0.2, y + 0.6 - hop, { flip: Math.cos(now / 4000 + i) < 0 }));
    }
  }

  function boat(state, trips, now, push, seen) {
    const out = sea(state), trip = (trips || []).find((t) => t.status === "out");
    if (!out || !trip || !seen(out.x, out.y)) return;
    const crew = trip.crew.map((slug, i) => {
      const a = state.agents[slug];
      const look = Cast.look(slug, a?.colour || "#888888", a?.body?.role || "");
      return [look, [2.1, 1.15, 0.55][i], [0.35, 0.6, 0.5][i], i % 2 ? "sw" : "se"];
    });
    const bob = Math.sin(now / 900) * 0.05;
    push(A().fishingBoat(out.x - 1.3, out.y - 0.5 + bob, crew, { night: !!state.world.night }));
  }

  // Each frame (viewer.js): depth-sorted items. ``ctx()`` gives the canvas being drawn (the map, or
  // the night's lights layer); ``seen(x, y)`` says whether a tile is on screen.
  function items(ctx, state, now, seen) {
    const found = [], kept = state.world?.animals;
    if (!kept || !window.AnimalModels || Iso.Cam.zoom < MIN_ZOOM || state.replay !== null) return found;
    const push = (...made) => made.forEach(([depth, draw]) => found.push([depth, () => draw(ctx())]));
    farm(state, kept.farm, now, push, seen);
    pets(state, kept.pets, now, push, seen);
    wild(state, now, push, seen);
    boat(state, kept.trips, now, push, seen);
    return found;
  }

  // Who is out at sea: they are drawn on the boat, not at the Harbour.
  function atSea(world) {
    return new Set((world?.animals?.trips || []).filter((t) => t.status !== "back").flatMap((t) => t.crew));
  }

  window.Creatures = { items, atSea, spot: sea };
})();
