// The supply boat (doc 34 section 7; redrawn to the user's design of 2026-12-19): an island
// supply boat 3.5 tiles long with a flared hull, cargo under a tarp and a wheelhouse aft, drawn
// along its course with a wake while it moves (model_vessels.js). Boat.draw(ctx, cx, cy, now,
// dir, moving): (cx, cy) its middle in tiles, dir the unit vector its bow points along.
"use strict";
(() => {
  function draw(ctx, cx, cy, now, dir, moving) {
    Eng.scene(Vessels.boat(cx, cy, dir, { now, moving }), ctx);
  }

  window.Boat = { draw };
})();
