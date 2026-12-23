// Comfort settings (plan 39, feature 20): bigger text, chart colours that colour-blind players can
// tell apart, less motion, and captions for world sounds. Kept in this window's own storage, so
// they apply at once, on the menu and in a simulation, and need no server.
"use strict";
window.Comfort = (() => {
  const KEY = "pantheon.comfort";
  const SIZES = [1, 1.15, 1.3];
  // Okabe and Ito's eight colours, chosen to stay distinct for the common kinds of colour blindness.
  const SAFE = ["#0072b2", "#e69f00", "#009e73", "#cc79a7", "#56b4e9", "#d55e00", "#f0e442", "#000000"];
  const NAMES = { fire: "fire crackling", rotor: "helicopter", hammer: "hammering", groan: "a zombie groans", bell: "the bell rings", siren: "a siren", shot: "a shot" };

  function read() {
    try {
      const v = JSON.parse(localStorage.getItem(KEY) || "{}");
      return { text: SIZES.includes(v.text) ? v.text : 1, colourSafe: !!v.colourSafe, calm: !!v.calm, captions: !!v.captions };
    } catch { return { text: 1, colourSafe: false, calm: false, captions: false }; }
  }

  let normal = null;  // the charts' own colours, kept when the safe ones are in use
  function apply(v = read()) {
    const root = document.documentElement;
    root?.style?.setProperty?.("--text-zoom", String(v.text));
    root?.toggleAttribute?.("data-calm", calm(v));
    const series = window.Charts?.SERIES;
    if (series) {
      normal ??= series.slice();
      series.splice(0, series.length, ...(v.colourSafe ? SAFE : normal));
    }
  }

  function set(change) {
    const v = { ...read(), ...change };
    try { localStorage.setItem(KEY, JSON.stringify(v)); } catch { /* private mode */ }
    apply(v);
  }

  // Less motion: the player's choice here, or the computer's own setting.
  function calm(v = read()) {
    return v.calm || !!window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  }

  // A line at the foot of the screen naming a world sound as it plays.
  let box = null, gone = 0;
  function caption(name) {
    if (!read().captions || !NAMES[name]) return;
    box ??= Object.assign(document.body.appendChild(document.createElement("div")), { className: "sound-caption", role: "status" });
    box.textContent = `[${NAMES[name]}]`;
    box.hidden = false;
    clearTimeout(gone);
    gone = setTimeout(() => (box.hidden = true), 2200);
  }

  apply();
  window.addEventListener?.("DOMContentLoaded", () => apply());
  window.addEventListener?.("storage", (e) => e.key === KEY && apply());
  return { KEY, SIZES, SAFE, read, set, apply, calm, caption };
})();
