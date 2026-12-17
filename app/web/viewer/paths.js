// Walks that follow the paths (doc 34 section 7). Over the walkable tiles the server sends
// (snapshot map.walkable), so walkers go round buildings and water, and roads cost less than
// open ground, so they keep to the roads. A walk ends before the next hour: its speed is the
// normal speed, or faster when the time left is short.
"use strict";
(() => {
  const NORMAL = 3.2; // tiles a second
  const MOVES = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  let rows = [], walk = new Set(), cache = new Map(), deadline = 0, grown = {};

  function setGrid(grid, walkable) {
    rows = grid || [];
    walk = new Set(walkable || 's".P,FWD');
    cache = new Map();
  }

  const ok = (x, y) => y >= 0 && y < rows.length && x >= 0 && x < rows[y].length && walk.has(rows[y][x]);

  // The nearest walkable tile to a point (a spot indoors or on a stall may not be walkable).
  function near(x, y) {
    const tx = Math.floor(x), ty = Math.floor(y);
    for (let r = 0; r < 6; r++) for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
      if (ok(tx + dx, ty + dy)) return [tx + dx, ty + dy];
    }
    return null;
  }

  // What a step onto a tile costs: villagers keep to the roads (path, cobbles, planks, doors),
  // cross a place's lawn or field when they must, and grass or sand only as a last resort.
  const COST = { ".": 1, P: 1, W: 1, D: 1, ",": 2, F: 2 };
  // Doc 35: a road grown over past 50 is as slow as grass.
  const cost = (x, y) => ((grown[`${x},${y}`] || 0) > 50 ? 5 : COST[rows[y][x]] || 5);

  function setOvergrown(found) {
    const next = found || {};
    if (JSON.stringify(next) !== JSON.stringify(grown)) { grown = next; cache = new Map(); }
  }

  // The cheapest way along walkable tiles (Dijkstra, with a small binary heap).
  function search(from, to) {
    const key = `${from}|${to}`;
    if (cache.has(key)) return cache.get(key);
    const w = rows[0]?.length || 0, start = from[1] * w + from[0], goal = to[1] * w + to[0];
    const best = new Map([[start, 0]]), prev = new Map([[start, -1]]), heap = [[0, start]];
    const push = (item) => {
      heap.push(item);
      for (let i = heap.length - 1; i > 0;) {
        const up = (i - 1) >> 1;
        if (heap[up][0] <= heap[i][0]) break;
        [heap[up], heap[i]] = [heap[i], heap[up]]; i = up;
      }
    };
    const pop = () => {
      const top = heap[0], last = heap.pop();
      if (heap.length) {
        heap[0] = last;
        for (let i = 0; ;) {
          const l = 2 * i + 1, r = l + 1;
          let m = i;
          if (l < heap.length && heap[l][0] < heap[m][0]) m = l;
          if (r < heap.length && heap[r][0] < heap[m][0]) m = r;
          if (m === i) break;
          [heap[m], heap[i]] = [heap[i], heap[m]]; i = m;
        }
      }
      return top;
    };
    while (heap.length) {
      const [d, id] = pop();
      if (id === goal) break;
      if (d > best.get(id)) continue;
      const x = id % w, y = Math.floor(id / w);
      for (const [dx, dy] of MOVES) {
        const nx = x + dx, ny = y + dy;
        if (!ok(nx, ny)) continue;
        const nid = ny * w + nx, nd = d + cost(nx, ny);
        if (nd < (best.get(nid) ?? Infinity)) { best.set(nid, nd); prev.set(nid, id); push([nd, nid]); }
      }
    }
    let tiles = null;
    if (prev.has(goal)) {
      tiles = [];
      for (let id = goal; id !== -1; id = prev.get(id)) tiles.unshift([id % w, Math.floor(id / w)]);
    }
    if (cache.size > 2000) cache.clear();
    cache.set(key, tiles);
    return tiles;
  }

  // Keep only the corners, so walkers do not zig-zag along a straight road.
  function corners(points) {
    return points.filter((p, i) => {
      if (i === 0 || i === points.length - 1) return true;
      const [a, b] = [points[i - 1], points[i + 1]];
      return (p[0] - a[0]) * (b[1] - p[1]) !== (p[1] - a[1]) * (b[0] - p[0]);
    });
  }

  // The points from (x0, y0) to (x1, y1) along the paths, or a straight line when none is found.
  function route(x0, y0, x1, y1) {
    const a = near(x0, y0), b = near(x1, y1);
    const tiles = a && b ? search(a, b) : null;
    if (!tiles) return [[x0, y0], [x1, y1]];
    return corners([[x0, y0], ...tiles.map(([x, y]) => [x + 0.5, y + 0.5]), [x1, y1]]);
  }

  const length = (pts) => pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);

  // The time the next hour starts (from the between_hours status), so walks end before it.
  const setDeadline = (ms) => { deadline = ms || 0; };

  function start(a, x, y, now) {
    a.path = route(a.gx, a.gy, x, y);
    a.pathLen = length(a.path);
    const left = deadline ? deadline - Date.now() - 300 : Infinity;
    a.dur = Math.max(300, Math.min((a.pathLen / NORMAL) * 1000, left, 20000));
    a.t0 = now; a.tx = x; a.ty = y; a.moving = true;
  }

  // Move a walker along its path; true while it is still walking.
  function step(a, now) {
    if (!a.moving || !a.path) return false;
    let d = Math.min(1, (now - a.t0) / a.dur) * a.pathLen;
    for (let i = 1; i < a.path.length; i++) {
      const [p, q] = [a.path[i - 1], a.path[i]], seg = Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (d <= seg || i === a.path.length - 1) {
        const k = seg ? Math.min(1, d / seg) : 1;
        a.gx = p[0] + (q[0] - p[0]) * k; a.gy = p[1] + (q[1] - p[1]) * k;
        break;
      }
      d -= seg;
    }
    if (now - a.t0 >= a.dur) { a.gx = a.tx; a.gy = a.ty; a.moving = false; a.path = null; }
    return a.moving;
  }

  // The tiles of the walk from one point to another (for checks), or null.
  const tiles = (x0, y0, x1, y1) => { const a = near(x0, y0), b = near(x1, y1); return a && b ? search(a, b) : null; };

  window.Paths = { setOvergrown, setGrid, route, tiles, length, start, step, setDeadline };
})();
