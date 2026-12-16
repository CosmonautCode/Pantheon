// Walks that follow the paths (doc 34 section 7). The same breadth-first search over walkable
// tiles as the server (map_service/functions/paths.py), with the walkable set the server sends
// (snapshot map.walkable), so walkers go round buildings and water. A walk ends before the next
// hour: its speed is the normal speed, or faster when the time left is short.
"use strict";
(() => {
  const NORMAL = 3.2; // tiles a second
  const MOVES = [[1, 0], [-1, 0], [0, 1], [0, -1]];
  let rows = [], walk = new Set(), cache = new Map(), deadline = 0;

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

  function search(from, to) {
    const key = `${from}|${to}`;
    if (cache.has(key)) return cache.get(key);
    const w = rows[0]?.length || 0, seen = new Map([[from[1] * w + from[0], -1]]), queue = [from];
    let found = null;
    for (let i = 0; i < queue.length && !found; i++) {
      const [x, y] = queue[i];
      for (const [dx, dy] of MOVES) {
        const nx = x + dx, ny = y + dy, id = ny * w + nx;
        if (!ok(nx, ny) || seen.has(id)) continue;
        seen.set(id, y * w + x);
        if (nx === to[0] && ny === to[1]) { found = id; break; }
        queue.push([nx, ny]);
      }
    }
    let tiles = null;
    if (found !== null || (from[0] === to[0] && from[1] === to[1])) {
      tiles = [];
      for (let id = found ?? from[1] * w + from[0]; id !== -1; id = seen.get(id)) tiles.unshift([id % w, Math.floor(id / w)]);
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

  window.Paths = { setGrid, route, length, start, step, setDeadline };
})();
